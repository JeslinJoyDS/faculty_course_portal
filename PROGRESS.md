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
| 11. GitHub push | ✅ | Commits pushed to `main` (commit IDs changed on 2026-12-04, see the log) |
| 12. CI run on GitHub + GHCR publishing | ✅ | Workflow "passing"; both images in GHCR with SHA + latest tags |
| 13. GHCR package visibility → public | ✅ | Both images pull anonymously; please also confirm in the package settings (DEPLOYMENT_GUIDE §4) |
| 14. EC2 deployment approach (SSM vs SSH) | ✅ | Approach E approved: key-only SSH, dedicated `deploy` user and key, port 22 open to 0.0.0.0/0 |
| 15. AWS EC2 deployment | ✅ | Automated deploy of `a140872` succeeded; live at http://3.27.254.148/; external smoke test 11/11 |

## Decisions

- 2026-12-04: Keep the existing repo `JeslinJoyDS/faculty_course_portal`; GHCR owner in lowercase (`jeslinjoyds`).
- 2026-12-04: `docker-compose.cloud.yml` replaced by `docker-compose.prod.yml` (pulls images from GHCR).
- 2026-12-04: Assignment statuses Draft / Published / Closed; "Overdue" for Published assignments past their deadline.
- 2026-12-04: Single Gunicorn worker with threads + lock for in-memory data consistency.
- 2026-12-04: Application timezone configurable via `APP_TIMEZONE`, default Asia/Kolkata.
- 2026-12-04: Image names `ghcr.io/jeslinjoyds/faculty-course-portal-frontend` / `-backend`; tags = full commit SHA + `latest`.
- 2026-12-04: SSH approach E approved: port 22 open to 0.0.0.0/0, key-only, dedicated `deploy` user (docker group, no sudo, no password).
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

- **2026-12-04: GitHub:** repository confirmed public. Five commits pushed: `9f565f7` backend, `72b702f` frontend, `c0f515f` Docker, `9a25a02` CI/CD, `5d27a7c` docs. (A first local attempt mixed files between commits; it was undone with `git reset --mixed origin/main` before anything was pushed, then recommitted with verified file lists.)
- **2026-12-04: CI/CD run for 5d27a7c:** workflow badge changed from "no status" to **passing** at 15:30. Job-level details couldn't be read from the API (anonymous rate limit on this network); the deploy job is gated and was not executed.
- **2026-12-04: GHCR verified independently:** `docker pull` (not logged in) of both `…:5d27a7cf…` images worked; the `org.opencontainers.image.revision` label equals the commit; the `latest` digest equals the SHA-tag digest; backend `sha256:3af1c173…`, frontend `sha256:ca109e69…`.
- **2026-12-04: deploy.sh rehearsal on this PC with the published images:** pulled, started, both containers healthy, tag recorded; smoke test 22/22 and read-only 11/11 with `--expect-commit 5d27a7c…`.

## Open items / next steps

1. Confirm in GitHub that both packages show **Public** (they already pull without login).
2. Decide the EC2 deployment approach (DEPLOYMENT_GUIDE §5) and provide the EC2 OS and access details.
3. Prepare EC2 (Docker, deploy user, key, security group), add the 4 secrets, set `DEPLOY_ENABLED=true` after approval.
4. First deployment, external verification, then fill in SUBMISSION_DETAILS.md.
- **2026-12-04: EC2 preparation:** Ubuntu instance with Docker and Compose already installed; the old manual stack was stopped; `deploy` user created with the dedicated deploy key; host key pinned in the `EC2_KNOWN_HOSTS` secret; secrets and the `DEPLOY_ENABLED=true` variable set in GitHub.
- **2026-12-04: Fixed Compose project name** (`-p faculty-portal`) in `deploy.sh` and the workflow, so every deployment updates the same containers.
- **2026-12-04: Commit history edited:** only the commit messages of seven commits were changed. The file contents are identical (same Git tree), but those commits have new IDs: `9f565f7→264cce4`, `72b702f→38753c2`, `c0f515f→e10ed5f`, `9a25a02→3de48b8`, `5d27a7c→0757ca0`, `3979de8→0a85cfa`, `40cd20f→a140872`. Images published under the old IDs remain in GHCR but are no longer used.
- **2026-12-04: First automated deploy failed** at the SSH copy step: the security group allowed port 22 only from the developer's IP, so GitHub runners could not connect. The rule was changed to 0.0.0.0/0 (approach E), the failed job was re-run and the deploy succeeded.
- **2026-12-04: EC2 verified from outside:** `/api/health` healthy with commit `a140872`; smoke test (read-only) 11/11; frontend HTTP 200; port 5000 not reachable. Values recorded in SUBMISSION_DETAILS.md.
