# Submission Details — Faculty Course Management Portal

Only verified values are filled in. Everything else stays **PENDING** until it has been checked.

| Item | Value | Verified? |
|---|---|---|
| Project Name | Faculty Course Management Portal | ✅ |
| GitHub Repository | https://github.com/JeslinJoyDS/faculty_course_portal | ✅ Public (2026-12-04: page opens and `git ls-remote` works without login) |
| Frontend URL | PENDING: `http://<EC2-public-IP>/` after deployment | ⏳ PENDING |
| Backend API URL | PENDING: `http://<EC2-public-IP>/api/health` after deployment | ⏳ PENDING |
| CI/CD Status | CI and GHCR publishing: **passing** for commit `5d27a7c` (workflow badge "passing", 2026-12-04 15:30). Deployment job **not executed** (gated by `DEPLOY_ENABLED`). Workflow: https://github.com/JeslinJoyDS/faculty_course_portal/actions/workflows/ci-cd.yml | ✅ CI + publish · ⏳ deploy pending |
| Frontend GHCR image | `ghcr.io/jeslinjoyds/faculty-course-portal-frontend:5d27a7cf58f894ed2b34ecb2cb454e36bb722997` (also `:latest`), digest `sha256:ca109e69da34d13b216d9c8db899ca67e01004538772afebca9e52656e873d4f` | ✅ Pulled anonymously; revision label = commit |
| Backend GHCR image | `ghcr.io/jeslinjoyds/faculty-course-portal-backend:5d27a7cf58f894ed2b34ecb2cb454e36bb722997` (also `:latest`), digest `sha256:3af1c173ff33d80295e387a02c1711372c3435293aaac3cbd9d95de2046861eb` | ✅ Pulled anonymously; revision label = commit |

Package pages: https://github.com/JeslinJoyDS?tab=packages

Note: every push to `main` publishes new images tagged with that commit's SHA. The values above are the first verified publish. Before submitting, update them to the commit that is actually deployed on EC2.

## Final verification checklist (from the official guidelines)

| Check | Status |
|---|---|
| Frontend application loads successfully | ✅ Locally (Docker, and the GHCR images run locally) · ⏳ EC2 pending |
| Backend API responds successfully | ✅ Locally · ⏳ EC2 pending |
| Frontend can communicate with the backend | ✅ Locally through Nginx · ⏳ EC2 pending |
| Both Docker images are available in GHCR | ✅ Both pulled anonymously (public), commit `5d27a7c` |
| GitHub Actions pipeline completes successfully | ✅ CI + publish passing · ⏳ deploy job not yet enabled |
| Application accessible through the EC2 public IP | ⏳ Pending |
| No credentials committed to GitHub | ✅ Scan of the committed tree found none (2026-12-04) |
