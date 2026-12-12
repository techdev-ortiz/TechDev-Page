"""Envío del código de acceso por SMTP, con salida al registro en desarrollo."""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from .config import settings

logger = logging.getLogger("techdev.mail")

TEXT_TEMPLATE = (
    "Tu código de acceso a TechDev es: {code}\n\n"
    "Caduca en 10 minutos y solo se puede usar una vez.\n"
    "Si no pediste este código, ignora este mensaje.\n"
)


def send_login_code(to: str, code: str) -> bool:
    """Envía el código por SMTP. Sin SMTP configurado, lo escribe en el registro."""
    if not settings.smtp_ready:
        logger.warning("Código de acceso para %s: %s (SMTP no configurado)", to, code)
        return False

    message = EmailMessage()
    message["Subject"] = "Código de acceso · TechDev"
    message["From"] = settings.smtp_from
    message["To"] = to
    message.set_content(TEXT_TEMPLATE.format(code=code))

    try:
        if settings.smtp_security == "ssl":
            with smtplib.SMTP_SSL(
                settings.smtp_host,
                settings.smtp_port,
                timeout=20,
                context=ssl.create_default_context(),
            ) as server:
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(
                settings.smtp_host, settings.smtp_port, timeout=20
            ) as server:
                server.ehlo()
                if settings.smtp_security != "none":
                    server.starttls(context=ssl.create_default_context())
                    server.ehlo()
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("No se pudo enviar el código de acceso a %s", to)
        return False
    return True
