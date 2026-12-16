"""Cross-surface data consistency tests."""

from __future__ import annotations

from app.repositories.data_store import DataStore
from app.services.estimate import calculate_owner_estimate
from app.services.gaps import build_gap_records
from app.services.stats import build_dashboard
from fastapi.testclient import TestClient


def test_dashboard_tracker_timeline_api_share_same_source(
    client: TestClient, store: DataStore
) -> None:
    data = store.get_data()
    gaps = build_gap_records(data.reinterviews)
    estimate = calculate_owner_estimate(
        data.owner, data.reinterviews, data.holidays, data_updated_at=data.data_updated_at
    )
    stats, group_views, dash_estimate, _ = build_dashboard(data)

    dashboard = client.get("/")
    tracker = client.get("/tracker")
    timeline = client.get("/timeline")
    api_dashboard = client.get("/api/dashboard").json()
    api_gaps = client.get("/api/gaps").json()
    api_estimate = client.get("/api/estimate").json()

    assert stats.total_reinterview_reports == len(data.reinterviews)
    assert api_dashboard["stats"]["total_reinterview_reports"] == len(data.reinterviews)
    assert str(stats.total_reinterview_reports) in dashboard.text

    assert len(gaps) == len(api_gaps["items"]) == 6
    assert dash_estimate.min_gap_days == estimate.min_gap_days == api_estimate["min_gap_days"]
    assert "304" in dashboard.text and "304" in tracker.text
    assert "Provisional estimated reinterview window" in timeline.text
    assert estimate.latest_estimated_date.isoformat() == api_estimate["latest_estimated_date"]

    done_groups = sum(1 for view in group_views if view.status.value == "done")
    assert done_groups == api_dashboard["stats"]["groups_with_emails"] == 2


def test_missing_dates_never_rendered_as_zero_gap(client: TestClient) -> None:
    response = client.get("/tracker")
    assert "n/a" in response.text
    # Ensure report 0001 is present without a fabricated numeric gap cell of 0 beside it
    assert "0001" in response.text
    api = client.get("/api/reinterviews").json()
    report_one = next(item for item in api["items"] if item["id"] == "0001")
    assert report_one["gap_days"] is None
    assert report_one["reinterview_date"] is None
