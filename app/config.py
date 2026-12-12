"""Configuración de la aplicación leída desde variables de entorno."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

DEFAULT_ALLOWED_EMAIL = "alejandro.techdev@proton.me"
ASSET_VERSION = "2.3.0"


def _resolve_path(env_name: str, default: str) -> Path:
    raw = os.getenv(env_name, default).strip() or default
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


class Settings:
    """Ajustes del sitio y del panel, resolviendo rutas relativas al proyecto."""

    def __init__(self) -> None:
        # Correo autorizado para entrar al panel. Nunca se escribe en el código.
        self.allowed_email: str = (
            os.getenv("TECHDEV_ALLOWED_EMAIL", DEFAULT_ALLOWED_EMAIL).strip().lower()
        )
        # En producción TECHDEV_SESSION_SECRET es obligatorio. Si falta, se usa
        # un secreto aleatorio temporal y la app avisa en el registro.
        raw_secret = os.getenv("TECHDEV_SESSION_SECRET", "").strip()
        self.session_secret_temporary: bool = not bool(raw_secret)
        self.session_secret: str = raw_secret or secrets.token_hex(32)
        self.db_path: Path = _resolve_path("TECHDEV_DB_PATH", "data/app.db")
        self.upload_dir: Path = _resolve_path("TECHDEV_UPLOAD_DIR", "data/uploads")
        self.base_url: str = os.getenv(
            "APP_BASE_URL", "http://localhost:4300"
        ).rstrip("/")
        # URL pública del sitio: se usa en canónicos, sitemap y datos JSON-LD.
        # Se puede cambiar con TECHDEV_SITE_URL sin tocar el código.
        self.site_url: str = (
            os.getenv("TECHDEV_SITE_URL", "").strip().rstrip("/")
            or "https://techdev.cu"
        )
        self.google_verification_file: Path = _resolve_path(
            "TECHDEV_GOOGLE_VERIFICATION_FILE", "data/google-site-verification.txt"
        )
        self.session_days: int = _int_env("TECHDEV_SESSION_DAYS", 365)
        self.max_upload_mb: int = _int_env("TECHDEV_MAX_UPLOAD_MB", 5)
        self.max_images: int = 8
        self.asset_version: str = ASSET_VERSION
        # Envío de códigos por SMTP. Sin clave, el código va al registro local.
        self.smtp_host: str = os.getenv("TECHDEV_SMTP_HOST", "").strip()
        self.smtp_port: int = _int_env("TECHDEV_SMTP_PORT", 587)
        self.smtp_user: str = os.getenv("TECHDEV_SMTP_USER", "").strip()
        self.smtp_password: str = os.getenv("TECHDEV_SMTP_PASSWORD", "").strip()
        self.smtp_security: str = (
            os.getenv("TECHDEV_SMTP_SECURITY", "starttls").strip().lower()
        )
        self.smtp_from: str = (
            os.getenv("TECHDEV_SMTP_FROM", "").strip() or self.allowed_email
        )

    @property
    def admin_ready(self) -> bool:
        return bool(self.allowed_email)

    @property
    def smtp_ready(self) -> bool:
        return bool(self.smtp_host and self.smtp_password)

    @property
    def google_verification(self) -> str:
        """Código de Search Console: variable de entorno o archivo de texto."""
        env_value = os.getenv("GOOGLE_SITE_VERIFICATION", "").strip()
        if env_value:
            return env_value
        try:
            return self.google_verification_file.read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    def ensure_dirs(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
