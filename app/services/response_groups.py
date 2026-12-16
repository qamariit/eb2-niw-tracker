"""Group response-form entries by interview date."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from pydantic import BaseModel, Field

from app.models.reinterview import ReinterviewReport
from app.models.responses import ResponseEntry, ResponsesBoard


class InterviewDateGroup(BaseModel):
    """One interview-date cohort derived from the responses board."""

    interview_date: date
    response_count: int
    response_ids: list[str] = Field(default_factory=list)
    location_counts: dict[str, int] = Field(default_factory=dict)
    days_from_earliest: int
    days_from_latest: int
    farness: str
    farness_label: str
    position_percent: float
    has_reinterview_email: bool = False
    is_latest_reinterview_email_group: bool = False
    reinterview_dates: list[date] = Field(default_factory=list)
    reinterview_report_ids: list[str] = Field(default_factory=list)


class InterviewDateGroupSummary(BaseModel):
    """Aggregate view of interview-date groups."""

    total_groups: int
    far_groups: int
    mid_groups: int
    recent_groups: int
    groups_with_reinterview_email: int = 0
    latest_reinterview_email_date: date | None = None
    latest_reinterview_email_group: InterviewDateGroup | None = None
    largest_group_date: date | None = None
    largest_group_count: int = 0
    span_days: int = 0
    groups: list[InterviewDateGroup] = Field(default_factory=list)


def _farness_for(days_from_latest: int, span_days: int) -> tuple[str, str]:
    """Classify how far a date sits from the latest interview date."""
    if span_days <= 0:
        return "recent", "Latest wave"
    ratio = days_from_latest / span_days
    if ratio >= (2 / 3):
        return "far", "Farther back"
    if ratio >= (1 / 3):
        return "mid", "Middle of the range"
    return "recent", "Closer to latest"


def _latest_email_first_interview(
    reports: list[ReinterviewReport],
) -> date | None:
    """Return the first-interview date of the latest reported reinterview email."""
    email_reports = [
        report for report in reports if report.email_received or report.reinterview_date is not None
    ]
    if not email_reports:
        return None

    def sort_key(report: ReinterviewReport) -> tuple:
        return (
            report.reported_date or date.min,
            report.reinterview_date or date.min,
            report.id,
        )

    latest = max(email_reports, key=sort_key)
    return latest.first_interview_date


def build_interview_date_groups(
    board: ResponsesBoard,
    reinterview_reports: list[ReinterviewReport] | None = None,
) -> InterviewDateGroupSummary:
    """Group every response by exact interview date and rank how far each group is."""
    reports = reinterview_reports or []
    reports_by_first_date: dict[date, list[ReinterviewReport]] = defaultdict(list)
    for report in reports:
        if report.email_received or report.reinterview_date is not None:
            reports_by_first_date[report.first_interview_date].append(report)

    latest_email_first_date = _latest_email_first_interview(reports)

    by_date: dict[date, list[ResponseEntry]] = defaultdict(list)
    for month in board.months:
        for entry in month.entries:
            by_date[entry.date].append(entry)

    span_days = (board.latest_date - board.earliest_date).days
    groups: list[InterviewDateGroup] = []
    for interview_date in sorted(by_date.keys()):
        entries = sorted(by_date[interview_date], key=lambda item: item.id)
        location_counts: dict[str, int] = defaultdict(int)
        for entry in entries:
            location_counts[entry.location] += 1
        days_from_latest = (board.latest_date - interview_date).days
        days_from_earliest = (interview_date - board.earliest_date).days
        farness, farness_label = _farness_for(days_from_latest, span_days)
        position_percent = 0.0 if span_days <= 0 else round(100 * days_from_earliest / span_days, 1)
        linked_reports = reports_by_first_date.get(interview_date, [])
        reinterview_dates = sorted(
            {
                report.reinterview_date
                for report in linked_reports
                if report.reinterview_date is not None
            }
        )
        groups.append(
            InterviewDateGroup(
                interview_date=interview_date,
                response_count=len(entries),
                response_ids=[entry.id for entry in entries],
                location_counts=dict(location_counts),
                days_from_earliest=days_from_earliest,
                days_from_latest=days_from_latest,
                farness=farness,
                farness_label=farness_label,
                position_percent=position_percent,
                has_reinterview_email=bool(linked_reports),
                is_latest_reinterview_email_group=interview_date == latest_email_first_date,
                reinterview_dates=reinterview_dates,
                reinterview_report_ids=[report.id for report in linked_reports],
            )
        )

    largest = max(groups, key=lambda item: item.response_count) if groups else None
    latest_email_group = next(
        (group for group in groups if group.is_latest_reinterview_email_group),
        None,
    )
    # If the highlighted first-interview date has no matching response-board entries,
    # still surface a synthetic highlight from reinterview data alone.
    if latest_email_group is None and latest_email_first_date is not None:
        linked_reports = reports_by_first_date.get(latest_email_first_date, [])
        reinterview_dates = sorted(
            {
                report.reinterview_date
                for report in linked_reports
                if report.reinterview_date is not None
            }
        )
        latest_email_group = InterviewDateGroup(
            interview_date=latest_email_first_date,
            response_count=0,
            response_ids=[],
            location_counts={},
            days_from_earliest=(latest_email_first_date - board.earliest_date).days,
            days_from_latest=(board.latest_date - latest_email_first_date).days,
            farness="mid",
            farness_label="Reinterview email cohort",
            position_percent=0.0,
            has_reinterview_email=True,
            is_latest_reinterview_email_group=True,
            reinterview_dates=reinterview_dates,
            reinterview_report_ids=[report.id for report in linked_reports],
        )

    return InterviewDateGroupSummary(
        total_groups=len(groups),
        far_groups=sum(1 for group in groups if group.farness == "far"),
        mid_groups=sum(1 for group in groups if group.farness == "mid"),
        recent_groups=sum(1 for group in groups if group.farness == "recent"),
        groups_with_reinterview_email=sum(1 for group in groups if group.has_reinterview_email),
        latest_reinterview_email_date=latest_email_first_date,
        latest_reinterview_email_group=latest_email_group,
        largest_group_date=largest.interview_date if largest else None,
        largest_group_count=largest.response_count if largest else 0,
        span_days=span_days,
        groups=groups,
    )
