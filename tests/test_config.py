"""Pruebas de la configuración de la sesión."""

from __future__ import annotations

from app.config import Settings


def test_session_secret_from_env(monkeypatch):
    monkeypatch.setenv("TECHDEV_SESSION_SECRET", "secreto-largo-de-produccion")
    config = Settings()
    assert config.session_secret == "secreto-largo-de-produccion"
    assert config.session_secret_temporary is False


def test_missing_session_secret_is_temporary_and_random(monkeypatch):
    monkeypatch.delenv("TECHDEV_SESSION_SECRET", raising=False)
    first = Settings()
    second = Settings()
    assert first.session_secret_temporary is True
    assert second.session_secret_temporary is True
    assert len(first.session_secret) >= 64
    assert first.session_secret != second.session_secret
