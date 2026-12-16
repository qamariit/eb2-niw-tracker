"""Group status calculation tests."""

from __future__ import annotations

from app.models.common import GroupStatus
from app.repositories.data_store import DataStore
from app.services.groups import compute_group_statuses


def test_group_statuses_from_seed_data(store: DataStore) -> None:
    data = store.get_data()
    views = {view.group.id: view for view in compute_group_statuses(data.groups, data.reinterviews)}

    assert views["group-2026-02-11"].status == GroupStatus.DONE
    assert views["group-2026-02-11"].report_count == 3
    assert views["group-2026-02-17"].status == GroupStatus.DONE
    assert views["group-2026-02-17"].report_count == 4
    assert views["group-2026-03"].status == GroupStatus.NO_REPORTS_YET
    assert views["group-2026-03"].report_count == 0
    assert views["group-2026-04-08"].status == GroupStatus.NO_REPORTS_YET
    assert views["group-2026-04-08"].group.is_owner_group is False
