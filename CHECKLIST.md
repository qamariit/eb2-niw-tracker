# Requirements checklist

| Requirement | Implementation |
|---|---|
| Public site config editable via YAML | `data/config/site.yaml` + `SiteConfig` |
| YAML single source of truth | `data/**` loaded by `DataStore` |
| Pydantic validation | `app/models/*` |
| Duplicate detection | `DataStore._detect_duplicates` |
| Missing dates never invented | Gap/estimate services exclude null dates |
| Distinct event statuses | `ReportStatus` / experience outcomes |
| Group status Done/Waiting/No reports | `app/services/groups.py` |
| Gap calculator | `app/services/gaps.py` |
| Community gap estimate + browser-only calculator | `app/services/estimate.py` + `estimate-calculator.js` |
| Dashboard `/` | `app/routes/pages.py` + `dashboard.html` |
| Tracker `/tracker` + Chart.js | `tracker.html` + `static/js/tracker-chart.js` |
| Timeline `/timeline` | `timeline.html` + `app/services/timeline.py` |
| Experiences + detail pages | `experiences.html`, `experience_detail.html` |
| Prep center + localStorage | `prep.html` + `static/js/prep.js` |
| About + disclaimer | `about.html` |
| JSON API | `app/routes/api.py` |
| `/healthz`, sitemap, robots | `app/routes/meta.py` |
| Custom 404/500 | `app/main.py` + `templates/errors/` |
| Light/dark theme | `static/js/theme.js` + CSS tokens |
| Local static assets (no CDN runtime) | `app/static/**` |
| Security headers + CSP | `app/middleware.py` |
| Repository pattern | `app/repositories/` |
| Docker + Compose + non-root | `Dockerfile`, `docker-compose.yml` |
| CI: Ruff, Black, pytest, pip-audit | `.github/workflows/tests.yml` |
| Automated tests | `tests/` (32 passing) |
| Deployment docs | `README.md`, `deploy/nginx.conf.example` |

## Future additions

- Secure admin dashboard for submitting reports
- Email notifications for new community reports
- SQLite database integration
