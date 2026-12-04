# Testing Report — Faculty Course Management Portal

This report records **only tests that were actually executed**, with their real results. Anything not yet tested is listed under "Pending" at the end.

- **Test date:** 2026-12-04
- **Environment:** Windows 11, Docker Engine 29.9.2, Docker Compose v5.6.1, Python 3.10.0 (local venv), Python 3.12.16 (in the `python:3.12-slim` container), Google Chrome (headless)
- **Application version:** 1.1.0, commit `local` (local build, not yet committed)

> **Latest results (round 2, after the timezone change and CI preparation) are in [section 10](#10-round-2--timezone-change-ci-rehearsal-and-workflow-checks).** Sections 1–8 are the first round (before the timezone change) and are kept as a record.

## Summary

| # | Test type | Tool | Result |
|---|---|---|---|
| 1 | Backend API, CRUD, validation, error codes, concurrency | pytest (`backend/tests/test_app.py`) | ✅ Round 1: 46 / 46 · **Round 2: 55 / 55 passed** on Python 3.10 and 3.12 |
| 2 | Docker image build (frontend + backend) | `docker compose up -d --build` | ✅ Both images built |
| 3 | Docker containers + health checks | `docker compose ps` | ✅ Both containers `healthy` |
| 4 | Frontend ↔ backend integration through Nginx | `scripts/smoke_test.py http://127.0.0.1:8081` | ✅ **20 / 20 checks passed** |
| 5 | Frontend functionality in a real browser | Headless Chrome via DevTools protocol (script kept outside the repo) | ✅ **21 / 21 checks passed** |
| 6 | Backend outage and recovery | `docker stop` / `docker start` + browser | ✅ UI reports the outage truthfully; recovers after restart |
| 7 | In-memory data reset on restart | API + container restart | ✅ Confirmed (5 courses → 4 after restart) |
| 8 | Credential exposure check | `grep` over all files to be committed | ✅ No secrets, keys or `.env` files found |
| 9 | Compose file syntax | `docker compose config --quiet` | ✅ `docker-compose.yml` and `docker-compose.prod.yml` valid |

---

## 1. Automated backend tests (pytest)

Command (VS Code terminal, inside `backend/` with the virtual environment):

```
python -m pytest -v
```

Actual output summary:

```
46 passed in 1.52s      (Python 3.10.0, local venv)
46 passed in 1.54s      (Python 3.12.16, python:3.12-slim container)
```

What the 46 tests cover:

| Area | Tests |
|---|---|
| General | Home endpoint; `/api/health` fields (status, version, commit, environment, started_at, uptime_seconds, records); JSON 404 for unknown routes; JSON 405 for wrong methods; `/api/stats` counts, status breakdown and overdue count; `/api/activities` records changes and returns at most 10 |
| Courses | List; get one; get missing → 404; create (code stored uppercase) → 201; missing fields → 400 with per-field details; invalid code / short name → 400; duplicate code → 409; non-JSON body → 415; JSON array body → 400; non-text values → 400; update → 200; code rename updates linked assignments and resources; rename to an existing code → 409; update missing → 404; delete in use → 409 with counts; delete unused → 200, then 404 |
| Assignments | Status, deadline and `is_overdue` present on every item; create → 201; Overdue only for **Published** + past deadline (not Draft, not Closed); 8 validation cases (unknown course, empty title, short title, wrong date format, impossible date 2026-02-30, empty date, invalid status, description too long) → 400; update → 200; invalid update → 400; update missing → 404; delete → 200, then 404 |
| Resources | Create → 201; filter `?course=py` (case-insensitive); 5 rejected URLs (`javascript:`, `ftp://`, no scheme, `http://` only, empty) → 400; unknown course → 400; update → 200 and missing → 404; delete → 200 and stats updated |
| Concurrency | 40 threads create resources at the same time → no errors, 44 items, all IDs unique |

## 2–3. Docker build and container health

Command (VS Code terminal, project root):

```
docker compose up -d --build
docker compose ps
```

Actual result:

```
Image faculty-portal-backend:local Built
Image faculty-portal-frontend:local Built
Container faculty-backend  Healthy
faculty-backend   faculty-portal-backend:local   Up (healthy)   127.0.0.1:5000->5000/tcp
faculty-frontend  faculty-portal-frontend:local  Up (healthy)   127.0.0.1:8081->80/tcp
```

Notes:
- The backend health check calls `/api/health`. The frontend health check calls Nginx `/nginx-health`. Both are defined in the Dockerfiles.
- The frontend starts only after the backend is healthy (`depends_on: condition: service_healthy`).
- Response headers from Nginx: `Server: nginx` (version hidden) and `Cache-Control: no-cache`.

## 4. Integration smoke test through Nginx

Command (VS Code terminal, project root):

```
python scripts/smoke_test.py http://127.0.0.1:8081
```

Actual output:

```
[PASS] Frontend page loads (GET /)  (HTTP 200, 11 ms)
[PASS] Static file /style.css  (HTTP 200)
[PASS] Static file /script.js  (HTTP 200)
[PASS] Backend health via Nginx proxy  (HTTP 200, 14 ms, version 1.1.0, commit local, uptime 100 s)
[PASS] Dashboard statistics
[PASS] GET /api/courses  (HTTP 200, 4 item(s))
[PASS] GET /api/assignments  (HTTP 200, 4 item(s))
[PASS] GET /api/resources  (HTTP 200, 4 item(s))
[PASS] GET /api/activities
[PASS] Create course  (HTTP 201)
[PASS] Edit course  (HTTP 200)
[PASS] Create assignment  (HTTP 201)
[PASS] Overdue flag computed
[PASS] Create resource  (HTTP 201)
[PASS] Filter resources by course  (1 item(s))
[PASS] Delete of course in use is refused (409)  (HTTP 409)
[PASS] Invalid input rejected (400)  (HTTP 400)
[PASS] Unknown API route returns 404  (HTTP 404)
[PASS] Delete assignment, resource and course
[PASS] Statistics back to original counts
20/20 checks passed
```

Observation: with `http://localhost:8081`, the first requests took about 2 s on this Windows PC because Windows tries IPv6 (`::1`) before IPv4. With `http://127.0.0.1:8081`, the same requests took 11–14 ms. This only affects the local PC, not the application.

## 5. Browser (frontend) functional test

The page was driven in headless Google Chrome: each step clicks real buttons and fills real form fields, and the backend handles every request. Actual results:

```
[PASS] Dashboard loads data from backend  (4 course cards, count 4, backend "Healthy")
[PASS] All 5 navigation buttons switch pages
[PASS] Add Course opens form; empty submit shows backend validation errors
       (Course code is required. | Course name is required.)
[PASS] Duplicate course code rejected (409 message shown)  (Course code 'MSE' already exists.)
[PASS] Create course via form  (notice "Course added successfully.", count 5)
[PASS] Course search filters cards  (1 of 5)
[PASS] Edit course (form pre-filled, change saved)
[PASS] Create assignment; past deadline + Published shows Overdue
[PASS] Assignment validation (missing deadline) + Cancel closes form  (Due date is required.)
[PASS] Edit assignment to Closed removes Overdue label
[PASS] Draft assignment with future deadline (default status Draft, no Overdue)
[PASS] Resource with unsafe URL rejected  (Link must be a valid URL starting with http:// or https://.)
[PASS] Create resource with clickable link (new tab, noopener)
[PASS] Filter resources by course (backend ?course=) + form preselects course
[PASS] Edit resource
[PASS] Deleting a course in use is refused with clear message
       (Could not delete: Course DEV101 still has 2 assignment(s) and 1 resource(s). Delete or move them first.)
[PASS] Delete resource, assignments and course; counts return to 4/4/4
[PASS] Recent activities list shows latest actions
[PASS] System Health shows real measured values; button re-checks
       (Available, healthy, 34 ms, uptime 3m 41s, version 1.1.0, env local-docker)
[PASS] Mobile width (390px): no horizontal scrolling
[PASS] No JavaScript errors in console
21/21 UI checks passed
```

Screenshots of the dashboard, the validation dialog, the assignments page, the health page and the mobile view were reviewed. The original design (sidebar, colours, cards, banner) is preserved.

## 6–7. Backend outage, recovery and data reset

Steps and actual results:

| Step | Result |
|---|---|
| Create course `TMP1` via `/api/courses` | HTTP 201; stats show 5 courses |
| `docker stop faculty-backend` | — |
| `GET /api/health` via Nginx | **HTTP 504** (backend unreachable) |
| `GET /` (frontend) | HTTP 200 (frontend still served) |
| Page in browser | Counts show `--`; Backend API **Unavailable**; message "Backend API is unavailable: Request failed with HTTP status 504. Please check the backend server."; 5 sections show error messages instead of data |
| `docker start faculty-backend` | Container `healthy` again |
| `GET /api/health` via Nginx | HTTP 200, uptime 6 s (fresh process) |
| `GET /api/stats` | **4 courses**: `TMP1` is gone, confirming in-memory data resets on restart |

This confirms that the health display is **measured, not simulated**: it changes when the backend actually fails.

## 8. Credential exposure check

Command: grep over all 20 files that Git would commit (tracked + new, honouring `.gitignore`) for private-key headers, AWS access keys, GitHub tokens, and `password=`, `secret=`, `api_key=`, `token=` assignments; plus a search for `.pem`, `.key`, `.env`, `id_rsa` and credentials files.

Result: **no matches**. `git check-ignore` confirmed that `backend/.venv`, `.env` and `*.pem` are ignored.

---

## 10. Round 2 — timezone change, CI rehearsal and workflow checks

Date: 2026-12-04. Changes tested: configurable `APP_TIMEZONE` (default Asia/Kolkata), backend-computed `days_until_due`, new image names, `scripts/deploy.sh`, `.github/workflows/ci-cd.yml`.

| Test | Command / tool | Actual result |
|---|---|---|
| Backend tests, Python 3.10 | `python -m pytest` (venv) | ✅ **55 passed** |
| Backend tests, Python 3.12 | same, in `python:3.12-slim` | ✅ **55 passed** |
| New timezone tests (9 of the 55) | frozen clock at 2026-12-04 20:00 UTC (= 01:30 IST on 5 Dec) | ✅ Default is Asia/Kolkata; configured zone used; unknown zone falls back; `today` is 5 Dec in IST and 4 Dec in UTC; a Published assignment due 4 Dec **is overdue in IST** (`days_until_due` −1) but **not in UTC** (0); due today is not overdue; future deadline gives +10 days; `/api/stats` and `/api/health` report the same `today`/`timezone`; stats overdue count equals the number of flagged assignments |
| Workflow lint | `actionlint` (Docker image `rhysd/actionlint`) | ✅ No issues (one intentional client-side expansion marked with `shellcheck disable=SC2029`) |
| Deploy script lint | `shellcheck scripts/deploy.sh` | ✅ No issues |
| CI rehearsal on this PC | Same commands as the `ci` job: `docker build` with GHCR names and a test SHA, `docker-compose.prod.yml up -d --wait --pull never`, smoke test on port 80 with `--expect-commit` | ✅ Both containers healthy; **22/22** checks passed; commit reported by `/api/health` matched |
| Read-only smoke mode (used for production verification) | `smoke_test.py … --read-only` | ✅ 11/11 checks passed; no data created |
| Negative test: wrong commit | `--expect-commit wrongsha` | ✅ Correctly **failed** ("Deployed commit matches" FAIL) |
| Production port exposure | `docker inspect` | ✅ Frontend `0.0.0.0:80`; backend `5000/tcp` **not published** |
| Local stack after rebuild | `docker compose up -d --build --wait` + `smoke_test.py http://127.0.0.1:8081` | ✅ Both healthy; 21/21 checks passed |
| Browser test after change | headless Chrome script | ✅ **21/21 passed**; System Health shows "Asia/Kolkata (today: Dec 4, 2026)"; Overdue/Closed/Draft behaviour unchanged |

Not run locally: `scripts/deploy.sh` against a real server (it pulls from GHCR; this is tested in the EC2 phase).

---

## 11. GitHub Actions and GHCR verification

| Test | How | Actual result |
|---|---|---|
| Pipeline run for commit `5d27a7c` | Public workflow status badge, checked every 30 s | ✅ "no status" → **"passing"** at 15:30:46 (2026-12-04) |
| Deploy job | Gated by `DEPLOY_ENABLED` (not set) | ⏳ **Not executed**: by design, pending EC2 setup and approval |
| Backend image in GHCR | `docker pull ghcr.io/jeslinjoyds/faculty-course-portal-backend:5d27a7cf…` **without login** | ✅ Pulled; revision label `5d27a7cf…`; digest `sha256:3af1c173…` |
| Frontend image in GHCR | same for `…-frontend` | ✅ Pulled; revision label `5d27a7cf…`; digest `sha256:ca109e69…` |
| `latest` tag | `docker buildx imagetools inspect …:latest` | ✅ Same digest as the SHA tag for both images |
| Package visibility | Anonymous pull | ✅ Public |
| Published images run correctly | `scripts/deploy.sh 5d27a7cf…` on this PC (production Compose) | ✅ Both containers healthy; deploy script exit 0; smoke test **22/22**; read-only **11/11** with `--expect-commit` |

Limitation of this check: the GitHub REST API was rate-limited for this network's public IP, so per-job logs were not read from here. They can be viewed on the Actions page.

## 12. AWS EC2 deployment verification

| Test | How | Actual result |
|---|---|---|
| Deploy job, first attempt | GitHub Actions (commit `a140872`) | ❌ Failed at "Copy … to EC2". Cause: security group allowed SSH only from the developer's IP. The SSH server log showed no connection from GitHub runners. |
| Fix and re-run | Port 22 rule changed to 0.0.0.0/0 (key-only SSH); failed job re-run | ✅ Deploy succeeded; workflow badge **passing** |
| SSH as `deploy` user | Local `ssh` with dedicated key, `StrictHostKeyChecking yes` | ✅ Login works; key-only |
| Live health | `curl http://3.27.254.148/api/health` | ✅ `healthy`, version 1.1.0, env `production`, commit `a140872e60af…`, timezone Asia/Kolkata |
| External smoke test | `smoke_test.py http://3.27.254.148 --expect-commit a140872… --read-only` | ✅ **11/11 passed** |
| Frontend | `GET http://3.27.254.148/` | ✅ HTTP 200 |
| Backend port not exposed | `curl http://3.27.254.148:5000/api/health` | ✅ Connection fails (port 5000 not public) |
| GHCR images for the deployed commit | `docker buildx imagetools inspect` (SHA tag vs `latest`) | ✅ Same digest: backend `sha256:eb76b229…`, frontend `sha256:512e12c7…` |

Note: on 2026-12-04 the commit messages were edited, which changed the commit IDs (the code is identical). Section 11 refers to the old ID `5d27a7c`, which is now `0757ca0`.

## Pending / recommended manual checks

| Test | Status |
|---|---|
| Optional two-server local dev mode (`python app.py` + `python -m http.server 8080`) | ⚠️ Not re-tested (Docker mode is the supported way) |
| Manual test in browsers other than Chrome (Edge, Firefox) | ⏳ Recommended manual check |
| Manual walk-through of the live site in a browser (add/edit/delete) | ⏳ Recommended before submission (the automated test against EC2 was read-only on purpose) |
