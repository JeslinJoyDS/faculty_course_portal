# Submission Details — Faculty Course Management Portal

Only verified values are filled in. Everything else stays **PENDING** until it has been checked.

| Item | Value | Verified? |
|---|---|---|
| Project Name | Faculty Course Management Portal | ✅ |
| GitHub Repository | https://github.com/JeslinJoyDS/faculty_course_portal | ✅ Public (2026-12-04: page opens and `git ls-remote` works without login) |
| Frontend URL | PENDING: `http://<EC2-public-IP>/` after deployment | ⏳ PENDING |
| Backend API URL | PENDING: `http://<EC2-public-IP>/api/health` after deployment | ⏳ PENDING |
| CI/CD Status | PENDING: link to a successful GitHub Actions run | ⏳ PENDING |
| Frontend GHCR image | PENDING: planned name `ghcr.io/jeslinjoyds/faculty-course-portal-frontend:<commit-sha>` | ⏳ PENDING |
| Backend GHCR image | PENDING: planned name `ghcr.io/jeslinjoyds/faculty-course-portal-backend:<commit-sha>` | ⏳ PENDING |

## Final verification checklist (from the official guidelines)

| Check | Status |
|---|---|
| Frontend application loads successfully | ✅ Locally (Docker) · ⏳ EC2 pending |
| Backend API responds successfully | ✅ Locally · ⏳ EC2 pending |
| Frontend can communicate with the backend | ✅ Locally through Nginx · ⏳ EC2 pending |
| Both Docker images are available in GHCR | ⏳ Pending |
| GitHub Actions pipeline completes successfully | ⏳ Pending |
| Application accessible through the EC2 public IP | ⏳ Pending |
| No credentials committed to GitHub | ✅ Scan of the files to be committed found none · ⏳ re-check before push |
