"""Jinja2 environment helpers."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.config import TEMPLATES_DIR, get_settings


def format_date(value: date | datetime | None, fmt: str = "%d %b %Y") -> str:
    """Format dates for templates; never invent missing values."""
    if value is None:
        return "Not specified"
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime(fmt)


def format_datetime(value: datetime | None) -> str:
    """Format timestamps in a readable UTC form."""
    if value is None:
        return "Unknown"
    return value.strftime("%d %b %Y %H:%M UTC")


def status_label(value: str) -> str:
    """Humanize snake_case status strings."""
    return value.replace("_", " ").title()


def create_templates(directory: Path | None = None) -> Jinja2Templates:
    """Create the shared Jinja2 templates instance with filters and globals."""
    templates = Jinja2Templates(directory=str(directory or TEMPLATES_DIR))
    templates.env.filters["format_date"] = format_date
    templates.env.filters["format_datetime"] = format_datetime
    templates.env.filters["status_label"] = status_label
    settings = get_settings()
    templates.env.globals["app_name"] = settings.app_name
    templates.env.globals["base_url"] = settings.base_url.rstrip("/")
    templates.env.globals["disclaimer_short"] = (
        "Independent community tracking resource. Not affiliated with the US Embassy, "
        "USCIS, or the US Department of State. Estimates are not official timelines."
    )
    return templates


templates = create_templates()
