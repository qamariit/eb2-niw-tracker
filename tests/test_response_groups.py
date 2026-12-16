"""Interview-date group calculations."""

from __future__ import annotations

from app.repositories.data_store import DataStore
from app.services.response_groups import build_interview_date_groups


def test_interview_date_groups_cover_all_responses(store: DataStore) -> None:
    board = store.get_data().responses_board
    assert board is not None
    summary = build_interview_date_groups(board)

    assert summary.total_groups == len(summary.groups)
    assert summary.total_groups > 1
    assert sum(group.response_count for group in summary.groups) == board.total_responses
    assert summary.far_groups + summary.mid_groups + summary.recent_groups == summary.total_groups
    assert summary.span_days == (board.latest_date - board.earliest_date).days

    earliest = summary.groups[0]
    latest = summary.groups[-1]
    assert earliest.interview_date == board.earliest_date
    assert latest.interview_date == board.latest_date
    assert earliest.farness == "far"
    assert latest.farness == "recent"
    assert earliest.days_from_latest >= latest.days_from_latest
