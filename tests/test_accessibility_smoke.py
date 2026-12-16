"""Lightweight accessibility smoke checks on rendered HTML."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient


def _count_h1(html: str) -> int:
    return len(re.findall(r"<h1\b", html, flags=re.IGNORECASE))


def test_pages_have_single_h1_and_skip_link(client: TestClient) -> None:
    html = client.get("/").text
    assert _count_h1(html) == 1
    assert 'href="#main"' in html
    assert 'id="main"' in html
    assert "<html" in html and 'lang="en"' in html


def test_board_lists_are_marked_up(client: TestClient) -> None:
    html = client.get("/").text
    assert "<ul" in html
    assert "response-list" in html
