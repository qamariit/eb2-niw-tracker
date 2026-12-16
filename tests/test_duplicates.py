"""Duplicate detection tests."""

from __future__ import annotations

from datetime import date

from app.models.common import ReportStatus
from app.models.reinterview import ReinterviewReport
from app.repositories.data_store import DataStore


def test_duplicate_report_ids_are_flagged(store: DataStore) -> None:
    reports = [
        ReinterviewReport(
            id="0002",
            category="Not specified",
            first_interview_date=date(2026, 2, 17),
            reinterview_date=date(2026, 12, 18),
            email_received=True,
            scheduled_reinterview=True,
            report_status=ReportStatus.REINTERVIEW_SCHEDULED,
            group_id="group-2026-02-17",
        ),
        ReinterviewReport(
            id="0002",
            category="Not specified",
            first_interview_date=date(2026, 2, 17),
            reinterview_date=date(2026, 12, 18),
            email_received=True,
            scheduled_reinterview=True,
            report_status=ReportStatus.REINTERVIEW_SCHEDULED,
            group_id="group-2026-02-17",
        ),
    ]
    warnings = store._detect_duplicates(reports, [], [])
    assert any("Duplicate reinterview id" in warning for warning in warnings)


def test_near_duplicate_content_warning(store: DataStore) -> None:
    reports = [
        ReinterviewReport(
            id="0002",
            category="Not specified",
            first_interview_date=date(2026, 2, 17),
            reinterview_date=date(2026, 12, 18),
            email_received=True,
            scheduled_reinterview=True,
            report_status=ReportStatus.REINTERVIEW_SCHEDULED,
            group_id="group-2026-02-17",
        ),
        ReinterviewReport(
            id="0005",
            category="Not specified",
            first_interview_date=date(2026, 2, 17),
            reinterview_date=date(2026, 12, 18),
            email_received=True,
            scheduled_reinterview=True,
            report_status=ReportStatus.REINTERVIEW_SCHEDULED,
            group_id="group-2026-02-17",
        ),
    ]
    warnings = store._detect_duplicates(reports, [], [])
    assert any("Possible duplicate reinterview content" in warning for warning in warnings)


def test_seed_data_duplicate_content_warning_for_matching_reports(store: DataStore) -> None:
    data = store.get_data()
    # Reports 0002 and 0005 share first date, reinterview date, category, and group.
    assert any("0002" in warning and "0005" in warning for warning in data.duplicate_warnings)
