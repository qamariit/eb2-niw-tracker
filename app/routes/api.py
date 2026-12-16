"""Read-only JSON API endpoints."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.repositories.data_store import get_data_store
from app.services.estimate import calculate_community_estimate
from app.services.gaps import build_gap_records
from app.services.groups import compute_group_statuses
from app.services.response_groups import build_interview_date_groups
from app.services.stats import build_dashboard
from app.services.timeline import build_timeline

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health")
async def api_health() -> dict:
    """API health probe."""
    return {"status": "ok"}


@router.get("/site")
@router.get("/owner")
async def api_site() -> dict:
    """Public site configuration only (no personal case dates)."""
    data = get_data_store().get_data()
    return data.site.model_dump(mode="json")


@router.get("/holidays")
async def api_holidays() -> dict:
    data = get_data_store().get_data()
    return {
        "items": [item.model_dump(mode="json") for item in data.holidays],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/groups")
async def api_groups() -> dict:
    data = get_data_store().get_data()
    views = compute_group_statuses(data.groups, data.reinterviews)
    return {
        "items": [view.model_dump(mode="json") for view in views],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/reinterviews")
async def api_reinterviews(
    q: str = Query(default=""),
    category: str = Query(default=""),
    group: str = Query(default=""),
) -> dict:
    data = get_data_store().get_data()
    reports = data.reinterviews
    query = q.strip().lower()
    if query:
        reports = [
            report
            for report in reports
            if query in report.id.lower() or query in report.category.lower()
        ]
    if category:
        reports = [report for report in reports if report.category == category]
    if group:
        reports = [report for report in reports if report.group_id == group]
    gaps = {record.report_id: record for record in build_gap_records(data.reinterviews)}
    items = []
    for report in reports:
        payload = report.model_dump(mode="json")
        gap = gaps.get(report.id)
        payload["gap_days"] = gap.gap_days if gap else None
        items.append(payload)
    return {"items": items, "updated_at": data.data_updated_at.isoformat()}


@router.get("/gaps")
async def api_gaps() -> dict:
    data = get_data_store().get_data()
    records = build_gap_records(data.reinterviews)
    return {
        "items": [record.model_dump(mode="json") for record in records],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/estimate")
async def api_estimate(
    first_interview: Annotated[
        date | None,
        Query(description="Optional visitor first-interview date for a provisional window."),
    ] = None,
) -> dict:
    data = get_data_store().get_data()
    estimate = calculate_community_estimate(
        data.reinterviews,
        data.holidays,
        reference_first_interview=first_interview,
        data_updated_at=data.data_updated_at,
    )
    return estimate.model_dump(mode="json")


@router.get("/experiences")
async def api_experiences(
    q: str = Query(default=""),
    outcome: str = Query(default=""),
) -> dict:
    data = get_data_store().get_data()
    items = data.experiences
    query = q.strip().lower()
    if query:
        items = [
            item
            for item in items
            if query in item.public_name.lower() or query in item.outcome_label.lower()
        ]
    if outcome:
        items = [item for item in items if item.outcome.value == outcome]
    return {
        "items": [item.model_dump(mode="json") for item in items],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/experiences/{slug}")
async def api_experience_detail(slug: str) -> dict:
    experience = get_data_store().get_experience_by_slug(slug)
    if experience is None:
        raise HTTPException(status_code=404, detail="Experience not found")
    return experience.model_dump(mode="json")


@router.get("/pending")
async def api_pending() -> dict:
    data = get_data_store().get_data()
    return {
        "items": [item.model_dump(mode="json") for item in data.pending],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/checklist")
async def api_checklist() -> dict:
    data = get_data_store().get_data()
    return {"items": [item.model_dump(mode="json") for item in data.checklist]}


@router.get("/questions")
async def api_questions() -> dict:
    data = get_data_store().get_data()
    return {"items": [item.model_dump(mode="json") for item in data.questions]}


@router.get("/tips")
async def api_tips() -> dict:
    data = get_data_store().get_data()
    return {"items": [item.model_dump(mode="json") for item in data.tips]}


@router.get("/timeline")
async def api_timeline(holidays: str = Query(default="1")) -> dict:
    data = get_data_store().get_data()
    estimate = calculate_community_estimate(
        data.reinterviews,
        data.holidays,
        data_updated_at=data.data_updated_at,
    )
    events = build_timeline(
        data.groups,
        data.reinterviews,
        data.experiences,
        data.holidays,
        estimate,
        include_holidays=holidays != "0",
    )
    return {
        "items": [event.model_dump(mode="json") for event in events],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/dashboard")
async def api_dashboard() -> dict:
    data = get_data_store().get_data()
    stats, group_views, estimate, latest = build_dashboard(data)
    return {
        "stats": stats.model_dump(mode="json"),
        "groups": [view.model_dump(mode="json") for view in group_views],
        "estimate": estimate.model_dump(mode="json"),
        "latest": [item.model_dump(mode="json") for item in latest],
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/responses")
async def api_responses() -> dict:
    data = get_data_store().get_data()
    board = data.responses_board
    if board is None:
        raise HTTPException(status_code=404, detail="Responses board not loaded")
    date_groups = build_interview_date_groups(board, data.reinterviews)
    return {
        "board": board.model_dump(mode="json"),
        "interview_date_groups": date_groups.model_dump(mode="json"),
        "updated_at": data.data_updated_at.isoformat(),
    }


@router.get("/meta")
async def api_meta() -> dict:
    data = get_data_store().get_data()
    board = data.responses_board
    return {
        "updated_at": data.data_updated_at.isoformat(),
        "loaded_at": data.loaded_at.isoformat(),
        "load_errors": data.load_errors,
        "duplicate_warnings": data.duplicate_warnings,
        "counts": {
            "groups": len(data.groups),
            "reinterviews": len(data.reinterviews),
            "experiences": len(data.experiences),
            "pending": len(data.pending),
            "holidays": len(data.holidays),
            "responses": board.total_responses if board else 0,
        },
    }
