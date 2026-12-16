"""Lightweight accessibility smoke checks on rendered HTML."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient


def _count_h1(html: str) -> int:
    return len(re.findall(r"<h1\b", html, flags=re.IGNORECASE))


def test_pages_have_single_h1_and_skip_link(client: TestClient) -> None:
    paths = ["/", "/tracker", "/timeline", "/experiences", "/prep", "/about"]
    for path in paths:
        html = client.get(path).text
        assert _count_h1(html) == 1, path
        assert 'href="#main"' in html
        assert 'id="main"' in html
        assert "<html" in html and 'lang="en"' in html


def test_tables_have_headers(client: TestClient) -> None:
    html = client.get("/tracker").text
    assert '<th scope="col">Report ID</th>' in html
    assert "<caption" in html


def test_forms_have_labels(client: TestClient) -> None:
    html = client.get("/tracker").text
    assert "<label>" in html
    assert 'role="search"' in html
