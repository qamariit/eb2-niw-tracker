"""Gap calculation and community estimate tests."""

from __future__ import annotations

from datetime import date

from app.models.common import Certainty, SourceType
from app.models.holiday import Holiday
from app.repositories.data_store import DataStore
from app.services.estimate import calculate_community_estimate, holidays_overlapping_window
from app.services.gaps import build_gap_records, min_max_gaps


def test_missing_reinterview_date_excluded_from_gaps(store: DataStore) -> None:
    data = store.get_data()
    records = build_gap_records(data.reinterviews)
    assert all(record.report_id != "0001" for record in records)
    assert len(records) == 6


def test_gap_values_match_seed_expectations(store: DataStore) -> None:
    records = build_gap_records(store.get_data().reinterviews)
    by_id = {record.report_id: record.gap_days for record in records}
    assert by_id["0002"] == 304
    assert by_id["0003"] == 310
    assert by_id["0004"] == 307
    assert by_id["0005"] == 304
    assert by_id["0006"] == 307
    assert by_id["0007"] == 339
    min_gap, max_gap = min_max_gaps(records)
    assert min_gap == 304
    assert max_gap == 339


def test_community_estimate_without_personal_dates(store: DataStore) -> None:
    data = store.get_data()
    estimate = calculate_community_estimate(
        data.reinterviews,
        data.holidays,
        data_updated_at=data.data_updated_at,
    )
    assert estimate.available is True
    assert estimate.sample_size == 6
    assert estimate.min_gap_days == 304
    assert estimate.max_gap_days == 339
    assert estimate.reference_first_interview is None
    assert estimate.earliest_estimated_date is None
    assert estimate.latest_estimated_date is None
    assert "0001" not in estimate.report_ids_used


def test_projected_window_requires_explicit_reference(store: DataStore) -> None:
    data = store.get_data()
    estimate = calculate_community_estimate(
        data.reinterviews,
        data.holidays,
        reference_first_interview=date(2026, 4, 8),
    )
    assert estimate.earliest_estimated_date == date(2027, 2, 6)
    assert estimate.latest_estimated_date == date(2027, 3, 13)
    assert estimate.reference_first_interview == date(2026, 4, 8)


def test_estimate_insufficient_reports(store: DataStore) -> None:
    data = store.get_data()
    only_incomplete = [r for r in data.reinterviews if r.id == "0001"]
    estimate = calculate_community_estimate(only_incomplete, data.holidays)
    assert estimate.available is False
    assert "Insufficient" in (estimate.message or "")


def test_holiday_overlap_detection() -> None:
    holidays = [
        Holiday(
            id="h1",
            date=date(2027, 2, 8),
            name="Ramadan start",
            certainty=Certainty.APPROXIMATE,
            source_type=SourceType.COMMUNITY_ESTIMATE,
        ),
        Holiday(
            id="h2",
            date=date(2027, 3, 23),
            name="Pakistan Day",
            certainty=Certainty.CONFIRMED,
            source_type=SourceType.OFFICIAL,
        ),
        Holiday(
            id="h3",
            date=date(2027, 3, 9),
            end_date=date(2027, 3, 11),
            name="Eid ul Fitr",
            certainty=Certainty.APPROXIMATE,
            source_type=SourceType.COMMUNITY_ESTIMATE,
        ),
    ]
    overlapping = holidays_overlapping_window(holidays, date(2027, 2, 6), date(2027, 3, 13))
    ids = {item.id for item in overlapping}
    assert ids == {"h1", "h3"}


def test_site_config_has_no_personal_case_dates(store: DataStore) -> None:
    site = store.get_data().site
    payload = site.model_dump()
    assert "priority_date" not in payload
    assert "documentarily_qualified" not in payload
    assert "first_interview" not in payload
