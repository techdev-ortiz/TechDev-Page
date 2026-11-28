"""Rutas públicas: webapp, API de contenido, imágenes y salud del servicio."""

from __future__ import annotations

import re
from datetime import date

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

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
MEDIA_NAME = re.compile(r"^[a-f0-9]{32}\.(jpg|png|webp|gif)$")


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    response = templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "asset_version": settings.asset_version,
            "year": date.today().year,
            "base_url": settings.base_url,
        },
    )
    response.headers["Cache-Control"] = "no-cache"
    return response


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
