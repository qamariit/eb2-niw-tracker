"""Server-rendered HTML page routes."""

from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

from app.repositories.data_store import get_data_store
from app.services.estimate import calculate_community_estimate
from app.services.gaps import build_gap_records
from app.services.groups import compute_group_statuses
from app.services.stats import build_dashboard
from app.services.timeline import build_timeline
from app.templating import templates

router = APIRouter(tags=["pages"])


def _page_context(
    request: Request,
    *,
    title: str,
    description: str,
    active: str,
    **extra: object,
) -> dict:
    data = get_data_store().get_data()
    return {
        "request": request,
        "title": title,
        "description": description,
        "active_page": active,
        "canonical_path": str(request.url.path),
        "data_updated_at": data.data_updated_at,
        "load_errors": data.load_errors,
        "duplicate_warnings": data.duplicate_warnings,
        "owner": data.site,
        "site": data.site,
        **extra,
    }


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    """Overview dashboard."""
    data = get_data_store().get_data()
    stats, group_views, estimate, latest = build_dashboard(data)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        _page_context(
            request,
            title="Dashboard",
            description=(
                "Community EB2 NIW interview and reinterview tracker for "
                "US Embassy Islamabad applicants."
            ),
            active="dashboard",
            stats=stats,
            group_views=group_views,
            estimate=estimate,
            latest=latest,
        ),
    )


@router.get("/tracker", response_class=HTMLResponse)
async def tracker(
    request: Request,
    q: str = Query(default=""),
    category: str = Query(default=""),
    group: str = Query(default=""),
    sort: str = Query(default="gap"),
) -> HTMLResponse:
    """Searchable reinterview tracker."""
    data = get_data_store().get_data()
    reports = data.reinterviews
    gaps = {record.report_id: record for record in build_gap_records(reports)}

    categories = sorted({report.category for report in reports})
    groups = data.groups

    filtered = reports
    query = q.strip().lower()
    if query:
        filtered = [
            report
            for report in filtered
            if query in report.id.lower()
            or query in report.category.lower()
            or query in (report.source_notes or "").lower()
            or query in (report.notes or "").lower()
        ]
    if category:
        filtered = [report for report in filtered if report.category == category]
    if group:
        filtered = [report for report in filtered if report.group_id == group]

    def sort_key(report):
        gap = gaps.get(report.id)
        if sort == "first":
            return (report.first_interview_date, report.id)
        if sort == "reinterview":
            return (
                report.reinterview_date is None,
                report.reinterview_date or report.first_interview_date,
                report.id,
            )
        if sort == "reported":
            return (
                report.reported_date is None,
                report.reported_date or report.first_interview_date,
                report.id,
            )
        # default: gap descending with missing last
        return (
            gap is None,
            -(gap.gap_days if gap else -1),
            report.id,
        )

    filtered = sorted(filtered, key=sort_key)
    chart_records = [gaps[r.id] for r in filtered if r.id in gaps]

    return templates.TemplateResponse(
        request,
        "tracker.html",
        _page_context(
            request,
            title="Reinterview Tracker",
            description="Searchable community reinterview reports and observed gap days.",
            active="tracker",
            reports=filtered,
            gaps=gaps,
            categories=categories,
            groups=groups,
            chart_records=chart_records,
            filters={"q": q, "category": category, "group": group, "sort": sort},
        ),
    )


@router.get("/timeline", response_class=HTMLResponse)
async def timeline(
    request: Request,
    holidays: str = Query(default="1"),
) -> HTMLResponse:
    """Vertical immigration and community timeline."""
    data = get_data_store().get_data()
    include_holidays = holidays != "0"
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
        include_holidays=include_holidays,
    )
    return templates.TemplateResponse(
        request,
        "timeline.html",
        _page_context(
            request,
            title="Timeline",
            description="Community reports, interview experiences, and holidays.",
            active="timeline",
            events=events,
            estimate=estimate,
            include_holidays=include_holidays,
        ),
    )


@router.get("/experiences", response_class=HTMLResponse)
async def experiences(
    request: Request,
    q: str = Query(default=""),
    outcome: str = Query(default=""),
    location: str = Query(default=""),
) -> HTMLResponse:
    """Interview experience cards and common questions summary."""
    data = get_data_store().get_data()
    items = data.experiences
    outcomes = sorted({item.outcome_label for item in items})
    locations = sorted({(item.location or "Not specified") for item in items})

    query = q.strip().lower()
    if query:
        items = [
            item
            for item in items
            if query in item.public_name.lower()
            or query in (item.notes or "").lower()
            or query in item.outcome_label.lower()
            or any(query in question.lower() for question in item.questions)
        ]
    if outcome:
        items = [item for item in items if item.outcome_label == outcome]
    if location:
        items = [item for item in items if (item.location or "Not specified") == location]

    question_counts: dict[str, int] = {}
    for item in data.experiences:
        for question in item.questions:
            key = question.strip()
            if key:
                question_counts[key] = question_counts.get(key, 0) + 1
    common_questions = sorted(question_counts.items(), key=lambda pair: (-pair[1], pair[0]))

    return templates.TemplateResponse(
        request,
        "experiences.html",
        _page_context(
            request,
            title="Interview Experiences",
            description="Community-reported interview experiences and common questions.",
            active="experiences",
            experiences=items,
            pending=data.pending,
            common_questions=common_questions,
            outcomes=outcomes,
            locations=locations,
            filters={"q": q, "outcome": outcome, "location": location},
        ),
    )


@router.get("/experiences/{slug}", response_class=HTMLResponse)
async def experience_detail(request: Request, slug: str) -> HTMLResponse:
    """Individual experience page."""
    store = get_data_store()
    experience = store.get_experience_by_slug(slug)
    if experience is None:
        return templates.TemplateResponse(
            request,
            "errors/404.html",
            _page_context(
                request,
                title="Not Found",
                description="Experience not found.",
                active="",
            ),
            status_code=404,
        )
    return templates.TemplateResponse(
        request,
        "experience_detail.html",
        _page_context(
            request,
            title=experience.public_name,
            description=f"Interview experience for {experience.public_name}.",
            active="experiences",
            experience=experience,
        ),
    )


@router.get("/prep", response_class=HTMLResponse)
async def prep(request: Request) -> HTMLResponse:
    """Interactive preparation center."""
    data = get_data_store().get_data()
    return templates.TemplateResponse(
        request,
        "prep.html",
        _page_context(
            request,
            title="Preparation Center",
            description="Document checklist, practice questions, and interview tips.",
            active="prep",
            checklist=data.checklist,
            questions=data.questions,
            tips=data.tips,
        ),
    )


@router.get("/board", response_class=HTMLResponse)
async def responses_board(request: Request) -> HTMLResponse:
    """Colored community responses-by-date board."""
    data = get_data_store().get_data()
    board = data.responses_board
    chart_labels = []
    chart_values = []
    if board is not None:
        chart_labels = [month.label for month in board.months]
        chart_values = [month.count for month in board.months]
    return templates.TemplateResponse(
        request,
        "board.html",
        _page_context(
            request,
            title="Responses by Date",
            description="Colored community response-form board by interview date and location.",
            active="board",
            board=board,
            chart_labels=chart_labels,
            chart_values=chart_values,
        ),
    )


@router.get("/about", response_class=HTMLResponse)
async def about(request: Request) -> HTMLResponse:
    """About, methodology, privacy, and disclaimer."""
    data = get_data_store().get_data()
    group_views = compute_group_statuses(data.groups, data.reinterviews)
    return templates.TemplateResponse(
        request,
        "about.html",
        _page_context(
            request,
            title="About",
            description="Purpose, methodology, limitations, privacy, and disclaimer.",
            active="about",
            group_count=len(group_views),
            report_count=len(data.reinterviews),
        ),
    )
