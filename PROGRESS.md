# Progress Log — Faculty Course Management Portal

Legend: ✅ done and verified · 🟡 implemented, not yet verified · ⏳ pending · ⛔ blocked (needs user action)

## Phase status

| Phase | Status | Notes |
|---|---|---|
| 1. Requirement analysis and planning | ✅ | PROJECT_PLAN.md approved (2026-12-04) |
| 2. Backend functionality | ✅ | CRUD, validation, health/uptime, activities, thread safety, timezone-aware deadlines; 55 tests pass |
| 3. Frontend functionality | ✅ | All modules, forms, filters, real health metrics; 21 browser checks pass |
| 4. Frontend–backend integration | ✅ | Through Nginx `/api/` proxy; smoke test passes |
| 5. Docker configuration | ✅ | 1 Gunicorn worker + 4 threads, image health checks, build args, `docker-compose.prod.yml` |
| 6. Automated testing | ✅ | See TESTING_REPORT.md |
| 7. Local Docker deployment and verification | ✅ | Both containers healthy at http://127.0.0.1:8081 |
| 8. Documentation | ✅ | README, DEPLOYMENT_GUIDE, TESTING_REPORT, SUBMISSION_DETAILS, PROJECT_PLAN, PROGRESS |
| 9. Timezone fix (Asia/Kolkata default) | ✅ | Backend is the single source of "today"; 9 new tests |
| 10. GitHub Actions workflow | ✅ created and linted | `.github/workflows/ci-cd.yml`: ci → publish → deploy (gated) |
| 11. GitHub push | 🟡 | Approved by the user; see the log below for the actual result |
| 12. CI run on GitHub + GHCR publishing | 🟡 | See the log below; only marked ✅ once seen on GitHub |
| 13. GHCR package visibility → public | ⛔ | Manual step for the user after the first publish (DEPLOYMENT_GUIDE §4) |
| 14. EC2 deployment approach (SSM vs SSH) | ⛔ | User decision; port 22 not opened without approval |
| 15. AWS EC2 deployment | ⛔ | Waiting for EC2 details and approval; deploy job gated by `DEPLOY_ENABLED` |

## Decisions

- 2026-12-04: Keep the existing repo `JeslinJoyDS/faculty_course_portal`; GHCR owner in lowercase (`jeslinjoyds`).
- 2026-12-04: `docker-compose.cloud.yml` replaced by `docker-compose.prod.yml` (pulls images from GHCR).
- 2026-12-04: Assignment statuses Draft / Published / Closed; "Overdue" for Published assignments past their deadline.
- 2026-12-04: Single Gunicorn worker with threads + lock for in-memory data consistency.
- 2026-12-04: Application timezone configurable via `APP_TIMEZONE`, default Asia/Kolkata.
- 2026-12-04: Image names `ghcr.io/jeslinjoyds/faculty-course-portal-frontend` / `-backend`; tags = full commit SHA + `latest`.
- 2026-12-04: Deployment principles approved: dedicated deploy key, key-only SSH, GitHub Secrets, strict host verification, no public port 5000, no PAT. **Port 22 must not be opened to the internet without explicit approval.**

## Log

- **2026-12-04: Phase 1** complete; plan approved.
- **2026-12-04: Backend:** CRUD for courses, assignments and resources; validation with per-field messages; JSON error handlers; `/api/activities`; uptime, commit and record counts in `/api/health`; stats breakdown; `RLock` around data access; fictional sample data.
- **2026-12-04: Frontend:** kept the existing design. Added the add/edit dialog, edit/delete, status/deadline/Overdue badges, resource links and filter, dashboard status and activities, and real health metrics. Removed the hardcoded status rows.
- **2026-12-04: Docker:** 1 worker + 4 threads; health checks in the Dockerfiles; `docker-compose.prod.yml`; Nginx hardening.
- **2026-12-04: Local verification, round 1:** 46 tests, 20/20 smoke, 21/21 browser, outage/recovery, data reset, credential scan: all passed.
- **2026-12-04: Timezone fix:** `APP_TIMEZONE` (default Asia/Kolkata) with fallback for unknown values; `tzdata` added to requirements; API returns `days_until_due`; `/api/stats` and `/api/health` return `today` and `timezone`; frontend uses the backend values (no browser-clock date maths); health page shows the deadline timezone.
- **2026-12-04: CI/CD prepared:** `.github/workflows/ci-cd.yml`, `scripts/deploy.sh`, smoke test `--read-only` mode, image names finalised, DEPLOYMENT_GUIDE.md written.
- **2026-12-04: Local verification, round 2:** 55/55 tests (Python 3.10 and 3.12); actionlint and shellcheck clean; CI rehearsal with the production Compose file 22/22; read-only mode 11/11; wrong-commit negative test fails correctly; backend port 5000 not published; browser test 21/21.

## Open items / next steps

1. After the first successful publish: make both GHCR packages **public** (DEPLOYMENT_GUIDE §4).
2. Decide the EC2 deployment approach (DEPLOYMENT_GUIDE §5) and provide the EC2 OS and access details.
3. Prepare EC2 (Docker, deploy user, key, security group), add the 4 secrets, set `DEPLOY_ENABLED=true` after approval.
4. First deployment, external verification, then fill in SUBMISSION_DETAILS.md.
