"""FastAPI application entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exception_handlers import (
    http_exception_handler as fastapi_http_exception_handler,
)
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware

from app import __version__
from app.config import STATIC_DIR, get_settings
from app.middleware import SecurityHeadersMiddleware
from app.repositories.data_store import get_data_store
from app.routes import api, meta, pages
from app.templating import templates


def _wants_html(request: Request) -> bool:
    if request.url.path.startswith("/api"):
        return False
    accept = request.headers.get("accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return False
    return True


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm the YAML cache on startup."""
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    store = get_data_store(settings)
    data = store.get_data()
    logger.info(
        "Loaded data snapshot updated_at=%s groups=%s reinterviews=%s experiences=%s",
        data.data_updated_at.isoformat(),
        len(data.groups),
        len(data.reinterviews),
        len(data.experiences),
    )
    if data.load_errors:
        for error in data.load_errors:
            logger.error("Data validation error: %s", error)
    yield


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        docs_url="/api/docs" if not settings.is_production else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(SecurityHeadersMiddleware, settings=settings)

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    app.include_router(pages.router)
    app.include_router(api.router)
    app.include_router(meta.router)

    def _error_context(request: Request, title: str, description: str) -> dict:
        try:
            data = get_data_store().get_data()
            return {
                "request": request,
                "title": title,
                "description": description,
                "active_page": "",
                "canonical_path": str(request.url.path),
                "data_updated_at": data.data_updated_at,
                "load_errors": data.load_errors,
                "duplicate_warnings": data.duplicate_warnings,
                "owner": data.site,
                "site": data.site,
            }
        except Exception:  # noqa: BLE001
            return {
                "request": request,
                "title": title,
                "description": description,
                "active_page": "",
                "canonical_path": str(request.url.path),
                "data_updated_at": None,
                "load_errors": [],
                "duplicate_warnings": [],
                "owner": None,
                "site": None,
            }

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404 and _wants_html(request):
            return templates.TemplateResponse(
                request,
                "errors/404.html",
                _error_context(
                    request,
                    "Page not found",
                    "The requested page could not be found.",
                ),
                status_code=404,
            )
        return await fastapi_http_exception_handler(request, exc)

    @app.exception_handler(Exception)
    async def server_error_handler(request: Request, exc: Exception):
        logger.exception("Unhandled server error: %s", exc)
        if not _wants_html(request):
            return HTMLResponse(
                content='{"detail":"Internal Server Error"}',
                status_code=500,
                media_type="application/json",
            )
        return templates.TemplateResponse(
            request,
            "errors/500.html",
            _error_context(
                request,
                "Server error",
                "An unexpected error occurred.",
            ),
            status_code=500,
        )

    return app


app = create_app()
