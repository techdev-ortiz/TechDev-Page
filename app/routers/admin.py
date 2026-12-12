"""Panel de administración: sesión, contenido y carga de imágenes."""

from __future__ import annotations

import uuid
from urllib.parse import urlencode

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ..auth import (
    STATUS_OK,
    clear_codes,
    is_allowed_email,
    issue_code,
    normalize_email,
    register_send,
    sends_blocked,
    verify_code,
)
from ..config import BASE_DIR, settings
from ..mailer import send_login_code
from ..security import (
    SESSION_COOKIE,
    SESSION_MAX_AGE,
    client_key,
    create_session_token,
    is_authenticated,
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
    "empty_email": "Escribe tu correo.",
    "empty_code": "Escribe el código de 6 cifras.",
    "limit": "Espera un minuto antes de pedir otro código.",
    "invalid": "El código no es correcto. Revísalo o pide uno nuevo.",
    "expired": "El código caducó. Pide uno nuevo.",
    "used": "Ese código ya se usó. Pide uno nuevo.",
    "locked": "Se agotaron los intentos de este código. Pide uno nuevo.",
    "send": "No se pudo enviar el correo. Inténtalo de nuevo en un momento.",
}
LOGIN_NOTICE = (
    "Si el correo está autorizado, te enviamos un código de 6 cifras. "
    "Caduca en 10 minutos."
)


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if not local or not domain:
        return email
    return f"{local[0]}***@{domain}"


def _code_step(email: str, *, error: str = "", sent: bool = False) -> RedirectResponse:
    params = urlencode({"step": "code", "email": email})
    if error:
        params += "&" + urlencode({"error": error})
    elif sent:
        params += "&sent=1"
    return RedirectResponse(f"/admin/login?{params}", status_code=303)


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
def login_page(
    request: Request,
    step: str = "",
    email: str = "",
    error: str = "",
    sent: str = "",
) -> HTMLResponse:
    if is_authenticated(request):
        return RedirectResponse("/admin", status_code=303)
    email = normalize_email(email)
    current_step = "code" if step == "code" else "email"
    response = templates.TemplateResponse(
        request=request,
        name="admin/login.html",
        context={
            "step": current_step,
            "email": email,
            "masked_email": _mask_email(email),
            "error": LOGIN_ERRORS.get(error, ""),
            "notice": LOGIN_NOTICE if (sent and not error) else "",
            "admin_ready": settings.admin_ready,
            "asset_version": settings.asset_version,
        },
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@router.post("/admin/login")
def login_submit(request: Request, email: str = Form("")) -> RedirectResponse:
    email = normalize_email(email)
    if not email or "@" not in email:
        return _code_step(email, error="empty_email")
    ip = client_key(request)
    allowed = is_allowed_email(email)
    if sends_blocked(email, ip):
        # El correo no autorizado recibe siempre la misma respuesta genérica.
        return _code_step(email, error="limit") if allowed else _code_step(
            email, sent=True
        )
    register_send(email, ip)

    # Misma respuesta si el correo no está autorizado: no se revela nada.
    if not allowed:
        return _code_step(email, sent=True)

    code = issue_code(email, ip)
    if not send_login_code(email, code) and settings.smtp_ready:
        clear_codes(email)
        return _code_step(email, error="send")
    return _code_step(email, sent=True)


@router.post("/admin/login/code")
def login_verify(
    request: Request, email: str = Form(""), code: str = Form("")
) -> RedirectResponse:
    email = normalize_email(email)
    digits = "".join(ch for ch in code if ch.isdigit())
    if not digits:
        return _code_step(email, error="empty_code")
    if not is_allowed_email(email):
        return _code_step(email, error="invalid")

    status, _ = verify_code(email, digits)
    if status != STATUS_OK:
        return _code_step(email, error=status)

    response = RedirectResponse("/admin", status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        create_session_token(),
        max_age=SESSION_MAX_AGE,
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
