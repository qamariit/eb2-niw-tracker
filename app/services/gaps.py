"""Reinterview gap calculations."""

from __future__ import annotations

from app.models.reinterview import GapRecord, ReinterviewReport


def build_gap_records(reports: list[ReinterviewReport]) -> list[GapRecord]:
    """Build gap records for reports with confirmed first and reinterview dates.

    Reports missing either date are excluded. Approximate-only flags are still
    included when both dates exist, but callers may filter further.
    """
    records: list[GapRecord] = []
    for report in reports:
        gap = report.gap_days()
        if gap is None or report.reinterview_date is None:
            continue
        records.append(
            GapRecord(
                report_id=report.id,
                category=report.category,
                first_interview_date=report.first_interview_date,
                reinterview_date=report.reinterview_date,
                gap_days=gap,
                report_status=report.report_status,
                reported_date=report.reported_date,
                source_notes=report.source_notes,
                verified=report.verified,
                date_approximate=report.date_approximate,
            )
        )
    return sorted(records, key=lambda item: (item.gap_days, item.report_id))


def min_max_gaps(records: list[GapRecord]) -> tuple[int | None, int | None]:
    """Return minimum and maximum observed gaps."""
    if not records:
        return None, None
    gaps = [record.gap_days for record in records]
    return min(gaps), max(gaps)
