"""Cross-surface data consistency tests."""

from __future__ import annotations

from app.repositories.data_store import DataStore
from app.services.estimate import calculate_community_estimate
from app.services.gaps import build_gap_records
from fastapi.testclient import TestClient


def test_home_board_and_api_share_same_response_totals(
    client: TestClient, store: DataStore
) -> None:
    data = store.get_data()
    board = data.responses_board
    assert board is not None

    home = client.get("/")
    api = client.get("/api/responses").json()

    assert board.total_responses == 177
    assert api["board"]["total_responses"] == 177
    assert "177" in home.text
    assert "All Responses by Date" in home.text
    assert str(board.location_totals["Islamabad"]) in home.text


def test_gap_api_still_consistent(client: TestClient, store: DataStore) -> None:
    data = store.get_data()
    gaps = build_gap_records(data.reinterviews)
    estimate = calculate_community_estimate(data.reinterviews, data.holidays)
    api_gaps = client.get("/api/gaps").json()
    api_estimate = client.get("/api/estimate").json()

    assert len(gaps) == len(api_gaps["items"]) == 6
    assert estimate.min_gap_days == api_estimate["min_gap_days"] == 304


def test_missing_dates_never_rendered_as_zero_gap(client: TestClient) -> None:
    api = client.get("/api/reinterviews").json()
    report_one = next(item for item in api["items"] if item["id"] == "0001")
    assert report_one["gap_days"] is None
    assert report_one["reinterview_date"] is None
