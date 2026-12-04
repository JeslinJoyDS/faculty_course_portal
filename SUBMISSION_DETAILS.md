# Submission Details — Faculty Course Management Portal

Every value below was re-checked on 2026-12-04 at 20:20 IST.

| Item | Value | Verified? |
|---|---|---|
| Project Name | Faculty Course Management Portal | ✅ |
| GitHub Repository | https://github.com/JeslinJoyDS/faculty_course_portal | ✅ Public |
| Frontend URL | http://3.27.254.148/ | ✅ HTTP 200 from outside AWS |
| Backend API URL | http://3.27.254.148/api/health (all API routes are under `/api/`) | ✅ `"status": "healthy"` |
| CI/CD Pipeline Status | **Passing**: CI → GHCR publish → EC2 deploy (workflow badge "passing") | ✅ |
| Successful workflow run | https://github.com/JeslinJoyDS/faculty_course_portal/actions/runs/47321410742 (CI, Publish and Deploy jobs all succeeded) | ✅ |
| Workflow file | https://github.com/JeslinJoyDS/faculty_course_portal/blob/main/.github/workflows/ci-cd.yml | ✅ |
| Deployed commit SHA | `a378bac6127e37f1da1e6e9d1d101934c8c18de7` | ✅ Reported by the live `/api/health` and by the running container image tags |
| Frontend GHCR image | `ghcr.io/jeslinjoyds/faculty-course-portal-frontend:a378bac6127e37f1da1e6e9d1d101934c8c18de7` (also `:latest`), digest `sha256:a4a5cc45b497ff21c2e1dea3c24fac5988f617d6025c7fb91b991eb65cdbc7a5` | ✅ Public; `latest` = same digest |
| Backend GHCR image | `ghcr.io/jeslinjoyds/faculty-course-portal-backend:a378bac6127e37f1da1e6e9d1d101934c8c18de7` (also `:latest`), digest `sha256:c2affb8d2e252ac51840d77d23d73c510735e10c4e2001a38c2aaba4cc0572c0` | ✅ Public; `latest` = same digest |
| Package pages | https://github.com/JeslinJoyDS?tab=packages | ✅ |

> Every push to `main` runs the pipeline again and redeploys. The commit that updates this document is marked `[skip ci]`, so it does not redeploy. The live site stays on `a378bac`, which is the last commit that changed code or deployment files. The earlier run [47319105262](https://github.com/JeslinJoyDS/faculty_course_portal/actions/runs/47319105262), which deployed `a140872`, also succeeded. `a378bac` added only documentation on top of `a140872`.

## Final verification results (EC2, from outside AWS)

`python scripts/smoke_test.py http://3.27.254.148 --expect-commit a378bac6… --read-only` → **11/11 passed**

| Check | Result |
|---|---|
| Frontend page loads (`GET /`) | ✅ HTTP 200 |
| Static files (`/style.css`, `/script.js`) | ✅ HTTP 200 |
| Backend health through the Nginx proxy | ✅ HTTP 200, version 1.1.0, environment `production` |
| Deployed commit matches the pipeline commit | ✅ `a378bac…` |
| Containers on EC2 (`docker ps`) | ✅ `faculty-frontend` and `faculty-backend` both `Up (healthy)`, running the `a378bac` GHCR images; backend port 5000 is not published to the host |
| Running images match GHCR | ✅ Same tags as above; `latest` has the same digest as `a378bac` |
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

- [ ] In GitHub **Actions**, delete the old runs for commits `40cd20f`, `3979de8` and `5d27a7c` (run IDs 47317971657, 47312598980, 47311667330).
- [ ] Wait a few hours for GitHub to refresh the repository's Contributors box, and check it before submitting.
- [ ] Open the frontend and backend URLs in a private browser window to confirm they work.
- [ ] Capture the screenshots listed above.
- [ ] Submit: repository URL, frontend URL, backend API URL, workflow run URL, both GHCR image names.
- [ ] Keep the EC2 instance **running** until the evaluation is finished. The public IP changes if the instance is stopped and started again.
- [ ] After evaluation: stop or terminate the instance, and restrict or remove the port 22 rule.
