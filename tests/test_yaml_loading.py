"""YAML loading and validation tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from app.models.reinterview import ReinterviewReport
from app.repositories.data_store import DataStore
from app.repositories.yaml_loader import YamlLoadError, parse_model


def test_seed_yaml_loads_without_errors(store: DataStore) -> None:
    data = store.get_data()
    assert data.load_errors == []
    assert data.owner.immigration_category == "EB2 NIW"
    assert data.owner.first_interview.isoformat() == "2026-04-08"
    assert len(data.reinterviews) == 7
    assert len(data.experiences) == 5
    assert len(data.groups) == 4
    assert len(data.pending) == 3
    assert len(data.holidays) == 8


def test_invalid_yaml_raises_with_file_path(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text("id: [unterminated", encoding="utf-8")
    with pytest.raises(YamlLoadError) as exc:
        parse_model(path, ReinterviewReport)
    assert str(path) in str(exc.value)


def test_invalid_pydantic_record_identifies_file(tmp_path: Path) -> None:
    path = tmp_path / "0009.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "id": "0009",
                "category": "X",
                "first_interview_date": "2026-02-11",
                "reinterview_date": None,
                "email_received": True,
                "report_status": "reinterview_scheduled",
                "group_id": "group-2026-02-11",
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(YamlLoadError) as exc:
        parse_model(path, ReinterviewReport)
    assert "0009.yaml" in str(exc.value)


def test_invalid_records_are_not_silently_discarded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_dir = tmp_path / "data"
    for name in [
        "config",
        "groups",
        "reinterviews",
        "experiences",
        "pending",
        "attachments",
    ]:
        (data_dir / name).mkdir(parents=True)

    # Copy minimal valid owner/config from real data by writing stubs
    (data_dir / "config" / "owner.yaml").write_text(
        "\n".join(
            [
                "immigration_category: EB2 NIW",
                "priority_date: 2024-06-28",
                "documentarily_qualified: 2025-11-26",
                "first_interview: 2026-04-08",
                "embassy: US Embassy Islamabad",
                "timezone: Asia/Karachi",
            ]
        ),
        encoding="utf-8",
    )
    for filename, body in {
        "holidays.yaml": "holidays: []\n",
        "checklist.yaml": "items: []\n",
        "questions.yaml": "questions: []\n",
        "tips.yaml": "tips: []\n",
    }.items():
        (data_dir / "config" / filename).write_text(body, encoding="utf-8")
    (data_dir / "pending" / "voice-notes.yaml").write_text("items: []\n", encoding="utf-8")

    (data_dir / "reinterviews" / "bad.yaml").write_text(
        "id: bad\ncategory: X\nfirst_interview_date: not-a-date\n"
        "report_status: email_received_no_date\ngroup_id: g1\n",
        encoding="utf-8",
    )
    (data_dir / "reinterviews" / "ok.yaml").write_text(
        "\n".join(
            [
                'id: "0100"',
                "category: Not specified",
                "first_interview_date: 2026-02-11",
                "reinterview_date: 2026-12-18",
                "email_received: true",
                "scheduled_reinterview: true",
                "report_status: reinterview_scheduled",
                "group_id: group-2026-02-11",
            ]
        ),
        encoding="utf-8",
    )

    from app.config import Settings

    store = DataStore(settings=Settings(DATA_DIR=data_dir, APP_ENV="test"))
    data = store.get_data()
    assert len(data.reinterviews) == 1
    assert data.reinterviews[0].id == "0100"
    assert data.load_errors
    assert "bad.yaml" in data.load_errors[0]
