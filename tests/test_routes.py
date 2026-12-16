"""Website route and API tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

PAGES = [
    "/",
    "/healthz",
    "/robots.txt",
    "/sitemap.xml",
]


def test_all_pages_ok(client: TestClient) -> None:
    for path in PAGES:
        response = client.get(path)
        assert response.status_code == 200, path


def test_home_shows_responses_board(client: TestClient) -> None:
    response = client.get("/")
    text = response.text
    assert "All Responses by Date" in text
    assert "177" in text
    assert "Responses" in text
    assert "17 February" in text
    assert "22 January 2027" in text
    assert "Current" in text
    assert "Groups by interview date" in text
    assert "Farther back" in text
    assert "Latest reinterview email" in text
    assert "Latest email" in text
    assert 'href="/tracker"' not in text
    assert 'href="/timeline"' not in text
    assert 'href="/experiences"' not in text
    assert 'href="/prep"' not in text
    assert 'href="/about"' not in text


def test_tracker_filters_and_search(client: TestClient) -> None:
    response = client.get("/tracker", params={"category": "F3"})
    assert response.status_code == 200
    assert 'data-label="Report ID">0003</td>' in response.text
    assert 'data-label="Report ID">0002</td>' not in response.text

    response = client.get("/tracker", params={"q": "0007"})
    assert 'data-label="Report ID">0007</td>' in response.text
    assert "22 Jan 2027" in response.text or "2027-01-22" in response.text

    response = client.get("/tracker", params={"group": "group-2026-02-11"})
    assert response.status_code == 200
    assert 'data-label="Report ID">0001</td>' in response.text
    assert 'data-label="Report ID">0006</td>' in response.text


def test_experiences_filters(client: TestClient) -> None:
    response = client.get("/experiences", params={"outcome": "Administrative Processing"})
    assert response.status_code == 200
    assert "Nazeem Baig" in response.text
    assert "Muhammad Bilal" not in response.text

    response = client.get("/experiences", params={"location": "Tbilisi"})
    assert "Muhammad Bilal" in response.text


def test_pending_voice_notes_not_in_experience_count_copy(client: TestClient) -> None:
    response = client.get("/experiences")
    assert "Pending voice reports" in response.text
    assert "Jahanzaib Khalid" in response.text
    assert "not counted as completed" in response.text.lower()


def test_bajwa_post_date_not_treated_as_interview_date(client: TestClient) -> None:
    response = client.get("/experiences/bajwa")
    assert response.status_code == 200
    assert "post date" in response.text.lower()
    assert "Not interview date" in response.text or "not an interview date" in response.text.lower()


def test_timeline_can_hide_holidays(client: TestClient) -> None:
    with_holidays = client.get("/timeline", params={"holidays": "1"})
    without = client.get("/timeline", params={"holidays": "0"})
    assert "Holiday: Christmas" in with_holidays.text
    assert "Holiday: Christmas" not in without.text
    assert "Owner first interview" not in without.text
    assert "Priority date" not in without.text


def test_custom_404(client: TestClient) -> None:
    response = client.get("/experiences/does-not-exist")
    assert response.status_code == 404
    assert "Page not found" in response.text

    response = client.get("/no-such-page")
    assert response.status_code == 404


def test_api_endpoints(client: TestClient) -> None:
    endpoints = [
        "/api/site",
        "/api/owner",
        "/api/holidays",
        "/api/groups",
        "/api/reinterviews",
        "/api/gaps",
        "/api/estimate",
        "/api/experiences",
        "/api/pending",
        "/api/checklist",
        "/api/questions",
        "/api/tips",
        "/api/timeline",
        "/api/dashboard",
        "/api/meta",
        "/api/health",
    ]
    for path in endpoints:
        response = client.get(path)
        assert response.status_code == 200, path
        assert response.headers["content-type"].startswith("application/json")


def test_api_site_has_no_personal_dates(client: TestClient) -> None:
    payload = client.get("/api/site").json()
    assert "priority_date" not in payload
    assert "documentarily_qualified" not in payload
    assert "first_interview" not in payload
    assert payload["embassy"] == "US Embassy Islamabad"


def test_api_estimate_matches_service(client: TestClient) -> None:
    payload = client.get("/api/estimate").json()
    assert payload["available"] is True
    assert payload["min_gap_days"] == 304
    assert payload["max_gap_days"] == 339
    assert payload["sample_size"] == 6
    assert payload["earliest_estimated_date"] is None
    assert payload["latest_estimated_date"] is None

    projected = client.get("/api/estimate", params={"first_interview": "2026-04-08"}).json()
    assert projected["earliest_estimated_date"] == "2027-02-06"
    assert projected["latest_estimated_date"] == "2027-03-13"


def test_security_headers_present(client: TestClient) -> None:
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "Content-Security-Policy" in response.headers
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_sitemap_and_robots(client: TestClient) -> None:
    robots = client.get("/robots.txt")
    assert "Sitemap:" in robots.text
    sitemap = client.get("/sitemap.xml")
    assert "<urlset" in sitemap.text
    assert 'loc">http://testserver/</loc>' in sitemap.text or "http://testserver/" in sitemap.text
    assert "/prep" not in sitemap.text


def test_responses_board_page(client: TestClient) -> None:
    response = client.get("/", follow_redirects=True)
    assert response.status_code == 200
    assert "All Responses by Date" in response.text
    assert "177" in response.text
    assert "Islamabad" in response.text
    assert "Other" in response.text
    assert "April 2026" in response.text

    legacy = client.get("/board", follow_redirects=False)
    assert legacy.status_code == 307
    assert legacy.headers["location"] == "/"


def test_api_responses_board(client: TestClient) -> None:
    payload = client.get("/api/responses").json()
    assert payload["board"]["total_responses"] == 177
    assert payload["board"]["location_totals"]["Islamabad"] == 173
    assert payload["board"]["location_totals"]["Other"] == 4
    assert len(payload["board"]["months"]) == 16
