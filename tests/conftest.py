"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.main import create_app
from app.repositories.data_store import DataStore, reset_data_store
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


@pytest.fixture()
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Use the real seed data directory by default."""
    get_settings.cache_clear()
    reset_data_store()
    monkeypatch.setenv("DATA_DIR", str(DATA_DIR))
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("BASE_URL", "http://testserver")
    settings = Settings(DATA_DIR=DATA_DIR, APP_ENV="test", BASE_URL="http://testserver")
    get_settings.cache_clear()
    return settings


@pytest.fixture()
def client(settings: Settings) -> TestClient:
    reset_data_store()
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    reset_data_store()
    get_settings.cache_clear()


@pytest.fixture()
def store(settings: Settings) -> DataStore:
    reset_data_store()
    return DataStore(settings=settings)
