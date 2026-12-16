"""Estimate result models."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.holiday import Holiday


class EstimateResult(BaseModel):
    """Community gap statistics and optional projected window.

    Earliest/latest projected dates are only present when a reference first
    interview date is supplied by the visitor (query/local calculator). They
    are never derived from stored personal case data on the server.
    """

    available: bool
    sample_size: int = 0
    min_gap_days: int | None = None
    max_gap_days: int | None = None
    reference_first_interview: date | None = None
    earliest_estimated_date: date | None = None
    latest_estimated_date: date | None = None
    overlapping_holidays: list[Holiday] = Field(default_factory=list)
    report_ids_used: list[str] = Field(default_factory=list)
    message: str | None = None
    disclaimer: str = (
        "Provisional mathematical estimate based on limited community reports. "
        "This is not an official embassy timeline or guarantee."
    )
    calculated_at: datetime | None = None
    data_updated_at: datetime | None = None
