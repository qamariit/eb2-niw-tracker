"""Dashboard statistics derived from the validated data store."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from app.models.common import GroupStatus
from app.models.estimate import EstimateResult
from app.models.group import GroupStatusView
from app.repositories.data_store import LoadedData
from app.services.estimate import calculate_owner_estimate
from app.services.gaps import build_gap_records
from app.services.groups import compute_group_statuses


class DashboardStats(BaseModel):
    """Aggregate figures for the dashboard."""

    total_groups: int
    groups_with_emails: int
    total_reinterview_reports: int
    total_experiences: int
    pending_voice_reports: int
    days_since_owner_interview: int
    owner_interview_date: date
    data_updated_at: datetime
    load_errors: list[str] = Field(default_factory=list)
    duplicate_warnings: list[str] = Field(default_factory=list)


class LatestUpdate(BaseModel):
    """A compact latest-update card."""

    kind: str
    title: str
    subtitle: str
    occurred_on: date | None = None
    href: str | None = None


def build_dashboard(
    data: LoadedData,
    *,
    today: date | None = None,
) -> tuple[DashboardStats, list[GroupStatusView], EstimateResult, list[LatestUpdate]]:
    """Build all dashboard slices from one loaded snapshot."""
    owner = data.owner
    tz = ZoneInfo(owner.timezone)
    current = today or datetime.now(tz).date()

    group_views = compute_group_statuses(data.groups, data.reinterviews)
    estimate = calculate_owner_estimate(
        owner,
        data.reinterviews,
        data.holidays,
        data_updated_at=data.data_updated_at,
    )
    gaps = build_gap_records(data.reinterviews)

    stats = DashboardStats(
        total_groups=len(data.groups),
        groups_with_emails=sum(1 for view in group_views if view.status == GroupStatus.DONE),
        total_reinterview_reports=len(data.reinterviews),
        total_experiences=len(data.experiences),
        pending_voice_reports=len(data.pending),
        days_since_owner_interview=(current - owner.first_interview).days,
        owner_interview_date=owner.first_interview,
        data_updated_at=data.data_updated_at,
        load_errors=data.load_errors,
        duplicate_warnings=data.duplicate_warnings,
    )

    latest: list[LatestUpdate] = []
    for report in sorted(
        data.reinterviews,
        key=lambda r: r.reported_date or r.reinterview_date or r.first_interview_date,
        reverse=True,
    )[:5]:
        latest.append(
            LatestUpdate(
                kind="reinterview",
                title=f"Report #{report.id}",
                subtitle=f"{report.category} · {report.report_status.value.replace('_', ' ')}",
                occurred_on=report.reported_date or report.reinterview_date,
                href="/tracker",
            )
        )
    for experience in data.experiences[:5]:
        latest.append(
            LatestUpdate(
                kind="experience",
                title=experience.public_name,
                subtitle=experience.outcome_label,
                occurred_on=experience.effective_sort_date,
                href=f"/experiences/{experience.slug}",
            )
        )
    latest = sorted(
        latest,
        key=lambda item: item.occurred_on or date.min,
        reverse=True,
    )[:8]

    # Keep gaps referenced so dashboard and tracker share the same helper path.
    _ = gaps
    return stats, group_views, estimate, latest
