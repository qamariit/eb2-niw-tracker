"""Timeline event assembly from validated datasets."""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field

from app.models.estimate import EstimateResult
from app.models.experience import Experience
from app.models.group import InterviewGroup
from app.models.holiday import Holiday
from app.models.owner import OwnerConfig
from app.models.reinterview import ReinterviewReport


class TimelineEventType(str, Enum):
    OWNER = "owner"
    GROUP = "group"
    REINTERVIEW_EMAIL = "reinterview_email"
    EXPERIENCE = "experience"
    APPROVAL = "approval"
    ADMIN_PROCESSING = "administrative_processing"
    ESTIMATE = "estimate"
    HOLIDAY = "holiday"


class TimelineEvent(BaseModel):
    """A single timeline entry for the UI."""

    id: str
    date: date
    end_date: date | None = None
    title: str
    description: str
    event_type: TimelineEventType
    is_estimate: bool = False
    is_approximate: bool = False
    is_verified: bool = False
    icon: str = "circle"
    meta: dict[str, str] = Field(default_factory=dict)


def build_timeline(
    owner: OwnerConfig,
    groups: list[InterviewGroup],
    reports: list[ReinterviewReport],
    experiences: list[Experience],
    holidays: list[Holiday],
    estimate: EstimateResult,
    *,
    include_holidays: bool = True,
) -> list[TimelineEvent]:
    """Assemble a chronological timeline from all validated sources."""
    events: list[TimelineEvent] = []

    events.append(
        TimelineEvent(
            id="owner-pd",
            date=owner.priority_date,
            title="Priority date",
            description=f"{owner.immigration_category} priority date.",
            event_type=TimelineEventType.OWNER,
            is_verified=True,
            icon="flag",
        )
    )
    events.append(
        TimelineEvent(
            id="owner-dq",
            date=owner.documentarily_qualified,
            title="Documentarily qualified",
            description="Case marked documentarily qualified.",
            event_type=TimelineEventType.OWNER,
            is_verified=True,
            icon="check",
        )
    )
    events.append(
        TimelineEvent(
            id="owner-interview",
            date=owner.first_interview,
            title="Owner first interview",
            description=f"First interview at {owner.embassy}.",
            event_type=TimelineEventType.OWNER,
            is_verified=True,
            icon="user",
        )
    )

    for group in groups:
        precision = (
            "Month-level group date"
            if group.date_precision.value == "month"
            else "First interview group"
        )
        events.append(
            TimelineEvent(
                id=f"group-{group.id}",
                date=group.first_interview_date,
                title=f"First interviews: {group.label}",
                description=precision,
                event_type=TimelineEventType.GROUP,
                is_approximate=group.date_precision.value != "exact",
                icon="users",
                meta={"group_id": group.id},
            )
        )

    for report in reports:
        if report.email_received or report.reinterview_date:
            event_date = report.reinterview_date or report.reported_date
            if event_date is None:
                continue
            if report.reinterview_date is None:
                title = f"Reinterview email reported (#{report.id})"
                description = (
                    "Email received with no confirmed reinterview date. "
                    "Excluded from gap calculations."
                )
            else:
                title = f"Scheduled reinterview (#{report.id})"
                description = (
                    f"Category: {report.category}. "
                    f"First interview {report.first_interview_date.isoformat()}."
                )
            events.append(
                TimelineEvent(
                    id=f"reinterview-{report.id}",
                    date=event_date,
                    title=title,
                    description=description,
                    event_type=TimelineEventType.REINTERVIEW_EMAIL,
                    is_approximate=report.date_approximate,
                    is_verified=report.verified,
                    icon="mail",
                    meta={"report_id": report.id},
                )
            )

    for experience in experiences:
        if experience.date_is_post_date:
            if experience.post_date is None:
                continue
            events.append(
                TimelineEvent(
                    id=f"exp-post-{experience.id}",
                    date=experience.post_date,
                    title=f"Update posted: {experience.public_name}",
                    description=(
                        f"{experience.outcome_label}. "
                        "Date shown is a social media post date, not an interview date."
                    ),
                    event_type=(
                        TimelineEventType.APPROVAL
                        if experience.outcome.value in {"approved", "visa_issued"}
                        else TimelineEventType.EXPERIENCE
                    ),
                    is_approximate=True,
                    is_verified=experience.verified,
                    icon="megaphone",
                    meta={"slug": experience.slug},
                )
            )
            continue

        if experience.interview_date is None:
            continue

        if experience.outcome.value == "administrative_processing":
            event_type = TimelineEventType.ADMIN_PROCESSING
            icon = "hourglass"
        elif experience.outcome.value in {"approved", "visa_issued", "conditional_approval"}:
            event_type = TimelineEventType.APPROVAL
            icon = "badge"
        else:
            event_type = TimelineEventType.EXPERIENCE
            icon = "chat"

        events.append(
            TimelineEvent(
                id=f"exp-{experience.id}",
                date=experience.interview_date,
                title=(
                    f"{experience.interview_type.replace('_', ' ').title()}: "
                    f"{experience.public_name}"
                ),
                description=f"{experience.outcome_label}. {experience.location or ''}".strip(),
                event_type=event_type,
                is_approximate=experience.interview_date_approximate,
                is_verified=experience.verified,
                icon=icon,
                meta={"slug": experience.slug},
            )
        )

    if estimate.available and estimate.earliest_estimated_date and estimate.latest_estimated_date:
        events.append(
            TimelineEvent(
                id="estimate-window",
                date=estimate.earliest_estimated_date,
                end_date=estimate.latest_estimated_date,
                title="Provisional estimated reinterview window",
                description=(
                    f"Mathematical estimate from {estimate.sample_size} community report(s). "
                    "Not an official embassy timeline."
                ),
                event_type=TimelineEventType.ESTIMATE,
                is_estimate=True,
                is_approximate=True,
                icon="calendar",
            )
        )

    if include_holidays:
        for holiday in holidays:
            events.append(
                TimelineEvent(
                    id=f"holiday-{holiday.id}",
                    date=holiday.date,
                    end_date=holiday.end_date,
                    title=f"Holiday: {holiday.name}",
                    description=(
                        f"{holiday.label_suffix}. {holiday.notes or ''} "
                        "Approximate/unverified dates are not official embassy closures."
                    ).strip(),
                    event_type=TimelineEventType.HOLIDAY,
                    is_approximate=holiday.certainty.value != "confirmed",
                    is_verified=holiday.is_official_confirmed,
                    icon="building",
                    meta={"certainty": holiday.certainty.value},
                )
            )

    return sorted(events, key=lambda event: (event.date, event.title))
