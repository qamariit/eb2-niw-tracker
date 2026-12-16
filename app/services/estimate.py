"""Personal provisional reinterview window estimates."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from app.models.estimate import EstimateResult
from app.models.holiday import Holiday
from app.models.owner import OwnerConfig
from app.models.reinterview import ReinterviewReport
from app.services.gaps import build_gap_records, min_max_gaps


def holidays_overlapping_window(
    holidays: list[Holiday],
    start: date,
    end: date,
) -> list[Holiday]:
    """Return holidays whose date range overlaps [start, end] inclusive."""
    if end < start:
        start, end = end, start
    overlapping: list[Holiday] = []
    for holiday in holidays:
        holiday_end = holiday.end_date or holiday.date
        if holiday.date <= end and holiday_end >= start:
            overlapping.append(holiday)
    return overlapping


def calculate_owner_estimate(
    owner: OwnerConfig,
    reports: list[ReinterviewReport],
    holidays: list[Holiday],
    *,
    data_updated_at: datetime | None = None,
) -> EstimateResult:
    """Produce a provisional estimate from community gap observations.

    Critical rules:
    - Exclude reports without confirmed reinterview dates.
    - Do not use the owner's date in community report calculations.
    - Do not invent dates when the sample is insufficient.
    """
    community_reports = [
        report
        for report in reports
        if report.reinterview_date is not None
        and report.first_interview_date != owner.first_interview
    ]
    gap_records = build_gap_records(community_reports)
    calculated_at = datetime.now(UTC)

    if len(gap_records) < 1:
        return EstimateResult(
            available=False,
            sample_size=0,
            owner_first_interview=owner.first_interview,
            message=(
                "Insufficient valid community reports with confirmed reinterview dates "
                "to calculate a provisional estimate."
            ),
            calculated_at=calculated_at,
            data_updated_at=data_updated_at,
        )

    min_gap, max_gap = min_max_gaps(gap_records)
    assert min_gap is not None and max_gap is not None

    earliest = owner.first_interview + timedelta(days=min_gap)
    latest = owner.first_interview + timedelta(days=max_gap)
    overlapping = holidays_overlapping_window(holidays, earliest, latest)

    return EstimateResult(
        available=True,
        sample_size=len(gap_records),
        min_gap_days=min_gap,
        max_gap_days=max_gap,
        owner_first_interview=owner.first_interview,
        earliest_estimated_date=earliest,
        latest_estimated_date=latest,
        overlapping_holidays=overlapping,
        report_ids_used=[record.report_id for record in gap_records],
        message=(
            "Provisional mathematical estimate based on limited community reports. "
            "Not an official embassy timeline."
        ),
        calculated_at=calculated_at,
        data_updated_at=data_updated_at,
    )
