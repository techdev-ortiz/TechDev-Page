"""Rutas públicas: webapp, API de contenido, imágenes y salud del servicio."""

from __future__ import annotations

import re
from datetime import date

from xml.sax.saxutils import escape

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    Response,
)
from fastapi.templating import Jinja2Templates

from .. import seo
from ..config import BASE_DIR, settings
from ..store import (
    _contact_href,
    contact_cards,
    get_contacts_raw,
    get_post,
    get_public_app,
    list_apps,
    list_services,
    public_posts,
    whatsapp_href,
)

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

NO_STORE = {"Cache-Control": "no-store"}
PAGE_CACHE = {"Cache-Control": "public, max-age=600"}
MEDIA_NAME = re.compile(r"^[a-f0-9]{32}\.(jpg|png|webp|gif)$")

# URL pública de cada página de contenido, para canónicos y sitemap.
CONTENT_PAGES = (
    ("/servicios", "servicios.html"),
    ("/desarrollo-de-software-en-cuba", "desarrollo-cuba.html"),
    ("/techdev-deploy", "techdev-deploy.html"),
    ("/contacto", "contacto.html"),
)


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    response = templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "asset_version": settings.asset_version,
            "year": date.today().year,
            "base_url": settings.base_url,
            "canonical": seo.url_for("/"),
            "site_url": settings.site_url,
            "google_verification": settings.google_verification,
            "jsonld": seo.structured_data_for_home(),
            "page_title": "TechDev · Desarrollo de software en Cuba",
            "page_description": (
                "Desarrollo de software a medida en Cuba: aplicaciones web, "
                "programas de escritorio, bots de Telegram, automatización con "
                "Python y despliegue. TechDev, La Habana."
            ),
        },
    )
    response.headers["Cache-Control"] = "no-cache"
    return response


@router.get("/servicios", response_class=HTMLResponse)
def page_servicios(request: Request) -> HTMLResponse:
    title = "Servicios de desarrollo de software a medida · TechDev"
    description = (
        "Aplicaciones web y de escritorio, bots de Telegram, APIs, "
        "automatización con Python y despliegue. Servicios de software a medida "
        "desde La Habana, Cuba."
    )
    return _content_page(
        request,
        "servicios.html",
        current="servicios",
        path="/servicios",
        title=title,
        description=description,
        trail=[("Inicio", "/"), ("Servicios", "/servicios")],
    )


@router.get("/desarrollo-de-software-en-cuba", response_class=HTMLResponse)
def page_cuba(request: Request) -> HTMLResponse:
    title = "Desarrollo de software en Cuba · TechDev"
    description = (
        "Cómo desarrolla TechDev software a medida en Cuba: proceso de trabajo, "
        "tecnologías y servicios para negocios que necesitan aplicaciones web, "
        "bots de Telegram y automatización."
    )
    return _content_page(
        request,
        "desarrollo-cuba.html",
        current="cuba",
        path="/desarrollo-de-software-en-cuba",
        title=title,
        description=description,
        trail=[
            ("Inicio", "/"),
            ("Desarrollo de software en Cuba", "/desarrollo-de-software-en-cuba"),
        ],
    )


@router.get("/techdev-deploy", response_class=HTMLResponse)
def page_deploy(request: Request) -> HTMLResponse:
    title = "TechDev Deploy · Publica tu proyecto con HTTPS · TechDev"
    description = (
        "TechDev Deploy: subdominio nombre.app.techdev.cu, certificado HTTPS, "
        "terminal web, archivos, contenedor aislado y puntos (1 CUP = 10 puntos). "
        "Crea tu cuenta en deploy.techdev.cu."
    )
    return _content_page(
        request,
        "techdev-deploy.html",
        current="deploy",
        path="/techdev-deploy",
        title=title,
        description=description,
        trail=[("Inicio", "/"), ("TechDev Deploy", "/techdev-deploy")],
    )


@router.get("/contacto", response_class=HTMLResponse)
def page_contacto(request: Request) -> HTMLResponse:
    title = "Contacto · TechDev"
    description = (
        "Escríbenos por WhatsApp al +53 51258217 o por correo para contar tu "
        "proyecto de software. TechDev trabaja desde La Habana, Cuba."
    )
    return _content_page(
        request,
        "contacto.html",
        current="contacto",
        path="/contacto",
        title=title,
        description=description,
        trail=[("Inicio", "/"), ("Contacto", "/contacto")],
        extra={"contacts": seo.contacts()},
    )


def _content_page(
    request: Request,
    template: str,
    *,
    current: str,
    path: str,
    title: str,
    description: str,
    trail: list[tuple[str, str]],
    extra: dict | None = None,
) -> HTMLResponse:
    context = seo.page(
        path=path,
        title=title,
        description=description,
        jsonld=seo.structured_data_for_page(path, title, description, trail),
    )
    context.update(
        {
            "current": current,
            "year": date.today().year,
            "trail": trail,
        }
    )
    if extra:
        context.update(extra)
    response = templates.TemplateResponse(request=request, name=f"site/{template}", context=context)
    response.headers.update(PAGE_CACHE)
    return response


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots_txt() -> PlainTextResponse:
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin",
        "Disallow: /admin/",
        "Disallow: /api/",
        "",
        f"Sitemap: {settings.site_url}/sitemap.xml",
    ]
    return PlainTextResponse(
        "\n".join(lines) + "\n",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/sitemap.xml")
def sitemap_xml() -> Response:
    paths = ["/", *(path for path, _ in CONTENT_PAGES)]
    entries = "".join(
        "  <url><loc>"
        + escape(seo.url_for(path), {"'": "&apos;"})
        + "</loc></url>\n"
        for path in paths
    )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}"
        "</urlset>\n"
    )
    return Response(
        content=body,
        media_type="application/xml",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/api/services")
def api_services() -> JSONResponse:
    return JSONResponse({"services": list_services()}, headers=NO_STORE)


@router.get("/api/apps")
def api_apps() -> JSONResponse:
    return JSONResponse({"apps": list_apps()}, headers=NO_STORE)


@router.get("/api/apps/{app_id}")
def api_app(app_id: int) -> JSONResponse:
    app = get_public_app(app_id)
    if app is None:
        raise HTTPException(status_code=404, detail="Aplicación no encontrada")
    return JSONResponse({"app": app}, headers=NO_STORE)


@router.get("/api/blog")
def api_blog() -> JSONResponse:
    return JSONResponse({"posts": public_posts()}, headers=NO_STORE)


@router.get("/api/blog/{post_id}")
def api_post(post_id: int) -> JSONResponse:
    post = get_post(post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")
    return JSONResponse({"post": post}, headers=NO_STORE)


@router.get("/api/contacts")
def api_contacts() -> JSONResponse:
    raw = get_contacts_raw()
    return JSONResponse(
        {
            "contacts": contact_cards(),
            "links": {
                "phone": _contact_href("phone", raw["phone"]),
                "email": _contact_href("email", raw["email"]),
                "whatsapp": _contact_href("whatsapp", raw["whatsapp"]),
                "telegram": _contact_href("telegram", raw["telegram"]),
            },
            "whatsapp_href": whatsapp_href(raw["whatsapp"]),
        },
        headers=NO_STORE,
    )


@router.get("/media/{filename}")
def media(filename: str) -> FileResponse:
    if not MEDIA_NAME.match(filename):
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    path = settings.upload_dir / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    return FileResponse(path)


@router.get("/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "techdev"})
