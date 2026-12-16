"""Public site configuration model (no personal case data)."""

from pydantic import BaseModel


class SiteConfig(BaseModel):
    """Public site settings from data/config/site.yaml.

    Do not store personal priority dates, interview dates, case numbers,
    or other private applicant information in this configuration.
    """

    immigration_category: str
    embassy: str
    timezone: str = "Asia/Karachi"
    site_name: str = "EB2 NIW Interview Tracker"
    notes: str | None = None


# Backward-compatible alias used by older imports/tests during transition.
OwnerConfig = SiteConfig
