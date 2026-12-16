"""Community gap statistics and optional visitor-side window projection."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from app.models.estimate import EstimateResult
from app.models.holiday import Holiday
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


def calculate_community_estimate(
    reports: list[ReinterviewReport],
    holidays: list[Holiday],
    *,
    reference_first_interview: date | None = None,
    data_updated_at: datetime | None = None,
) -> EstimateResult:
    """Summarize community gaps and optionally project a window.

    Critical rules:
    - Exclude reports without confirmed reinterview dates.
    - Never read personal case dates from server-stored site config.
    - Projected earliest/latest dates require an explicit reference date
      supplied by the caller (for example a browser-only calculator).
    """
    gap_records = build_gap_records(
        [report for report in reports if report.reinterview_date is not None]
    )
    calculated_at = datetime.now(UTC)

    if len(gap_records) < 1:
        return EstimateResult(
            available=False,
            sample_size=0,
            message=(
                "Insufficient valid community reports with confirmed reinterview dates "
                "to calculate provisional gap statistics."
            ),
            calculated_at=calculated_at,
            data_updated_at=data_updated_at,
        )

    min_gap, max_gap = min_max_gaps(gap_records)
    assert min_gap is not None and max_gap is not None

    earliest = None
    latest = None
    overlapping: list[Holiday] = []
    if reference_first_interview is not None:
        earliest = reference_first_interview + timedelta(days=min_gap)
        latest = reference_first_interview + timedelta(days=max_gap)
        overlapping = holidays_overlapping_window(holidays, earliest, latest)

    return EstimateResult(
        available=True,
        sample_size=len(gap_records),
        min_gap_days=min_gap,
        max_gap_days=max_gap,
        reference_first_interview=reference_first_interview,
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


# Backward-compatible name used by older call sites/tests.
def calculate_owner_estimate(
    owner,
    reports: list[ReinterviewReport],
    holidays: list[Holiday],
    *,
    data_updated_at: datetime | None = None,
    reference_first_interview: date | None = None,
) -> EstimateResult:
    """Compatibility wrapper; ignores personal fields on site config."""
    _ = owner
    return calculate_community_estimate(
        reports,
        holidays,
        reference_first_interview=reference_first_interview,
        data_updated_at=data_updated_at,
    )
