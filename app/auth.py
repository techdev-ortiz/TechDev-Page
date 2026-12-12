"""Acceso por código de un solo uso enviado al correo autorizado."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from threading import Lock

from .config import settings
from .db import get_conn

CODE_TTL_SECONDS = 600
MAX_CODE_ATTEMPTS = 5
SEND_LIMIT = 3
SEND_WINDOW_SECONDS = 60
CODE_LENGTH = 6

STATUS_OK = "ok"
STATUS_INVALID = "invalid"
STATUS_EXPIRED = "expired"
STATUS_USED = "used"
STATUS_LOCKED = "locked"


def normalize_email(value: str | None) -> str:
    return str(value or "").strip().lower()


def is_allowed_email(value: str | None) -> bool:
    allowed = normalize_email(settings.allowed_email)
    return bool(allowed) and normalize_email(value) == allowed


def _hash_code(email: str, code: str) -> str:
    payload = f"{email}:{code}".encode("utf-8")
    return hmac.new(
        settings.session_secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()


def _now() -> int:
    return int(time.time())


_sends: dict[str, deque[float]] = defaultdict(deque)
_sends_lock = Lock()


def _prune(bucket: deque[float], now: float) -> None:
    while bucket and now - bucket[0] > SEND_WINDOW_SECONDS:
        bucket.popleft()


def sends_blocked(email: str, ip: str) -> bool:
    """Máximo 3 envíos por minuto para el mismo correo o la misma IP."""
    now = time.time()
    with _sends_lock:
        for key in (f"email:{email}", f"ip:{ip}"):
            bucket = _sends[key]
            _prune(bucket, now)
            if len(bucket) >= SEND_LIMIT:
                return True
    return False


def register_send(email: str, ip: str) -> None:
    now = time.time()
    with _sends_lock:
        for key in (f"email:{email}", f"ip:{ip}"):
            _sends[key].append(now)


def reset_rate_limits() -> None:
    """Vacía el contador de envíos. Solo para pruebas."""
    with _sends_lock:
        _sends.clear()


def issue_code(email: str, ip: str) -> str:
    """Crea un código nuevo e invalida los anteriores de ese correo."""
    code = "".join(secrets.choice("0123456789") for _ in range(CODE_LENGTH))
    now = _now()
    with get_conn() as conn:
        conn.execute(
            "UPDATE login_codes SET used = 1 WHERE email = ? AND used = 0",
            (email,),
        )
        conn.execute(
            """INSERT INTO login_codes
               (email, code_hash, ip, created_at, expires_at, attempts, used)
               VALUES (?, ?, ?, ?, ?, 0, 0)""",
            (email, _hash_code(email, code), ip, now, now + CODE_TTL_SECONDS),
        )
    return code


def verify_code(email: str, code: str) -> tuple[str, int]:
    """Devuelve el estado y los intentos que quedan para el código actual."""
    email = normalize_email(email)
    code = "".join(str(code or "").split())
    now = _now()
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM login_codes WHERE email = ? ORDER BY id DESC LIMIT 1",
            (email,),
        ).fetchone()
        if not row:
            return STATUS_INVALID, 0
        if row["used"]:
            return STATUS_USED, 0
        if row["attempts"] >= MAX_CODE_ATTEMPTS:
            return STATUS_LOCKED, 0
        if row["expires_at"] <= now:
            return STATUS_EXPIRED, 0

        remaining = MAX_CODE_ATTEMPTS - row["attempts"] - 1
        conn.execute(
            "UPDATE login_codes SET attempts = attempts + 1 WHERE id = ?",
            (row["id"],),
        )
        if not hmac.compare_digest(row["code_hash"], _hash_code(email, code)):
            return (STATUS_LOCKED if remaining <= 0 else STATUS_INVALID), max(
                remaining, 0
            )
        conn.execute("UPDATE login_codes SET used = 1 WHERE id = ?", (row["id"],))
    return STATUS_OK, 0


def clear_codes(email: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE login_codes SET used = 1 WHERE email = ? AND used = 0",
            (email,),
        )
