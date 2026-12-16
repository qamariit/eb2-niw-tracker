"""First interview group models."""

from datetime import date

from pydantic import BaseModel, Field

from app.models.common import DatePrecision, GroupStatus


class InterviewGroup(BaseModel):
    """A first-interview cohort tracked by the community."""

    id: str
    label: str
    first_interview_date: date
    date_precision: DatePrecision = DatePrecision.EXACT
    is_owner_group: bool = False
    notes: str | None = None
    source_notes: str | None = None


class GroupStatusView(BaseModel):
    """Computed group status for dashboards and APIs."""

    group: InterviewGroup
    status: GroupStatus
    status_label: str
    report_count: int = 0
    report_ids: list[str] = Field(default_factory=list)
    notes: str | None = None
