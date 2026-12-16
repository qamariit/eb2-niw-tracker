# EB2 NIW Interview Tracker

Production-ready FastAPI application for tracking community-reported EB2 NIW interview and reinterview activity, with a focus on applicants interviewed at the US Embassy in Islamabad.

All dashboard figures, charts, tables, timelines, and estimates are derived from validated YAML files under `data/`. The application never invents missing dates, reports, outcomes, or statistics.

## Features

- Dashboard with group status, community gap estimate, and latest updates
- Colored responses-by-date board (`/board`) matching the community summary layout
- Searchable reinterview tracker with gap chart
- Timeline of community reports, experiences, and holidays
- Interview experience pages plus pending voice-note queue
- Preparation center with checklist (localStorage), practice questions, and tips
- Read-only JSON API, health check, sitemap, robots.txt
- Light/dark theme, responsive layout, WCAG-oriented markup
- Docker deployment with editable data volume

## Requirements

- Python 3.11+ (3.12 recommended; CI and Docker use 3.12)
- pip

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

## Tests and quality

```bash
pytest
ruff check app tests
black --check app tests
pip-audit -r requirements.txt
```

GitHub Actions runs Ruff, Black, pytest, and pip-audit on every push and pull request.

## Docker

```bash
docker compose up --build
```

The `./data` directory is mounted into the container so YAML can be edited without rebuilding the image.

## Editing community data

YAML under `data/` is the single source of truth.

| Path | Purpose |
|---|---|
| `data/config/site.yaml` | Public site settings only (no personal case dates) |
| `data/config/holidays.yaml` | Embassy holidays and estimates |
| `data/config/checklist.yaml` | Prep checklist items |
| `data/config/questions.yaml` | Practice questions and tips |
| `data/config/tips.yaml` | Preparation tips |
| `data/groups/*.yaml` | First interview groups |
| `data/reinterviews/*.yaml` | Reinterview email/schedule reports |
| `data/experiences/*.yaml` | Interview experiences |
| `data/pending/voice-notes.yaml` | Pending voice reports |

### Add a reinterview report

1. Create `data/reinterviews/0008.yaml` with a unique `id`.
2. Set `report_status` correctly:
   - `email_received_no_date` when only an email was reported
   - `reinterview_scheduled` when a reinterview date is known
3. Leave `reinterview_date` null when unknown. Those records are excluded from gap and estimate calculations.
4. Refresh the site. The data store reloads when files change.

### Edit or remove reports

- Edit the YAML fields in place.
- Delete the file to remove a report.
- Keep IDs unique. Duplicate IDs and near-duplicate content are surfaced as warnings.

### Important distinctions

Do not treat these as interchangeable:

- reinterview email received
- scheduled reinterview
- completed reinterview
- administrative processing
- conditional approval
- visa issuance

Social media post dates must never be stored as interview dates (`date_is_post_date: true`).

## Estimate logic

Implemented in `app/services/estimate.py`:

1. Collect reports with confirmed first interview and reinterview dates
2. Compute calendar-day gaps
3. Publish the observed minimum and maximum gaps with sample size
4. Optionally project a window in the browser when a visitor enters their own first interview date locally (never stored on the server)

The estimate is a provisional mathematical estimate based on limited community reports. It is not an official embassy timeline.

## Deployment

### Render

1. Create a new Web Service from this repository.
2. Runtime: Python.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app.main:app -k uvicorn.workers.UvicornWorker -b 0.0.0.0:$PORT`
5. Set env vars from `.env.example`, especially `BASE_URL`, `SECRET_KEY`, `APP_ENV=production`.
6. Attach a persistent disk at `/app/data` if you need editable YAML in production, or redeploy after data commits.

### Railway

1. Create a new project and deploy from the repo.
2. Use the Dockerfile or start command above.
3. Set `BASE_URL` to the Railway public URL.
4. Mount or sync the `data` directory if operators need to edit YAML without redeploying.

### VPS (Gunicorn + Uvicorn + Nginx)

1. Install Python 3.12, Nginx, and create a virtualenv.
2. Copy the project to `/var/www/eb2-niw-tracker`.
3. Install requirements and configure `.env` with `ENABLE_HSTS=true` behind HTTPS.
4. Run with systemd, for example:

```bash
gunicorn app.main:app -k uvicorn.workers.UvicornWorker -b 127.0.0.1:8000 --workers 3
```

5. Use `deploy/nginx.conf.example` as a starting point for TLS termination and static file caching.

## API

Read-only JSON endpoints live under `/api/` (`/api/docs` in non-production). Useful routes:

- `/api/dashboard`
- `/api/reinterviews`
- `/api/gaps`
- `/api/estimate`
- `/api/experiences`
- `/api/timeline`
- `/api/meta`

## Architecture

```text
app/
  models/          Pydantic validation
  repositories/    YAML repository + cache invalidation
  services/        gaps, groups, estimate, timeline, stats
  routes/          pages, API, meta
  templates/       Jinja2 + HTMX/Alpine hooks
  static/          locally hosted CSS/JS
data/              single source of truth
tests/             automated QA
```

Repository pattern: business logic depends on `DataStore`, so SQLite or PostgreSQL can replace YAML later without rewriting services.

## Disclaimer

This website is an independent community tracking resource. It is not affiliated with the US Embassy, USCIS, or the US Department of State. All information is based on community reported experiences and may be incomplete or inaccurate. Estimates are not official timelines or guarantees. This website does not provide legal advice.

## Possible future additions

- Secure admin dashboard for submitting reports
- Email notifications for new community reports
- SQLite database integration
