"""Metadatos y datos estructurados JSON-LD del sitio público."""

from __future__ import annotations

import re

from .config import settings
from .store import get_contacts_raw

SITE_NAME = "TechDev"
DEFAULT_EMAIL = "contacto@techdev.cu"
DEFAULT_WHATSAPP = "+53 51258217"

# Servicios reales que ofrece TechDev (los mismos de la página /servicios).
SERVICE_NAMES = (
    "Desarrollo de aplicaciones web",
    "Aplicaciones de escritorio",
    "Desarrollo de bots de Telegram",
    "APIs y servicios backend",
    "Automatización con Python",
    "Despliegue y puesta en producción",
)


def url_for(path: str = "") -> str:
    """URL absoluta y canónica de una ruta del sitio."""
    clean = path.strip()
    if not clean or clean == "/":
        return f"{settings.site_url}/"
    return f"{settings.site_url}/{clean.lstrip('/')}"


def contacts() -> dict[str, str]:
    raw = get_contacts_raw()
    email = (raw.get("email") or "").strip() or DEFAULT_EMAIL
    whatsapp = (raw.get("whatsapp") or "").strip() or DEFAULT_WHATSAPP
    digits = re.sub(r"\D", "", whatsapp)
    return {
        "email": email,
        "whatsapp": whatsapp,
        "whatsapp_digits": digits,
        "whatsapp_href": f"https://wa.me/{digits}" if digits else "",
    }


def organization(data: dict[str, str]) -> dict:
    item: dict = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": f"{settings.site_url}/#organization",
        "name": SITE_NAME,
        "url": url_for("/"),
        "description": (
            "Equipo de desarrollo de software a medida en La Habana, Cuba: "
            "aplicaciones web y de escritorio, bots de Telegram, APIs y "
            "automatización con Python."
        ),
        "email": data["email"],
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "La Habana",
            "addressCountry": "CU",
        },
        "areaServed": {"@type": "Country", "name": "Cuba"},
        "knowsLanguage": ["es"],
    }
    if data["whatsapp_digits"]:
        item["contactPoint"] = [
            {
                "@type": "ContactPoint",
                "contactType": "customer support",
                "telephone": f"+{data['whatsapp_digits']}",
                "email": data["email"],
                "availableLanguage": ["es"],
            }
        ]
    return item


def website() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": f"{settings.site_url}/#website",
        "url": url_for("/"),
        "name": SITE_NAME,
        "inLanguage": "es",
        "publisher": {"@id": f"{settings.site_url}/#organization"},
    }


def professional_service(data: dict[str, str], path: str = "/servicios") -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "@id": f"{settings.site_url}/#servicio",
        "name": SITE_NAME,
        "url": url_for(path),
        "description": (
            "Desarrollo de software a medida en Cuba: aplicaciones web y de "
            "escritorio, bots de Telegram, APIs, automatización con Python y "
            "despliegue."
        ),
        "email": data["email"],
        "provider": {"@id": f"{settings.site_url}/#organization"},
        "areaServed": {"@type": "Country", "name": "Cuba"},
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "La Habana",
            "addressCountry": "CU",
        },
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": "Servicios de desarrollo de software",
            "itemListElement": [
                {
                    "@type": "Offer",
                    "itemOffered": {"@type": "Service", "name": name},
                }
                for name in SERVICE_NAMES
            ],
        },
    }


def webpage(path: str, title: str, description: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": f"{url_for(path)}#pagina",
        "url": url_for(path),
        "name": title,
        "description": description,
        "inLanguage": "es",
        "isPartOf": {"@id": f"{settings.site_url}/#website"},
        "about": {"@id": f"{settings.site_url}/#organization"},
    }


def breadcrumbs(items: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": index,
                "name": name,
                "item": url_for(path),
            }
            for index, (name, path) in enumerate(items, start=1)
        ],
    }


def page(
    *,
    path: str,
    title: str,
    description: str,
    jsonld: list[dict],
) -> dict:
    """Contexto común de metadatos para las páginas de contenido."""
    canonical = url_for(path)
    return {
        "page_title": title,
        "page_description": description,
        "canonical": canonical,
        "site_url": settings.site_url,
        "site_name": SITE_NAME,
        "google_verification": settings.google_verification,
        "asset_version": settings.asset_version,
        "jsonld": jsonld,
    }


def structured_data_for_home() -> list[dict]:
    data = contacts()
    return [organization(data), website(), professional_service(data, "/")]


def structured_data_for_page(
    path: str, title: str, description: str, trail: list[tuple[str, str]]
) -> list[dict]:
    data = contacts()
    blocks = [organization(data), website()]
    if path == "/servicios":
        blocks.append(professional_service(data, path))
    blocks.extend([webpage(path, title, description), breadcrumbs(trail)])
    return blocks
