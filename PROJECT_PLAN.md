# Faculty Course Management Portal — Project Plan

Official requirements: [PROJECT_REQUIREMENTS.md](PROJECT_REQUIREMENTS.md) (NeST Faculty Internship DevOps Project Submission Guidelines).

## Status update (2026-12-04)

The plan below was approved on 2026-12-04. Sections 2 and 10 describe the state **at the start** of the project and are kept for traceability. Current progress is tracked in [PROGRESS.md](PROGRESS.md).

Decisions and changes made since approval:

| Topic | Decision |
|---|---|
| Compose | `docker-compose.cloud.yml` replaced by `docker-compose.prod.yml` (pulls from GHCR) |
| Image names | `ghcr.io/jeslinjoyds/faculty-course-portal-frontend` and `…-backend`; tag = full commit SHA, plus `latest` |
| Assignment statuses | Draft / Published / Closed; Overdue = Published and deadline passed |
| Timezone | Deadlines use `APP_TIMEZONE` (default **Asia/Kolkata**); the backend computes `is_overdue` and `days_until_due` |
| Resources | Edit was added (the plan originally listed add/remove only) |
| CI/CD | The `ci` job tests and smoke-tests the images; `publish` pushes **the exact tested images** (saved as an artifact, not rebuilt) |
| Deployment | The `deploy` job is implemented for SSH with a dedicated key and strict host-key checking, but **gated** by the repository variable `DEPLOY_ENABLED`. The SSH-vs-SSM decision is pending; see DEPLOYMENT_GUIDE.md section 5. Port 22 will **not** be opened to the internet without approval. |
| Smoke test | `scripts/smoke_test.py` is used locally, in CI and (read-only) for production verification |

---

## 1. Requirement analysis

The official guidelines ask for five things, and everything else in this plan serves them:

1. A **frontend** and a **backend**, in **separate folders**, each with its **own Dockerfile**. Sample or in-memory data; no database.
2. The full source in a **public GitHub repository**.
3. A GitHub Actions workflow at **`.github/workflows/ci-cd.yml`** that **builds both images and pushes them to GHCR**.
4. The same pipeline **deploys to AWS EC2**.
5. A **verified, working deployment**: frontend loads, backend responds, frontend talks to backend, both images in GHCR, pipeline green, reachable on the EC2 public IP, no secrets committed.

The extra modules (Dashboard, Courses, Assignments, Resources, System Health) and the stack (HTML/CSS/JS, Flask, Gunicorn, Nginx, Docker Compose) are the participant's own choices. They are in scope because you asked for them, but the official checks above come first.

**PDF cross-check:** no PDF is present in the workspace. `PROJECT_REQUIREMENTS.md` looks like text pulled from that PDF. It matches the "Official Project Question" in your prompt with no differences in substance. The only problem is that the table in section 4 came out jumbled in the extracted text.

---

## 2. Existing implementation — what is already there

| Area | File(s) | State |
|---|---|---|
| Frontend UI | `frontend/index.html`, `style.css`, `script.js` | Sidebar navigation with 5 pages, responsive CSS (breakpoints at 900px and 650px), course search, loading and error text. Data is fetched from the API. Output uses `textContent`, so it is safe from XSS. |
| Backend API | `backend/app.py` | Flask with 4 sample courses, assignments and resources. **GET-only** endpoints: `/`, `/api/courses`, `/api/assignments`, `/api/resources`, `/api/stats`, `/api/health`. |
| Backend deps | `backend/requirements.txt` | Flask 3.1.2, flask-cors 6.0.1, gunicorn 23.0.0 (pinned). |
| Backend image | `backend/Dockerfile`, `.dockerignore` | python:3.12-slim, non-root user, Gunicorn on port 5000 with **2 workers**. |
| Frontend image | `frontend/Dockerfile`, `nginx.conf`, `.dockerignore` | nginx:alpine serves the static files and proxies `/api/` to `backend:5000`. |
| Local Compose | `docker-compose.yml` | Builds both images, health checks, bridge network, binds to localhost only (8081 and 5000). |
| Cloud Compose | `docker-compose.cloud.yml` | Same, but frontend on port 80 and backend not published. It **builds on the server** instead of pulling from GHCR. |
| Git | `.gitignore`, remote `origin` → `github.com/JeslinJoyDS/faculty_course_portal` | Ignores venv, `.env`, `*.pem`, `*.key`, AWS folders. `backend/.venv` exists locally but is correctly ignored. |
| CI/CD | — | **Missing.** There is no `.github/` folder. |
| Tests | — | **Missing.** There are no automated tests. |
| Docs | `README.md` | Partly out of date. It says "tested" with no recorded results, and calls GitHub Actions "planned". |

### Completed vs missing (against your proposed modules)

| Module / feature | Completed | Missing |
|---|---|---|
| Dashboard | Course, assignment and resource counts from `/api/stats`; course cards | System status card, recent academic activities |
| Courses | List, client-side search | Add, edit, delete (UI + API), validation |
| Assignments | List | Create, edit, delete, **status**, **deadline** fields |
| Resources | List | Add with **link URL**, filter by course, remove |
| System Health | Backend reachability + version + environment from `/api/health` | **Uptime**, **API response time**. Two rows are **hardcoded** ("Frontend Status: Running", "Cloud Deployment: Pending verification"), which your rules forbid. |
| Backend | GET endpoints, health endpoint, Gunicorn | POST/PUT/DELETE, input validation, JSON error handlers (404/405/400), activity log, uptime |
| Docker | Both Dockerfiles, Compose, health checks, `.dockerignore` | Images named for GHCR, production Compose that **pulls** images by commit-SHA tag |
| CI/CD | — | Entire `ci-cd.yml` (test → build → push → deploy → verify) |
| EC2 | Port design in `docker-compose.cloud.yml` | Instance preparation, secrets, real deployment, verification |
| Docs | README (partial) | PROGRESS, DEPLOYMENT_GUIDE, TESTING_REPORT, SUBMISSION_DETAILS; updated README |

---

## 3. System architecture

```
                        Internet (evaluator's browser)
                                   │  HTTP :80
                                   ▼
┌───────────────────────────── AWS EC2 instance ─────────────────────────────┐
│  Security group: 80 open (web), 22 open (SSH, key-only); 5000 NOT opened  │
│                                                                            │
│   ┌──────────── Docker network: faculty-network ─────────────┐            │
│   │                                                           │            │
│   │  frontend container (Nginx)        backend container      │            │
│   │  ghcr.io/<owner>/faculty-portal-   (Gunicorn + Flask)     │            │
│   │  frontend:<sha>                    ghcr.io/<owner>/       │            │
│   │   • serves index.html/css/js        faculty-portal-       │            │
│   │   • /api/*  ── proxy ────────────▶  backend:<sha>         │            │
│   │  published 80:80                    port 5000 internal    │            │
│   │                                     only; in-memory data  │            │
│   └───────────────────────────────────────────────────────────┘            │
└────────────────────────────────────────────────────────────────────────────┘
                                   ▲
                                   │ SSH (key from GitHub Secret) + docker pull
┌────────────── GitHub ──────────────┐        ┌──────── GHCR ────────┐
│ push to main → GitHub Actions:     │ push → │ frontend:<sha>,latest│
│ test → build → push → deploy →     │        │ backend:<sha>,latest │
│ verify (curl /api/health)          │        └──────────────────────┘
└────────────────────────────────────┘
```

Key design points:

- **One public entry point.** The browser only ever talks to Nginx on port 80. The JavaScript calls relative paths such as `/api/courses`, and Nginx forwards them to the backend container. No EC2 IP is hardcoded and CORS isn't needed in production.
- **Backend is private.** Port 5000 is reachable only inside the Docker network.
- **Backend API URL for submission:** `http://<EC2-public-IP>/api/health` (and `/api/courses` etc.), served through Nginx.
- **Immutable images.** Every push builds images tagged with the commit SHA, plus `latest` for convenience. EC2 runs the exact SHA that was tested.
- **Data is in memory.** Changes are lost whenever the backend container restarts or is redeployed. This is acceptable under the guidelines and will be documented.

---

## 4. Target folder structure

```
faculty_course_portal/
├── .github/
│   └── workflows/
│       └── ci-cd.yml                 NEW   CI/CD pipeline
├── backend/
│   ├── app.py                        EDIT  CRUD, validation, uptime, activity log
│   ├── requirements.txt              keep  (Flask, flask-cors, gunicorn)
│   ├── requirements-dev.txt          NEW   pytest (tests only, not in the image)
│   ├── tests/
│   │   └── test_app.py               NEW   API + validation tests
│   ├── Dockerfile                    EDIT  1 worker + threads, version/commit build args
│   └── .dockerignore                 EDIT  also exclude tests/
├── frontend/
│   ├── index.html                    EDIT  forms, new dashboard + health widgets
│   ├── style.css                     EDIT  extend existing styles (forms, badges, modal)
│   ├── script.js                     EDIT  CRUD calls, loading/error handling, health metrics
│   ├── nginx.conf                    keep  (minor: small health location, no-cache for HTML)
│   ├── Dockerfile                    keep  (minor tidy-up)
│   └── .dockerignore                 keep
├── docker-compose.yml                EDIT  local build + run (unchanged ports)
├── docker-compose.prod.yml           NEW   EC2: pulls GHCR images by tag (replaces docker-compose.cloud.yml)
├── .gitignore                        keep  (already covers secrets)
├── README.md                         EDIT
├── PROJECT_REQUIREMENTS.md           keep  official text, unmodified
├── PROJECT_PLAN.md                   this file
├── PROGRESS.md                       NEW
├── DEPLOYMENT_GUIDE.md               NEW
├── TESTING_REPORT.md                 NEW
└── SUBMISSION_DETAILS.md             NEW
```

---

## 5. Backend API design

All responses are JSON. Errors look like `{"error": "message", "details": {...}}`.

| Method | Endpoint | Purpose | Success | Errors |
|---|---|---|---|---|
| GET | `/api/health` | status, service, version, commit, environment, `uptime_seconds`, `started_at`, timestamp | 200 | — |
| GET | `/api/stats` | counts of courses, assignments, resources; assignments by status | 200 | — |
| GET | `/api/activities` | recent activities (last 10 create/update/delete events) | 200 | — |
| GET | `/api/courses` | list courses | 200 | — |
| POST | `/api/courses` | add course | 201 | 400 invalid, 409 duplicate code, 415 not JSON |
| PUT | `/api/courses/<id>` | edit course (a code change also updates linked items) | 200 | 400, 404, 409 |
| DELETE | `/api/courses/<id>` | delete course | 200 | 404, **409 if assignments or resources still use it** |
| GET / POST | `/api/assignments` | list / create | 200 / 201 | 400, 415 |
| PUT / DELETE | `/api/assignments/<id>` | edit / delete | 200 | 400, 404 |
| GET / POST | `/api/resources` (`?course=PY` filter) | list / add | 200 / 201 | 400, 415 |
| DELETE | `/api/resources/<id>` | remove | 200 | 404 |
| any | unknown route / wrong method | — | — | JSON 404 / 405 |

**Validation rules (proposed):**
- Course: `code` 2–10 letters/digits, unique, stored uppercase; `name` 3–100 chars; `description` up to 300 chars.
- Assignment: `course` must be an existing course code; `title` 3–100 chars; `description` up to 500 chars; `due_date` in `YYYY-MM-DD` format and a real date; `status` one of `Draft`, `Published`, `Closed`. The UI also shows an **Overdue** badge when the deadline has passed and the status isn't `Closed`.
- Resource: `course` must exist; `title` 3–100 chars; `url` must start with `http://` or `https://`; `description` optional, up to 300 chars.
- Unknown fields are ignored. Whitespace is trimmed. Request bodies must be JSON.

**Concurrency fix:** run Gunicorn with **1 worker and 4 threads** (`--workers 1 --threads 4`), and guard writes with a `threading.Lock`. See issue #1 in section 9.

---

## 6. Frontend plan (keep the current design)

The sidebar, colour scheme, cards, layout and responsive breakpoints all stay. Changes are additions:

- **Dashboard:** keep the three stat cards. Add a **System status** card showing live health from `/api/health` and a **Recent activities** list from `/api/activities`.
- **Courses:** keep the search box and cards. Add an **Add course** button, plus **Edit** and **Delete** on each card. Delete asks for confirmation.
- **Assignments:** add create/edit/delete, a status badge, the due date and an Overdue badge.
- **Resources:** add a form with title, course, link and description; a **filter-by-course** dropdown; a clickable link on each card (opens in a new tab with `rel="noopener"`); and **Remove**.
- **System Health:** remove the two hardcoded rows. Show real values: API availability (reachable or not), health status, uptime (formatted), **response time measured in the browser** with `performance.now()`, version and commit, environment, and time of last check. Add a **Refresh** button.
- **Feedback:** one reusable form panel (modal) for add/edit, a loading indicator on each list, disabled buttons while saving, and a message area that shows backend validation errors in plain language.
- **API URL logic:** keep the existing rule. It uses `/api` everywhere except the old local-dev mode (`127.0.0.1:8080`), which talks to Flask on `127.0.0.1:5000`. No EC2 IP appears anywhere in the code.

---

## 7. Tools and dependencies

| Tool | Where | Status on this PC |
|---|---|---|
| Git 2.56 | VS Code terminal | Installed |
| Docker Engine 29.9 + Compose v5.6 | VS Code terminal | Installed, daemon running |
| Python 3.10 (local tests) | VS Code terminal | Installed. The container uses 3.12, which is fine. |
| pytest | backend venv + CI | **To be installed** (`requirements-dev.txt`) |
| GitHub account + repo `JeslinJoyDS/faculty_course_portal` | GitHub | Remote configured. **Visibility (public?) still to be confirmed.** |
| GitHub CLI (`gh`) | optional | Not installed. Not needed; GitHub website is enough. |
| AWS CLI | optional | Not installed. Not needed; AWS Console is enough. |
| EC2 instance (Ubuntu 22.04/24.04 or Amazon Linux 2023) with Docker + Compose plugin | AWS | **To be confirmed:** internship-provided or your own |
| SSH key pair for the EC2 instance | your PC + GitHub Secret | **To be confirmed.** Never paste it in chat. |

GitHub Actions used: `actions/checkout`, `actions/setup-python`, `docker/login-action`, `docker/setup-buildx-action`, `docker/build-push-action`. These are the official GitHub and Docker actions. Deployment uses plain `ssh`/`scp` commands, with no third-party deploy action.

---

## 8. Phase-wise implementation plan

Each phase ends with something verified, and PROGRESS.md is updated after every phase.

| Phase | Work | Verification | Needs you? |
|---|---|---|---|
| **1. Plan** | This document | Your approval | **Yes, approval** |
| **2. Backend** | CRUD + validation + error handlers + uptime + activity log + `/api/stats` breakdown; Gunicorn 1 worker/4 threads; pytest suite | `pytest` passes locally; manual `curl` checks | No |
| **3. Frontend** | Forms/modal, edit/delete, status/deadline, resource links + filter, real health metrics, loading/error states | Manual browser test of every button against the running backend | Quick visual check |
| **4. Docker** | Update Dockerfiles (build args `APP_VERSION`, `GIT_SHA`), `docker-compose.yml` for local, new `docker-compose.prod.yml` (image + tag from env vars, only port 80 published) | `docker compose up --build`; CRUD through `http://localhost:8081`; health checks report `healthy` | No |
| **5. GitHub repo** | Final `.gitignore`/secret scan, commit, push | `git grep` for keys/passwords; repo is public | **Yes:** confirm public repo; you run/approve `git push` |
| **6. CI/CD** | `ci-cd.yml`: **test** (pytest + Compose smoke test) → **build & push** both images to GHCR (`<sha>` + `latest`) → **deploy** over SSH → **verify** with `curl` and retries; fails if unhealthy or wrong commit | Green run in the Actions tab; both packages visible in GHCR | **Yes:** add 3 GitHub Secrets |
| **7. EC2** | Guide: install Docker, security group (80 + 22), create `~/faculty-portal`; first pipeline deploy | `http://<EC2-IP>/` and `http://<EC2-IP>/api/health` from your browser | **Yes:** EC2 access |
| **8. Testing** | Run every test category; record real outputs in TESTING_REPORT.md; fix defects | Evidence only; pending items marked "pending" | Some manual checks |
| **9. Docs** | README, DEPLOYMENT_GUIDE, TESTING_REPORT, SUBMISSION_DETAILS (only verified URLs) | Proof-read against the official checklist | Review |

### CI/CD pipeline in detail (`.github/workflows/ci-cd.yml`)

- **Triggers:** `push` to `main` (full pipeline), `pull_request` (tests only), `workflow_dispatch` (manual re-run).
- **Permissions:** `contents: read`, `packages: write`. The pipeline uses the built-in `GITHUB_TOKEN` for GHCR, so no personal access token is needed.
- **Concurrency:** one deployment at a time.
- **Jobs:**
  1. `test`: Python 3.12 → install → `pytest`. Then build both images with Compose, start them, and `curl` the frontend and `/api/health` through Nginx.
  2. `build-and-push`: log in to `ghcr.io` → build and push `ghcr.io/<owner-lowercase>/faculty-course-portal-backend:<sha>` and `…-frontend:<sha>` (+ `latest`), with OCI labels linking the images to the repo.
  3. `deploy`: write the SSH key from a secret to a temp file → `ssh-keyscan` the host → `scp docker-compose.prod.yml` → over SSH: `docker login ghcr.io` (token piped via stdin) → `IMAGE_TAG=<sha> docker compose pull && up -d` → `docker logout` → `docker image prune -f`.
  4. `verify`: from the runner, `curl http://$EC2_HOST/` and `/api/health` with retries. Check `status == healthy` and `commit == <sha>`. If either check fails, the job fails.
- **GitHub Secrets** (names only, never values in the repo): `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY`.

---

## 9. Potential technical issues and how the plan handles them

| # | Issue | Impact | Mitigation |
|---|---|---|---|
| 1 | **Gunicorn runs 2 workers, and each worker has its own copy of the in-memory lists** | After CRUD is added, an item saved in one worker is invisible to the other, and data seems to appear and disappear at random. Uptime would also differ per worker. | 1 worker + 4 threads + a lock. Plenty for a demo. |
| 2 | GHCR image names must be **lowercase**; the owner is `JeslinJoyDS` | Push fails with "invalid reference format" | Workflow lowercases the owner (`jeslinjoyds`) |
| 3 | New GHCR packages are **private** by default | EC2 can't pull without logging in; evaluators can't see them | EC2 logs in with the job's short-lived token during deploy. After the first push you set both packages to **Public** (one-time step in the GitHub UI). |
| 4 | GitHub-hosted runners use changing IPs | SSH from Actions fails if port 22 only allows your IP | Allow 22 from `0.0.0.0/0` **with key-only auth** (EC2 default; no passwords), or temporarily open it. The trade-off is documented. |
| 5 | EC2 public IP **changes after stop/start** | Pipeline and submitted URLs break | Update the `EC2_HOST` secret and SUBMISSION_DETAILS. An Elastic IP fixes this but AWS bills public IPv4 addresses, so it is **not** used without your approval. |
| 6 | In-memory data resets on every deploy or restart | Demo data reverts to the samples | Documented as a limitation. Sample data is reloaded on start. |
| 7 | Course code changes or deletes could leave assignments/resources pointing at a missing course | Broken references | Renames update linked items; delete is refused (409) while items still use the course |
| 8 | Two Health page rows are hardcoded | Breaks your "no simulated status" rule | Replace with real measured values |
| 9 | `docker-compose.cloud.yml` builds on EC2 | Doesn't meet "pull images from GHCR" | Replace it with `docker-compose.prod.yml`, which pulls by tag (**rename needs your OK**) |
| 10 | Nginx resolves `backend` when it starts | Nginx exits if the backend isn't up yet | Already handled by `depends_on: service_healthy`. Keep it. |
| 11 | Port 80 already used on EC2 (e.g. Apache from earlier labs) | Frontend container fails to start | The guide includes a `sudo ss -tlnp \| grep :80` check |
| 12 | Old images fill EC2 disk (8 GB default) | Pulls fail over time | `docker image prune -f` after each deploy |
| 13 | README claims testing that isn't recorded, and the status checklist is stale | Credibility at evaluation | Rewrite with real results in TESTING_REPORT.md |
| 14 | Repo must be public for evaluators | Submission rejected | Confirm in GitHub → Settings → General → Danger Zone |
| 15 | Local Python 3.10 vs container 3.12 | Minor differences | CI runs tests on 3.12, the same as the image |

---

## 10. Requirement traceability matrix

Legend: **Done** = implemented *and* verified · **Partial** = exists but incomplete or unverified · **Planned** = not started.

### Official requirements (PROJECT_REQUIREMENTS.md)

| ID | Requirement | Implementation | Verification | Current |
|---|---|---|---|---|
| OR-1 | Frontend UI | `frontend/` (HTML/CSS/JS) | Browser test locally + on EC2 | Partial |
| OR-2 | Backend handling API requests | `backend/app.py` (Flask) | pytest + curl | Partial |
| OR-3 | Sample/in-memory data, no DB | Python lists in `app.py` | Code review | Done |
| OR-4 | Separate frontend/backend folders | `frontend/`, `backend/` | Tree listing | Done |
| OR-5 | Frontend Dockerfile | `frontend/Dockerfile` | `docker build` | Partial (builds earlier; re-verify) |
| OR-6 | Backend Dockerfile | `backend/Dockerfile` | `docker build` | Partial (re-verify) |
| OR-7 | `.github/workflows/ci-cd.yml` | Phase 6 | File in repo | Planned |
| OR-8 | Source pushed to GitHub | `origin/main` | GitHub web view | Partial (4 commits pushed; final code pending) |
| OR-9 | Pipeline builds + pushes both images to GHCR | `build-and-push` job | GHCR Packages page | Planned |
| OR-10 | Pipeline deploys to EC2 | `deploy` job | Actions log + EC2 `docker ps` | Planned |
| OR-11 | Deployed frontend works | — | `http://<EC2-IP>/` | Planned |
| OR-12 | Backend API responds | — | `http://<EC2-IP>/api/health` | Planned |
| OR-13 | Frontend ↔ backend communication | Nginx `/api/` proxy | CRUD via UI on EC2 | Partial (works locally per README; re-verify) |
| OR-14 | Pipeline completes successfully | `verify` job | Green run | Planned |
| OR-15 | Reachable on EC2 public IP | Port 80, security group | External browser | Planned |
| OR-16 | No credentials committed | `.gitignore`, secrets in GitHub | `git grep` + history scan | Partial (.gitignore OK; scan pending) |
| OR-17 | Repo accessible to evaluators | Public repo | Open in a logged-out browser | Planned (confirm) |
| OR-18 | Submission details | `SUBMISSION_DETAILS.md` | Real URLs only | Planned |

### Functional requirements (your proposed application)

| ID | Requirement | Backend | Frontend | Current |
|---|---|---|---|---|
| FR-1.1 | Dashboard totals (courses/assignments/resources) | `GET /api/stats` | stat cards | Partial (exists; verify) |
| FR-1.2 | Dashboard system status | `GET /api/health` | status card | Planned |
| FR-1.3 | Recent academic activities | `GET /api/activities` | activity list | Planned |
| FR-2.1 | Display courses | `GET /api/courses` | course cards | Partial |
| FR-2.2 | Add course | `POST /api/courses` | form | Planned |
| FR-2.3 | Edit course | `PUT /api/courses/<id>` | form | Planned |
| FR-2.4 | Delete course | `DELETE /api/courses/<id>` | button + confirm | Planned |
| FR-2.5 | Search courses | client-side filter | search box | Partial (exists; verify) |
| FR-3.1 | Display assignments | `GET /api/assignments` | list | Partial |
| FR-3.2–3.4 | Create / edit / delete assignments | POST / PUT / DELETE | form + buttons | Planned |
| FR-3.5 | Status and deadline | `status`, `due_date` fields | badges, Overdue | Planned |
| FR-4.1 | Display resources | `GET /api/resources` | list | Partial |
| FR-4.2 | Add resource with link | `POST /api/resources` | form | Planned |
| FR-4.3 | Categorise by course | `?course=` + `course` field | filter dropdown | Planned |
| FR-4.4 | Remove resource | `DELETE /api/resources/<id>` | button | Planned |
| FR-5.1 | API availability | real fetch result | health page | Partial |
| FR-5.2 | Health status | `status` field | health page | Partial |
| FR-5.3 | Backend uptime | `uptime_seconds` | health page | Planned |
| FR-5.4 | API response time | browser-measured | health page | Planned |
| FR-5.5 | Application version | `version` + `commit` | health page | Partial (version only) |

### Non-functional requirements

| ID | Requirement | How | Current |
|---|---|---|---|
| NFR-1 | Input validation + correct HTTP codes | validators + JSON error handlers | Planned |
| NFR-2 | Loading indicators + clear error messages | `script.js` | Partial |
| NFR-3 | Responsive UI | existing CSS breakpoints | Partial (verify) |
| NFR-4 | No hardcoded EC2 IP; relative API paths | `/api` + Nginx proxy | Done (code review) |
| NFR-5 | Backend not publicly exposed | prod Compose publishes only 80 | Planned (on EC2) |
| NFR-6 | Gunicorn in production | backend Dockerfile CMD | Partial (worker count to fix) |
| NFR-7 | Container health checks | Compose `healthcheck` | Partial (re-verify) |
| NFR-8 | Immutable SHA image tags | workflow tags | Planned |
| NFR-9 | Secrets only in GitHub Secrets | `EC2_*` secrets, `GITHUB_TOKEN` | Planned |
| NFR-10 | In-memory data loss documented | README/limitations | Planned |

---

## 11. How it all works (plain-language explanation)

1. **The app.** The *backend* is a small Python program (Flask) that keeps courses, assignments and resources in memory and answers web requests such as "give me all courses" or "add this assignment". The *frontend* is the web page the faculty member sees. Its JavaScript sends requests to the backend and draws the results.
2. **Nginx** is a web server. It hands the web page to the browser, and whenever the page asks for something under `/api/...` it passes the request to the backend. The browser therefore only needs one address: the EC2 IP.
3. **Docker** packs each part, with everything it needs, into an *image*: a ready-to-run box. There is one image for the frontend and one for the backend. **Docker Compose** starts both boxes together and connects them on a private network.
4. **GitHub** stores the code. **GHCR** (GitHub Container Registry) stores the images, like an app store for containers.
5. **GitHub Actions** is a robot that runs whenever you push code to `main`. It tests the backend, builds both images, uploads them to GHCR, logs in to the EC2 server using a key kept in GitHub Secrets, tells the server to download the new images and restart, and then opens the site to check that it is healthy. If anything fails, the run turns red.
6. **AWS EC2** is the cloud computer that runs the two containers 24/7. Only port 80 (web) and 22 (SSH for the robot) are open; the backend stays hidden behind Nginx.
7. **What you submit:** the repo link, `http://<EC2-IP>/` (frontend), `http://<EC2-IP>/api/health` (backend), a link to the green Actions run, and the two GHCR image names.

---

## 12. Decisions needed before Phase 2

1. **Approve this plan** (or tell me what to change).
2. **EC2:** Is there an internship-provided instance? Which OS (Ubuntu / Amazon Linux)? Can you already SSH into it? (Don't share the key; just yes or no.)
3. **Repository:** Is `github.com/JeslinJoyDS/faculty_course_portal` public, and is that the repo you'll submit?
4. **Replace `docker-compose.cloud.yml`** with `docker-compose.prod.yml` (pulls GHCR images instead of building on EC2)?
5. **Assignment status values:** `Draft` / `Published` / `Closed` (with automatic Overdue badge). OK, or do you prefer others?
