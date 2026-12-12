"""Aplicación FastAPI: webapp pública y panel /admin."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import BASE_DIR, settings
from .db import init_db
from .routers import admin, site
from .store import seed_defaults

logger = logging.getLogger("techdev")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.ensure_dirs()
    init_db()
    seed_defaults()
    if not settings.admin_ready:
        logger.warning(
            "TECHDEV_ALLOWED_EMAIL no está definida: el panel /admin permanecerá bloqueado."
        )
    if not settings.smtp_ready:
        logger.warning(
            "SMTP sin configurar: los códigos de acceso se escriben en este registro."
        )
    if settings.session_secret_temporary:
        logger.warning(
            "TECHDEV_SESSION_SECRET no está definida. Se usa un secreto temporal "
            "aleatorio: las sesiones del panel se cierran en cada reinicio. "
            "Defínela en producción."
        )
    logger.info("TechDev listo · base de datos: %s", settings.db_path)
    yield


app = FastAPI(
    title="TechDev",
    description="Servicios de desarrollo de software, aplicaciones y blog.",
    version="2.3.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.include_router(site.router)
app.include_router(admin.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    if request.url.path.startswith("/admin"):
        response.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
    return response


@app.exception_handler(404)
async def not_found(request: Request, exc):  # noqa: ANN001
    if request.url.path.startswith(("/api/", "/admin/api/", "/media/")):
        return JSONResponse({"detail": "No encontrado"}, status_code=404)
    return JSONResponse(
        {"detail": "No encontrado", "home": str(request.base_url)},
        status_code=404,
    )
