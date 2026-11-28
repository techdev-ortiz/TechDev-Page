"""Panel de administración: sesión, contenido y carga de imágenes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ..config import BASE_DIR, settings
from ..security import (
    SESSION_COOKIE,
    check_password,
    clear_attempts,
    create_session_token,
    is_authenticated,
    is_locked_out,
    register_failed_attempt,
    require_admin,
    same_origin,
)
from ..store import (
    admin_data,
    create_app,
    create_post,
    create_service,
    delete_app,
    delete_post,
    delete_service,
    get_app,
    get_post,
    get_service,
    save_contacts,
    update_app,
    update_post,
    update_service,
)

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
LOGIN_ERRORS = {
    "1": "La contraseña no es correcta. Inténtalo de nuevo.",
    "locked": "Demasiados intentos fallidos. Espera unos minutos y vuelve a probar.",
    "setup": "El panel está bloqueado: falta definir TECHDEV_PASSWORD en el servidor.",
    "empty": "Escribe la contraseña del panel.",
}


def _guard(request: Request) -> None:
    require_admin(request)
    if not same_origin(request):
        raise HTTPException(status_code=403, detail="Origen no permitido")


async def _json(request: Request) -> dict:
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Formato inválido") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Formato inválido")
    return payload


def _require_title(payload: dict) -> None:
    if not str(payload.get("title") or "").strip():
        raise HTTPException(status_code=400, detail="El título es obligatorio")


# --------------------------------------------------------------------- sesión
@router.get("/admin/login", response_class=HTMLResponse)
def login_page(request: Request, error: str = "") -> HTMLResponse:
    if is_authenticated(request):
        return RedirectResponse("/admin", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="admin/login.html",
        context={
            "error": LOGIN_ERRORS.get(error, ""),
            "admin_ready": settings.admin_ready,
            "default_password": settings.default_password_in_use,
            "asset_version": settings.asset_version,
        },
    )


@router.post("/admin/login")
async def login_submit(request: Request) -> RedirectResponse:
    if is_locked_out(request):
        return RedirectResponse("/admin/login?error=locked", status_code=303)
    form = await request.form()
    password = str(form.get("password") or "")
    if not password:
        return RedirectResponse("/admin/login?error=empty", status_code=303)
    if not check_password(password):
        register_failed_attempt(request)
        return RedirectResponse("/admin/login?error=1", status_code=303)

    clear_attempts(request)
    response = RedirectResponse("/admin", status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        create_session_token(),
        max_age=settings.session_hours * 3600,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return response


@router.post("/admin/logout")
def logout() -> RedirectResponse:
    response = RedirectResponse("/admin/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.get("/admin", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    if not is_authenticated(request):
        return RedirectResponse("/admin/login", status_code=303)
    response = templates.TemplateResponse(
        request=request,
        name="admin/index.html",
        context={
            "asset_version": settings.asset_version,
            "default_password": settings.default_password_in_use,
            "max_upload_mb": settings.max_upload_mb,
        },
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


@router.get("/admin/api/data")
def api_data(request: Request) -> JSONResponse:
    _guard(request)
    return JSONResponse(admin_data(), headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------ servicios
@router.post("/admin/api/services")
async def api_create_service(request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    _require_title(payload)
    return JSONResponse({"ok": True, "id": create_service(payload)}, status_code=201)


@router.put("/admin/api/services/{service_id}")
async def api_update_service(service_id: int, request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    _require_title(payload)
    if not update_service(service_id, payload):
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    return JSONResponse({"ok": True})


@router.delete("/admin/api/services/{service_id}")
def api_delete_service(service_id: int, request: Request) -> JSONResponse:
    _guard(request)
    if not get_service(service_id):
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    delete_service(service_id)
    return JSONResponse({"ok": True})


# --------------------------------------------------------------- aplicaciones
@router.post("/admin/api/apps")
async def api_create_app(request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    _require_title(payload)
    return JSONResponse({"ok": True, "id": create_app(payload)}, status_code=201)


@router.put("/admin/api/apps/{app_id}")
async def api_update_app(app_id: int, request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    _require_title(payload)
    if not update_app(app_id, payload):
        raise HTTPException(status_code=404, detail="Aplicación no encontrada")
    return JSONResponse({"ok": True})


@router.delete("/admin/api/apps/{app_id}")
def api_delete_app(app_id: int, request: Request) -> JSONResponse:
    _guard(request)
    if not get_app(app_id):
        raise HTTPException(status_code=404, detail="Aplicación no encontrada")
    delete_app(app_id)
    return JSONResponse({"ok": True})


# ----------------------------------------------------------------------- blog
@router.post("/admin/api/posts")
async def api_create_post(request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    _require_title(payload)
    return JSONResponse({"ok": True, "id": create_post(payload)}, status_code=201)


@router.put("/admin/api/posts/{post_id}")
async def api_update_post(post_id: int, request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    _require_title(payload)
    if not update_post(post_id, payload):
        raise HTTPException(status_code=404, detail="Publicación no encontrada")
    return JSONResponse({"ok": True})


@router.delete("/admin/api/posts/{post_id}")
def api_delete_post(post_id: int, request: Request) -> JSONResponse:
    _guard(request)
    if not get_post(post_id, include_hidden=True):
        raise HTTPException(status_code=404, detail="Publicación no encontrada")
    delete_post(post_id)
    return JSONResponse({"ok": True})


# ------------------------------------------------------------------ contactos
@router.put("/admin/api/contacts")
async def api_save_contacts(request: Request) -> JSONResponse:
    _guard(request)
    payload = await _json(request)
    email = str(payload.get("email") or "").strip()
    if email and ("@" not in email or " " in email):
        raise HTTPException(status_code=400, detail="El correo no es válido")
    return JSONResponse({"ok": True, "contacts": save_contacts(payload)})


# --------------------------------------------------------------------- upload
@router.post("/admin/api/upload")
async def api_upload(request: Request, file: UploadFile = File(...)) -> JSONResponse:
    _guard(request)
    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Formato no soportado. Usa JPG, PNG, WEBP o GIF.",
        )
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"La imagen supera {settings.max_upload_mb} MB",
        )
    signatures = {
        b"\xff\xd8\xff": ".jpg",
        b"\x89PNG\r\n\x1a\n": ".png",
        b"GIF8": ".gif",
    }
    is_webp = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if not is_webp and not any(data.startswith(sig) for sig in signatures):
        raise HTTPException(status_code=400, detail="El archivo no es una imagen válida")

    suffix = ALLOWED_IMAGE_TYPES[content_type]
    filename = f"{uuid.uuid4().hex}{suffix}"
    settings.ensure_dirs()
    (settings.upload_dir / filename).write_bytes(data)
    return JSONResponse({"ok": True, "url": f"/media/{filename}"})
