# Submission Details — Faculty Course Management Portal

Every value below was checked on 2026-12-04 (times are IST).

| Item | Value | Verified? |
|---|---|---|
| Project Name | Faculty Course Management Portal | ✅ |
| GitHub Repository | https://github.com/JeslinJoyDS/faculty_course_portal | ✅ Public |
| Frontend URL | http://3.27.254.148/ | ✅ HTTP 200 from outside AWS |
| Backend API URL | http://3.27.254.148/api/health (all API routes are under `/api/`) | ✅ `"status": "healthy"` |
| CI/CD Pipeline Status | **Passing**: CI → GHCR publish → EC2 deploy (workflow badge "passing") | ✅ |
| Successful workflow run | https://github.com/JeslinJoyDS/faculty_course_portal/actions/runs/47319105262 (attempt 2, after the security-group fix) | ✅ |
| Workflow file | https://github.com/JeslinJoyDS/faculty_course_portal/blob/main/.github/workflows/ci-cd.yml | ✅ |
| Deployed commit SHA | `a140872e60af4b1720ea1b65618fe2a9d9d63e6e` | ✅ Reported by the live `/api/health` |
| Frontend GHCR image | `ghcr.io/jeslinjoyds/faculty-course-portal-frontend:a140872e60af4b1720ea1b65618fe2a9d9d63e6e` (also `:latest`), digest `sha256:512e12c73394b462e6dc74fcab99d436f707bbb0690ec4d8739236c5945ce25f` | ✅ Public; `latest` = same digest |
| Backend GHCR image | `ghcr.io/jeslinjoyds/faculty-course-portal-backend:a140872e60af4b1720ea1b65618fe2a9d9d63e6e` (also `:latest`), digest `sha256:eb76b229cf0e358fde63f0378643cee9d3f5557336e5c4abfede2e4a0542fe59` | ✅ Public; `latest` = same digest |
| Package pages | https://github.com/JeslinJoyDS?tab=packages | ✅ |

> Every push to `main` runs the pipeline again and redeploys. After this document is committed, the live `/api/health` shows the newest commit on `main`. That commit contains only documentation changes on top of `a140872`.

## Final verification results (EC2, from outside AWS)

`python scripts/smoke_test.py http://3.27.254.148 --expect-commit a140872e… --read-only` → **11/11 passed**

| Check | Result |
|---|---|
| Frontend page loads (`GET /`) | ✅ HTTP 200 |
| Static files (`/style.css`, `/script.js`) | ✅ HTTP 200 |
| Backend health through the Nginx proxy | ✅ HTTP 200, version 1.1.0, environment `production` |
| Deployed commit matches the pipeline commit | ✅ `a140872…` |
| Dashboard statistics | ✅ 4 courses, 4 assignments (Draft 1, Published 2, Closed 1, 1 overdue), 4 resources |
| `GET /api/courses`, `/api/assignments`, `/api/resources`, `/api/activities` | ✅ HTTP 200 |
| Deadline timezone consistent | ✅ Asia/Kolkata |
| Backend port 5000 not reachable from the internet | ✅ Connection fails; only port 80 is public |

## Official checklist

| Check | Status |
|---|---|
| Frontend application loads successfully | ✅ |
| Backend API responds successfully | ✅ |
| Frontend can communicate with the backend | ✅ Through Nginx `/api/` |
| Both Docker images are available in GHCR | ✅ |
| GitHub Actions pipeline completes successfully | ✅ CI, publish and deploy |
| Application accessible through the EC2 public IP | ✅ http://3.27.254.148/ |
| No credentials committed to GitHub | ✅ Deployment credentials are stored only in GitHub Secrets |

## Screenshots to capture for the submission

1. **GitHub repository** home page (README and CI badge visible).
2. **GitHub Actions**: the successful run, showing all three jobs (CI, Publish, Deploy) green.
3. **Publish job summary**: the "Images published to GHCR" table.
4. **GHCR packages** page: both `faculty-course-portal-frontend` and `-backend`.
5. **Live frontend dashboard**: `http://3.27.254.148/` with the address bar visible.
6. **Courses, Assignments and Resources** pages (one screenshot each, or one showing an add/edit).
7. **System Health** page: backend healthy, commit, uptime, response time.
8. **Backend API**: `http://3.27.254.148/api/health` JSON in the browser.
9. **AWS console**: EC2 instance running (public IP visible) and the security group inbound rules.
10. **(Optional)** `docker ps` on EC2 showing both containers healthy.

## Final submission checklist

- [ ] Wait a few hours for GitHub to refresh the repository's Contributors box, and check it before submitting.
- [ ] Open the frontend and backend URLs in a private browser window to confirm they work.
- [ ] Capture the screenshots listed above.
- [ ] Submit: repository URL, frontend URL, backend API URL, workflow run URL, both GHCR image names.
- [ ] Keep the EC2 instance **running** until the evaluation is finished. The public IP changes if the instance is stopped and started again.
- [ ] After evaluation: stop or terminate the instance, and restrict or remove the port 22 rule.
