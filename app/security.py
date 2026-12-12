"""Sesión del panel firmada en cookie y comprobación de origen."""

from __future__ import annotations

import hashlib
import hmac
import time
from urllib.parse import urlparse

from fastapi import HTTPException, Request, status

from .config import settings

SESSION_COOKIE = "td_admin"
SESSION_MAX_AGE = settings.session_days * 86400


def _sign(payload: str) -> str:
    return hmac.new(
        settings.session_secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_session_token() -> str:
    issued = str(int(time.time()))
    return f"{issued}.{_sign(issued)}"


def verify_session_token(token: str | None) -> bool:
    if not token:
        return False
    try:
        issued, signature = token.split(".", 1)
        issued_ts = int(issued)
    except (ValueError, AttributeError):
        return False
    if not hmac.compare_digest(signature, _sign(issued)):
        return False
    return (time.time() - issued_ts) < SESSION_MAX_AGE


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "desconocido"


def is_authenticated(request: Request) -> bool:
    return verify_session_token(request.cookies.get(SESSION_COOKIE))


def require_admin(request: Request) -> None:
    if not is_authenticated(request):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="No autorizado"
        )


def same_origin(request: Request) -> bool:
    """Bloquea escrituras enviadas desde otra web (CSRF básico)."""
    origin = request.headers.get("origin")
    if origin:
        return urlparse(origin).netloc == request.headers.get("host", "")
    referer = request.headers.get("referer")
    if referer:
        return urlparse(referer).netloc == request.headers.get("host", "")
    return True
