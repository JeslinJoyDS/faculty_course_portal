# Faculty Course Management Portal

[![CI/CD](https://github.com/JeslinJoyDS/faculty_course_portal/actions/workflows/ci-cd.yml/badge.svg?branch=main)](https://github.com/JeslinJoyDS/faculty_course_portal/actions/workflows/ci-cd.yml)

## NeST Digital Academy - Faculty Internship Programme on DevOps

### Project Overview

The Faculty Course Management Portal is a full-stack web application developed as part of the Faculty Internship Programme on DevOps conducted by NeST Digital Academy.

Faculty members use it to manage **courses**, **assignments** (with deadlines and statuses) and **academic resources** (links grouped by course) from one dashboard. A **System Health** page shows live backend status, measured from real API calls.

The project demonstrates an end-to-end DevOps workflow: application development, version control, containerisation, a CI/CD pipeline, a container registry (GHCR) and cloud deployment (AWS EC2).

> **Data note:** the backend uses **in-memory sample data** (no database), as allowed by the internship guidelines. **All changes are lost when the backend restarts or is redeployed**, and the fictional sample data is loaded again.
>
> **Security note:** there is **no login**. Anyone who can open the deployed URL can add, edit or delete data. This is acceptable for a short-lived demonstration with fictional data, but not for real use. See [Limitations](#limitations).

## Objectives

- Develop a responsive frontend application.
- Implement REST APIs using Python Flask.
- Integrate frontend and backend services through an Nginx reverse proxy.
- Manage source code using Git and GitHub.
- Containerise the frontend and backend separately using Docker.
- Build and publish images to GitHub Container Registry (GHCR) with GitHub Actions.
- Deploy the application automatically to AWS EC2.
- Monitor application health and troubleshoot failures.

## Application Features

| Module | Features |
|---|---|
| Dashboard | Total courses, assignments (with Published / Draft / Closed / Overdue breakdown) and resources; live system status; recent academic activities; course overview |
| Courses | List, search, add, edit, delete (delete is refused while assignments or resources still use the course) |
| Assignments | List sorted by deadline, create, edit, delete; status **Draft / Published / Closed**; deadline with days remaining; automatic **Overdue** label for Published assignments past their deadline. Dates are calculated by the backend in the application timezone (`APP_TIMEZONE`, default **Asia/Kolkata**), so every user sees the same result |
| Resources | List, add, edit, delete; clickable links (http/https only); filter by course |
| System Health | Backend API availability, health status, **measured response time**, backend **uptime**, version, build commit, environment, deadline timezone, start time, last check; automatic refresh every 30 s |
| General | Input validation with per-field error messages, loading indicators, clear error messages when the backend is unavailable, responsive layout (desktop and mobile) |

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript (no framework) |
| Frontend server | Nginx (alpine): serves static files and proxies `/api/` |
| Backend | Python 3.12, Flask 3.1, Flask-CORS (local dev mode only) |
| Backend server | Gunicorn (1 worker, 4 threads) |
| Data | In-memory Python lists (no database) |
| Testing | pytest; Python smoke test script |
| Containers | Docker, Docker Compose |
| Source control | Git, GitHub |
| CI/CD | GitHub Actions (`.github/workflows/ci-cd.yml`) |
| Registry | GitHub Container Registry (GHCR) |
| Cloud | AWS EC2 (live at http://3.27.254.148/) |

## Application Architecture

```
Browser
   │  http://<host>/          (only port 80 public on EC2)
   ▼
Frontend container: Nginx
   ├── /            → index.html, style.css, script.js
   └── /api/*       → reverse proxy ──▶ Backend container: Gunicorn + Flask (port 5000, internal only)
                                              └── in-memory data
```

- The JavaScript uses **relative API paths** (`/api/...`), so no server IP is hardcoded.
- The backend port is not exposed to the internet. Only Nginx talks to it, over a private Docker network.
- Gunicorn runs **one worker** (with 4 threads) so every request sees the same in-memory data, and a lock protects every change.

## Project Structure

```
faculty_course_portal/
├── frontend/
│   ├── index.html            page layout (5 sections + add/edit dialog)
│   ├── style.css             styles (responsive)
│   ├── script.js             API calls, rendering, forms, health checks
│   ├── nginx.conf            static files + /api reverse proxy
│   ├── Dockerfile
│   └── .dockerignore
├── backend/
│   ├── app.py                Flask REST API + sample data
│   ├── requirements.txt      runtime dependencies
│   ├── requirements-dev.txt  test dependencies (pytest)
│   ├── tests/test_app.py     automated API tests
│   ├── Dockerfile
│   └── .dockerignore
├── scripts/
│   ├── smoke_test.py         end-to-end test through Nginx (local, CI or EC2)
│   └── deploy.sh             runs on EC2: pull images, start, wait for healthy
├── .github/workflows/
│   └── ci-cd.yml             CI/CD pipeline: ci → publish (GHCR) → deploy (gated)
├── docker-compose.yml        local: builds and runs both containers
├── docker-compose.prod.yml   EC2 / CI: runs the GHCR images by commit-SHA tag
├── PROJECT_REQUIREMENTS.md   official submission guidelines
├── PROJECT_PLAN.md           architecture and implementation plan
├── PROGRESS.md               progress log
├── DEPLOYMENT_GUIDE.md       CI/CD, GHCR, EC2, secrets, troubleshooting, rollback
├── TESTING_REPORT.md         actual test results
└── SUBMISSION_DETAILS.md     submission details (verified values only)
```

## API Endpoints

All responses are JSON. Errors have the form `{"error": "...", "details": {"field": "message"}}`.

| Method | Endpoint | Description | Success | Error codes |
|---|---|---|---|---|
| GET | `/` | Backend information | 200 | |
| GET | `/api/health` | Status, version, commit, environment, start time, uptime, record counts, timezone, today | 200 | |
| GET | `/api/stats` | Counts + assignments by status + overdue count + today/timezone | 200 | |
| GET | `/api/activities` | Last 10 create/update/delete activities | 200 | |
| GET | `/api/courses` | List courses | 200 | |
| GET | `/api/courses/<id>` | One course | 200 | 404 |
| POST | `/api/courses` | Add course | 201 | 400, 409 (duplicate code), 415 |
| PUT | `/api/courses/<id>` | Edit course (a code change also updates linked items) | 200 | 400, 404, 409 |
| DELETE | `/api/courses/<id>` | Delete course | 200 | 404, 409 (still in use) |
| GET | `/api/assignments` | List (each item includes `is_overdue` and `days_until_due`) | 200 | |
| GET | `/api/assignments/<id>` | One assignment | 200 | 404 |
| POST | `/api/assignments` | Create assignment | 201 | 400, 415 |
| PUT | `/api/assignments/<id>` | Edit assignment | 200 | 400, 404 |
| DELETE | `/api/assignments/<id>` | Delete assignment | 200 | 404 |
| GET | `/api/resources?course=PY` | List resources (optional course filter) | 200 | |
| GET | `/api/resources/<id>` | One resource | 200 | 404 |
| POST | `/api/resources` | Add resource | 201 | 400, 415 |
| PUT | `/api/resources/<id>` | Edit resource | 200 | 400, 404 |
| DELETE | `/api/resources/<id>` | Delete resource | 200 | 404 |

Unknown routes return JSON 404, and wrong HTTP methods return JSON 405.

**Field rules**

| Entity | Fields |
|---|---|
| Course | `code` (required, letters/digits, max 10, unique, stored uppercase), `name` (required, 3–100), `description` (optional, max 300) |
| Assignment | `course` (required, existing course code), `title` (required, 3–100), `description` (optional, max 500), `due_date` (required, `YYYY-MM-DD`), `status` (required: `Draft`, `Published` or `Closed`) |
| Resource | `course` (required, existing course code), `title` (required, 3–100), `url` (required, `http://` or `https://`, max 500), `description` (optional, max 300) |

Example (VS Code terminal, Git Bash):

```
curl -X POST http://127.0.0.1:8081/api/courses \
     -H "Content-Type: application/json" \
     -d '{"code": "DEV101", "name": "DevOps Fundamentals"}'
```

## Configuration

| Variable | Where | Default | Meaning |
|---|---|---|---|
| `APP_TIMEZONE` | backend | `Asia/Kolkata` | Timezone used for "today", overdue labels and days-until-due. Unknown values fall back to the default. Example: `APP_TIMEZONE=UTC docker compose up -d` |
| `APP_ENV` | backend | `production` (`local-docker` in `docker-compose.yml`) | Shown on the health page |
| `APP_VERSION`, `GIT_SHA` | backend build args | `1.1.0`, `local` | Set by CI; shown in `/api/health` |
| `IMAGE_TAG`, `GHCR_OWNER` | `docker-compose.prod.yml` | `latest`, `jeslinjoyds` | Which GHCR images to run |

## Local Installation and Execution (Docker Compose, primary method)

**Docker Compose is the primary and supported way to run the project**, locally and in production. It runs exactly the same Nginx + Gunicorn setup that is deployed.

### Prerequisites

- Docker Desktop (with Docker Compose)
- Git
- A web browser

### Build and start (VS Code terminal, project root)

```
docker compose up -d --build
docker compose ps
```

Wait until both containers show `(healthy)`.

### Local URLs

| Service | URL |
|---|---|
| Frontend (application) | http://127.0.0.1:8081 |
| Backend API through Nginx | http://127.0.0.1:8081/api/health |
| Backend directly (local testing only) | http://127.0.0.1:5000/api/health |

On Windows, `127.0.0.1` responds faster than `localhost`, because `localhost` tries IPv6 first.

### Logs, stop, rebuild

```
docker compose logs backend
docker compose logs frontend
docker compose down
docker compose up -d --build
```

## Running the Tests

### Backend unit/API tests (VS Code terminal)

```
cd backend
python -m venv .venv
.venv\Scripts\activate          (Command Prompt / PowerShell)
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

### End-to-end smoke test (containers must be running; project root)

```
python scripts/smoke_test.py http://127.0.0.1:8081
```

Actual results are recorded in [TESTING_REPORT.md](TESTING_REPORT.md).

## Optional: run without Docker (development only, not tested in this phase)

Terminal 1 (backend): `cd backend`, activate the venv, then `python app.py`, which serves http://127.0.0.1:5000.
Terminal 2 (frontend): `cd frontend`, then `python -m http.server 8080 --bind 127.0.0.1`, and open http://127.0.0.1:8080.

In this mode `script.js` calls Flask directly on port 5000, and Flask-CORS allows it. Stop the Docker containers first, because they also use port 5000. This mode uses Flask's development server, not Gunicorn or Nginx. Use Docker Compose for demonstrations.

## CI/CD, GHCR and Deployment

Every push to `main` runs `.github/workflows/ci-cd.yml`:

1. **ci**: installs dependencies, runs the 55 backend tests, validates both Compose files, builds both images, starts them with `docker-compose.prod.yml` and smoke-tests them through Nginx.
2. **publish**: pushes the **exact tested images** to GHCR using the built-in `GITHUB_TOKEN`, then verifies both tags in the registry.
3. **deploy** *(gated, not yet enabled)*: connects to EC2 over SSH with a dedicated key and strict host verification, pulls the images for this commit, starts them, waits for *healthy*, and verifies the public URL.

Images (owner must be lowercase):

| Image | Tags |
|---|---|
| `ghcr.io/jeslinjoyds/faculty-course-portal-frontend` | `<full-commit-sha>` (immutable), `latest` |
| `ghcr.io/jeslinjoyds/faculty-course-portal-backend` | `<full-commit-sha>` (immutable), `latest` |

Production runs `docker-compose.prod.yml`, which **pulls** these images and builds nothing on the server. Only port 80 is published; the backend port 5000 stays inside the Docker network.

Full instructions (GHCR visibility, EC2 setup, secrets, verification, troubleshooting, rollback): **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)**.

## Project Status

- [x] Environment setup
- [x] Frontend development (all modules, CRUD, validation messages, health metrics)
- [x] Backend development (REST CRUD, validation, health, activities)
- [x] Frontend and backend integration through Nginx (verified locally)
- [x] Docker containerisation (verified locally)
- [x] Automated tests (55 API tests, 22-check smoke test, 21-check browser test)
- [x] Application timezone for deadlines (Asia/Kolkata by default)
- [x] GitHub Actions CI/CD workflow created
- [ ] CI run and GHCR publishing verified on GitHub (see PROGRESS.md)
- [ ] AWS EC2 deployment (deploy job gated; waiting for EC2 details and approval)
- [ ] Final submission details

## Limitations

- **No persistent storage:** data is held in memory and is reset to the sample data whenever the backend restarts or is redeployed.
- **Single backend process:** required to keep in-memory data consistent. This is fine for a demonstration, but it doesn't scale horizontally.
- **Publicly accessible CRUD without authentication:** there are no user accounts, logins or roles. Once deployed on a public IP, **anyone on the internet** can add, edit or delete courses, assignments and resources, and can fill the in-memory lists with junk data. There is also no rate limiting. Mitigations used here: only fictional data, data resets on restart, input validation and length limits, HTML output escaped (`textContent`), links limited to http/https, and the backend port is not exposed. For real use you would add authentication (e.g. login with sessions or tokens), authorisation, HTTPS, rate limiting and a database.
- **HTTP only:** no HTTPS/TLS certificate is configured.
- **Deadlines:** dates are calculated in one application timezone (`APP_TIMEZONE`, default Asia/Kolkata). A deadline counts as overdue from the start of the next day in that timezone.
- All academic data is fictional sample data.

## Internship Details

Programme: Faculty Internship Programme on DevOps

Organization: NeST Digital Academy

Duration: 45 Hours

## Author

Jeslin Joy

Assistant Professor

Rajagiri School of Engineering & Technology

## Acknowledgement

I acknowledge NeST Digital Academy for providing training and guidance through the Faculty Internship Programme on DevOps.
