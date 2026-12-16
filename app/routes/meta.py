"""Health, robots, and sitemap routes."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.repositories.data_store import get_data_store

router = APIRouter(tags=["meta"])


@router.get("/healthz")
async def healthz() -> dict:
    """Liveness/readiness probe used by Docker and platforms."""
    data = get_data_store().get_data()
    return {
        "status": "ok",
        "updated_at": data.data_updated_at.isoformat(),
        "errors": len(data.load_errors),
    }


@router.get("/robots.txt", response_class=PlainTextResponse)
async def robots() -> str:
    settings = get_settings()
    base = settings.base_url.rstrip("/")
    return "User-agent: *\n" "Allow: /\n" "Disallow: /api/\n" f"Sitemap: {base}/sitemap.xml\n"


@router.get("/sitemap.xml")
async def sitemap(request: Request) -> Response:
    settings = get_settings()
    base = settings.base_url.rstrip("/")
    data = get_data_store().get_data()
    paths = [
        "/",
        "/board",
        "/tracker",
        "/timeline",
        "/experiences",
        "/prep",
        "/about",
    ]
    paths.extend(f"/experiences/{item.slug}" for item in data.experiences)
    urls = "\n".join(f"  <url><loc>{base}{path}</loc></url>" for path in paths)
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n"
        "</urlset>\n"
    )
    return Response(content=body, media_type="application/xml")
