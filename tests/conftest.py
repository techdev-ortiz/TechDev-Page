"""Configuración de las pruebas: base de datos temporal y cliente HTTP."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

TMP_DIR = Path(tempfile.mkdtemp(prefix="techdev-tests-"))
os.environ["TECHDEV_ALLOWED_EMAIL"] = "dueno@example.com"
os.environ["TECHDEV_SESSION_SECRET"] = "secreto-de-prueba"
os.environ["TECHDEV_DB_PATH"] = str(TMP_DIR / "app.db")
os.environ["TECHDEV_UPLOAD_DIR"] = str(TMP_DIR / "uploads")
os.environ["APP_BASE_URL"] = "http://testserver"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import get_conn, init_db  # noqa: E402
from app.main import app  # noqa: E402

ALLOWED_EMAIL = "dueno@example.com"
TABLES = ("images", "services", "apps", "posts", "settings", "login_codes")


@pytest.fixture()
def outbox(monkeypatch):
    """Captura los códigos en lugar de enviarlos por SMTP."""
    sent: list[tuple[str, str]] = []

    def fake_send(to: str, code: str) -> bool:
        sent.append((to, code))
        return True

    monkeypatch.setattr("app.routers.admin.send_login_code", fake_send)
    return sent


@pytest.fixture()
def client(outbox):
    """Vacía el contenido antes de cada prueba; el arranque siembra de nuevo."""
    from app.auth import reset_rate_limits

    reset_rate_limits()
    init_db()
    with get_conn() as conn:
        for table in TABLES:
            conn.execute(f"DELETE FROM {table}")
    with TestClient(app) as test_client:
        yield test_client


def login(client, outbox, email: str = ALLOWED_EMAIL):
    """Pide un código al correo autorizado y entra con él."""
    outbox.clear()
    start = client.post(
        "/admin/login", data={"email": email}, follow_redirects=False
    )
    assert start.status_code == 303
    assert len(outbox) == 1
    response = client.post(
        "/admin/login/code",
        data={"email": email, "code": outbox[-1][1]},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/admin"
    return client


@pytest.fixture()
def admin(client, outbox):
    return login(client, outbox)


@pytest.fixture()
def service_payload():
    return {
        "title": "Automatización para tiendas",
        "description": "Conectamos inventario, ventas y avisos.",
        "image_url": "",
        "link_url": "#contactos",
        "link_label": "Pedir información",
        "sort_order": 9,
        "visible": True,
    }


@pytest.fixture()
def app_payload():
    return {
        "tag": "Bot de Discord",
        "title": "Bot de moderación",
        "description": "Roles, avisos y moderación automática.",
        "price": "Reservado",
        "contact_url": "",
        "sort_order": 4,
        "visible": True,
        "images": ["https://example.com/uno.jpg", "https://example.com/dos.jpg"],
    }


@pytest.fixture()
def post_payload():
    return {
        "tag": "Guías",
        "title": "Publicación de prueba",
        "markdown": "Texto con **negrita**, *cursiva* y `código`.\n\n```python\nprint('hola')\n```",
        "sort_order": 5,
        "visible": True,
        "images": ["https://example.com/portada.jpg"],
    }
