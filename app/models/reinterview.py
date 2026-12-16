"""Reinterview report models."""

from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.common import ReportStatus


class ReinterviewReport(BaseModel):
    """A community reinterview email or schedule report."""

    id: str
    category: str = "Not specified"
    first_interview_date: date
    reinterview_date: date | None = None
    email_received: bool = False
    email_received_date: date | None = None
    scheduled_reinterview: bool = False
    completed_reinterview: bool = False
    report_status: ReportStatus
    date_approximate: bool = False
    group_id: str
    reported_date: date | None = None
    source_notes: str | None = None
    verified: bool = False
    notes: str | None = None
    source_file: str | None = Field(default=None, exclude=True)

    @field_validator("id")
    @classmethod
    def normalize_id(cls, value: str) -> str:
        """Keep report IDs as zero-padded strings where possible."""
        value = value.strip()
        if not value:
            raise ValueError("Report id cannot be empty")
        return value

    @model_validator(mode="after")
    def validate_status_consistency(self) -> "ReinterviewReport":
        """Ensure status matches presence of reinterview date."""
        if (
            self.report_status == ReportStatus.EMAIL_RECEIVED_NO_DATE
            and self.reinterview_date is not None
        ):
            raise ValueError(
                f"Report {self.id}: email_received_no_date cannot include a reinterview_date"
            )
        if (
            self.report_status
            in {
                ReportStatus.REINTERVIEW_SCHEDULED,
                ReportStatus.REINTERVIEW_COMPLETED,
            }
            and self.reinterview_date is None
        ):
            raise ValueError(
                f"Report {self.id}: scheduled/completed status requires reinterview_date"
            )
        return self

    @property
    def has_confirmed_reinterview_date(self) -> bool:
        """True when a confirmed (non-null) reinterview date is present."""
        return self.reinterview_date is not None and not self.date_approximate

    @property
    def usable_for_gap(self) -> bool:
        """True when both ends of the gap calculation are available."""
        return self.first_interview_date is not None and self.reinterview_date is not None

    def gap_days(self) -> int | None:
        """Return calendar-day gap or None when dates are incomplete."""
        if not self.usable_for_gap or self.reinterview_date is None:
            return None
        return (self.reinterview_date - self.first_interview_date).days


class GapRecord(BaseModel):
    """A validated gap calculation derived from a reinterview report."""

    report_id: str
    category: str
    first_interview_date: date
    reinterview_date: date
    gap_days: int
    report_status: ReportStatus
    reported_date: date | None = None
    source_notes: str | None = None
    verified: bool = False
    date_approximate: bool = False
