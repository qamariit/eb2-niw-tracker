"""Custom error response tests."""

from __future__ import annotations

from app.main import create_app
from fastapi.testclient import TestClient


def test_500_handler_renders_custom_page() -> None:
    app = create_app()

    @app.get("/__boom__")
    async def boom() -> None:
        raise RuntimeError("controlled failure")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/__boom__")
    assert response.status_code == 500
    assert "Server error" in response.text
