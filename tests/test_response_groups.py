"""Interview-date group calculations."""

from __future__ import annotations

from datetime import date

from app.repositories.data_store import DataStore
from app.services.response_groups import build_interview_date_groups


def test_interview_date_groups_cover_all_responses(store: DataStore) -> None:
    data = store.get_data()
    board = data.responses_board
    assert board is not None
    summary = build_interview_date_groups(board, data.reinterviews)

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


def test_latest_reinterview_email_group_is_17_feb(store: DataStore) -> None:
    data = store.get_data()
    board = data.responses_board
    assert board is not None
    summary = build_interview_date_groups(board, data.reinterviews)

    assert summary.latest_reinterview_email_date == date(2026, 2, 17)
    assert summary.latest_reinterview_email_group is not None
    assert summary.latest_reinterview_email_group.is_latest_reinterview_email_group is True
    assert date(2027, 1, 22) in summary.latest_reinterview_email_group.reinterview_dates

    feb_17 = next(group for group in summary.groups if group.interview_date == date(2026, 2, 17))
    assert feb_17.has_reinterview_email is True
    assert feb_17.is_latest_reinterview_email_group is True
    assert sum(1 for group in summary.groups if group.is_latest_reinterview_email_group) == 1
