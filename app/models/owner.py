"""Owner immigration case configuration model."""

from datetime import date

from pydantic import BaseModel


class OwnerConfig(BaseModel):
    """Editable owner case details from data/config/owner.yaml."""

    immigration_category: str
    priority_date: date
    documentarily_qualified: date
    first_interview: date
    embassy: str
    timezone: str = "Asia/Karachi"
    display_name: str = "Owner"
    notes: str | None = None


class OwnerMilestone(BaseModel):
    """A single owner timeline milestone derived from configuration."""

    key: str
    label: str
    date: date
    kind: str = "owner_milestone"
