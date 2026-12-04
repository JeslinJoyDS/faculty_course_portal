# Deployment Guide — Faculty Course Management Portal

This guide explains how the code travels from GitHub to a running website on AWS EC2, and what you configure by hand. Every command says **where** to run it:

- 💻 **VS Code terminal** (your Windows PC, project folder)
- 🌐 **GitHub website**
- ☁️ **AWS Console** (web)
- 🖥️ **EC2 terminal** (after `ssh` into the instance)

> **Current status:** CI and GHCR publishing are configured. The **deploy job is switched off** (gated) until the EC2 instance is ready and you approve. See section 6.

---

## 1. The big picture

```
 you: git push ──▶ GitHub repo ──▶ GitHub Actions (ci-cd.yml)
                                    │
                                    ├─ 1. ci       test + build + run + smoke test
                                    ├─ 2. publish  push the tested images to GHCR
                                    └─ 3. deploy   (gated) SSH to EC2 → pull → restart → verify
                                                            │
                              GHCR ◀─── docker pull ────────┘
                                                            ▼
                                     EC2: Nginx (port 80) ──/api──▶ Flask backend (internal)
```

In simple words: GitHub Actions tests your code, packs it into two Docker images, stores them in GitHub's container registry (GHCR), and then tells the EC2 server to download and run exactly those images.

---

## 2. GitHub repository configuration

| Item | Value |
|---|---|
| Repository | https://github.com/JeslinJoyDS/faculty_course_portal (public) |
| Default branch | `main` |
| Workflow file | `.github/workflows/ci-cd.yml` |

🌐 **One-time settings to check**

1. **Settings → Actions → General → Workflow permissions**: leave the default "Read repository contents and packages permissions". The workflow asks for the extra `packages: write` permission itself, only in the publish job.
2. **Settings → Actions → General → Fork pull request workflows**: keep "Require approval for first-time contributors" (or stricter).

---

## 3. The GitHub Actions workflow explained

The file `.github/workflows/ci-cd.yml` runs on:
- every **push to `main`**, which runs all jobs (deploy only if enabled);
- every **pull request to `main`**, which runs **CI only** (nothing is published);
- a **manual run** (🌐 Actions → CI/CD → "Run workflow"), which behaves like a push to `main`.

Permissions are least-privilege: the whole workflow starts with `contents: read`. Only `publish` gets `packages: write`, and `deploy` gets `packages: read`.

### Job 1: `ci` (Continuous Integration)

| Step | What it does | Why |
|---|---|---|
| Check out | Downloads the repository | Needs the code |
| Set up Python 3.12 | Same version as the backend image | Tests match production |
| Install dependencies | `pip install -r backend/requirements-dev.txt` | Flask, Gunicorn, tzdata, pytest |
| Run tests | `python -m pytest -v` (55 tests) | Stops the pipeline if any API behaviour is broken |
| Validate Compose | `docker compose config --quiet` for both files | Catches YAML mistakes early |
| Build images | `docker build` for backend and frontend, tagged with the commit SHA, with OCI labels linking them to the repo | Produces the release candidate |
| Start containers | `docker-compose.prod.yml up --wait --pull never` | Runs the **same production Compose file** EC2 uses, with the images just built |
| Smoke test | `scripts/smoke_test.py http://127.0.0.1 --expect-commit <sha>` | Checks Nginx, the `/api` proxy and CRUD, and that the running backend reports this exact commit |
| Logs on failure | `docker compose logs` | Helps troubleshooting |
| Save images | `docker save … \| gzip` → artifact (kept 1 day) | So `publish` pushes the **exact tested images**, not a rebuild |

### Job 2: `publish` (GHCR)

Runs only after `ci` succeeds, and only on `main`.

1. Downloads and loads the tested images.
2. Logs in to `ghcr.io` with the built-in **`GITHUB_TOKEN`**, sent through stdin. No personal access token is needed.
3. Pushes two tags per image: `<full-commit-sha>`, which never changes, and `latest`, which moves to the newest build.
4. **Verifies** each tag by asking the registry for its digest (`docker buildx imagetools inspect`). The job fails if a tag is missing, or if `latest` doesn't point to the same image as the SHA tag.
5. Writes a table of images, tags and digests on the run's **Summary** page, then logs out.

### Job 3: `deploy` (Continuous Deployment, gated)

Runs only after `publish` succeeds **and** when the repository variable `DEPLOY_ENABLED` is `true`. Until then it shows as **skipped**.

1. Checks that all four deployment secrets exist.
2. Writes the dedicated SSH key to a private file, and loads the server's **known host key** from a secret. `StrictHostKeyChecking yes` means the job refuses to connect if the server's identity doesn't match.
3. Copies `docker-compose.prod.yml` and `scripts/deploy.sh` to `~/faculty-portal/` on EC2.
4. Runs `deploy.sh <sha>` on EC2 with this run's token on stdin. The script logs in to GHCR, **pulls the images for this exact commit**, starts them with `up -d --wait` (fails unless both containers become *healthy*), records the previous tag for rollback, and logs out.
5. From GitHub's runner, opens `http://<EC2_HOST>/` and `/api/health` with `smoke_test.py --read-only --expect-commit <sha>`. **The job fails** if the frontend, the API or the deployed commit is wrong.
6. Prints container status and logs on failure, and always deletes the SSH key from the runner.

---

## 4. GHCR (GitHub Container Registry)

### Image names and tags

| Image | Name |
|---|---|
| Frontend (Nginx + HTML/CSS/JS) | `ghcr.io/jeslinjoyds/faculty-course-portal-frontend` |
| Backend (Gunicorn + Flask) | `ghcr.io/jeslinjoyds/faculty-course-portal-backend` |

Rules:
- The owner must be **lowercase** (`jeslinjoyds`), because Docker rejects uppercase letters in image names.
- **Tag = full 40-character commit SHA**, for example `ghcr.io/jeslinjoyds/faculty-course-portal-backend:5c4d3b59cdd6e709259f782857fa1687fe61d36b`. A SHA tag is never reused, so you always know exactly which code is running.
- `latest` points to the newest successful build from `main`. It's convenient for manual pulls, but the deploy job **always uses the SHA tag**.
- The backend reports its commit in `/api/health` (`"commit"`), and the System Health page shows it.

### Find the packages

🌐 Open https://github.com/JeslinJoyDS?tab=packages. You should see `faculty-course-portal-frontend` and `faculty-course-portal-backend`. Each package page lists its tags and digests. The labels link each package to the repository, so they also appear on the repository's main page, in the right-hand **Packages** box.

### Make the packages public (one time, after the first publish)

> Status 2026-12-04: both packages could already be pulled **without logging in** after the first publish, so they are public. Still open the settings page once to confirm.

New GHCR packages are often **private** by default. Evaluators, and EC2 without logging in, can only pull public images. The images contain only application code and fictional sample data, with no secrets, so it is safe to make them public.

🌐 For **each** of the two packages: open the package → **Package settings** (bottom right) → **Danger Zone → Change visibility → Public** → type the package name to confirm.

On the same settings page, check **Manage Actions access**: `faculty_course_portal` should be listed with the **Write** role. It's added automatically when the workflow first creates the package.

### Verify and pull manually

💻 VS Code terminal (works without logging in once the packages are public):

```
docker pull ghcr.io/jeslinjoyds/faculty-course-portal-backend:latest
docker pull ghcr.io/jeslinjoyds/faculty-course-portal-frontend:latest
docker image inspect ghcr.io/jeslinjoyds/faculty-course-portal-backend:latest --format "{{index .Config.Labels \"org.opencontainers.image.revision\"}}"
docker buildx imagetools inspect ghcr.io/jeslinjoyds/faculty-course-portal-frontend:<commit-sha>
```

The `revision` label printed by the third command must equal the commit SHA shown in GitHub.

---

## 5. EC2 deployment approaches (decision needed)

GitHub's hosted runners connect from **thousands of changing IP addresses**, which is why SSH access needs a decision. These are the options, safest first:

| # | Approach | Inbound port 22 | Needs | Notes |
|---|---|---|---|---|
| A | **AWS Systems Manager (SSM) Run Command** + GitHub OIDC | **None** | IAM role on the instance (`AmazonSSMManagedInstanceCore`), an IAM OIDC provider + role for GitHub, SSM Agent (pre-installed on Amazon Linux 2023 and Ubuntu AMIs) | Most secure: no SSH at all and no stored AWS keys. **Only possible if the internship AWS account lets you create IAM roles.** The deploy job would be changed to use `aws ssm send-command`. |
| B | **Self-hosted runner on the EC2 instance** | **None** (outbound HTTPS only) | Install the GitHub runner on EC2 | No open SSH, but GitHub warns against self-hosted runners on **public** repos: a malicious pull request could run code on your server. Needs strict fork-PR approval. Not recommended for a public repo. |
| C | **SSH restricted to known IPs** (your IP only) + manual deploy | Your IP only | Nothing extra | Safe, but the pipeline can't reach EC2. Deployment would be run by you with `deploy.sh`, which **doesn't meet** "deploy using the GitHub Actions pipeline". |
| D | **Temporary SSH opening**: the workflow adds the runner's IP to the security group, deploys, then removes it | Open only for about 1 minute, to one IP | AWS credentials in the workflow (OIDC role allowed to change one security group) | Good compromise, but has the same IAM requirement as A. |
| E | **SSH open to `0.0.0.0/0`, key-only** (job already implemented this way) | Open to the internet | Nothing extra | Simplest, and common in training labs. Risks: constant automated login attempts, exposure if an SSH vulnerability appears, and logs filling up. Mitigations: key-only login, no passwords, no root login, dedicated deploy user and key, strict host verification, `fail2ban` (optional), keep the OS updated, close the rule after the internship. **Requires your explicit approval.** |

**Recommendation:** use **A** if the internship account allows IAM roles. Otherwise **E**, with the mitigations above, after your approval. The current `deploy` job implements SSH (E, and also D if added later). Choosing A only replaces the SSH steps.

### What Docker group access means

The deploy user needs to run `docker` without `sudo`, which normally means adding it to the `docker` group. **Membership in the `docker` group is effectively root access** on that machine: a user who can start containers can mount the host's file system. Therefore:
- use a **dedicated** `deploy` user (not `ubuntu` or `ec2-user`) and a **dedicated** SSH key used only by GitHub Actions;
- optionally limit that key to **one command** in `authorized_keys` (a forced command that only runs `deploy.sh`) — see 7.3;
- delete the key from GitHub Secrets and from `authorized_keys` when the internship ends.

---

## 6. Enabling deployment (next phase — do NOT do yet)

### 6.1 EC2 prerequisites

| Requirement | Value |
|---|---|
| Instance | The internship-provided instance (no new paid resources) |
| OS | Ubuntu 22.04/24.04 or Amazon Linux 2023 |
| Size | t2.micro / t3.micro is enough (about 100 MB RAM for both containers) |
| Disk | ≥ 8 GB |
| Software | Docker Engine + **Docker Compose v2.17 or newer** (needed for `up --wait`) |
| Security group inbound | **80/tcp from 0.0.0.0/0** (website); **22/tcp per the approach chosen in section 5**; **never 5000** |
| Public IP | Note it; it changes if the instance is stopped and started (unless an Elastic IP is used, which may cost money) |

### 6.2 Install Docker (🖥️ EC2 terminal)

Ubuntu:
```
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker
docker compose version
```

Amazon Linux 2023:
```
sudo dnf install -y docker
sudo systemctl enable --now docker
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version
```

Check that port 80 is free: `sudo ss -tlnp | grep ':80 '` should print nothing.

### 6.3 Dedicated deploy user and key

💻 VS Code terminal (PowerShell): create a **new** key pair used only for deployment. Press Enter for no passphrase; GitHub Actions can't type one.
```
ssh-keygen -t ed25519 -C "github-actions-deploy" -f "$env:USERPROFILE\.ssh\faculty_portal_deploy"
```
This creates `faculty_portal_deploy` (the **private** key, which goes only to GitHub Secrets) and `faculty_portal_deploy.pub` (the public key, which goes to EC2). **Never commit or paste the private key into chat.**

🖥️ EC2 terminal (log in with your normal key):
```
sudo useradd -m -s /bin/bash deploy
sudo usermod -aG docker deploy
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo nano /home/deploy/.ssh/authorized_keys      # paste the ONE line from faculty_portal_deploy.pub
sudo chown deploy:deploy /home/deploy/.ssh/authorized_keys
sudo chmod 600 /home/deploy/.ssh/authorized_keys
```

Confirm SSH allows keys only (the default on AWS images): `sudo sshd -T | grep -E 'passwordauthentication|permitrootlogin'` should show `passwordauthentication no`.

### 6.4 Record the server's host key (for strict verification)

💻 VS Code terminal, from your PC (replace the IP):
```
ssh-keyscan -t ed25519 <EC2-PUBLIC-IP>
```
Compare the fingerprint with the one on the instance (🖥️ `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`, or ☁️ EC2 → instance → Actions → Monitor → **Get system log**). Only if they match, use the `ssh-keyscan` output line as the `EC2_KNOWN_HOSTS` secret.

### 6.5 GitHub Secrets and variables (🌐 Settings → Secrets and variables → Actions)

| Type | Name | Value |
|---|---|---|
| Secret | `EC2_HOST` | EC2 public IP or DNS name |
| Secret | `EC2_USER` | `deploy` |
| Secret | `EC2_SSH_KEY` | Entire contents of the **private** key file `faculty_portal_deploy`, including the BEGIN/END lines |
| Secret | `EC2_KNOWN_HOSTS` | The verified `ssh-keyscan` line(s) |
| Variable | `DEPLOY_ENABLED` | `true`, set **only when you approve deployment** |

Secret values can't be read back, even by you, and GitHub masks them in logs. `GITHUB_TOKEN` is created automatically for every run, so you don't add it.

Optional extra safety: 🌐 **Settings → Environments → New environment → `production`** → *Required reviewers*: yourself. Every deployment then waits for your click.

### 6.6 Trigger the first deployment

🌐 Actions → **CI/CD** → **Run workflow** (branch `main`), or push any commit. Watch the three jobs turn green.

---

## 7. Production Docker Compose on EC2

### 7.1 Files on the server (`/home/deploy/faculty-portal/`)

| File | Purpose |
|---|---|
| `docker-compose.prod.yml` | Defines both containers, pulled from GHCR; only port 80 published |
| `deploy.sh` | Pull, start, wait for healthy, record tags |
| `current_tag`, `previous_tag` | Which commit is running, and which ran before it |

### 7.2 Useful commands (🖥️ EC2 terminal, as `deploy`)

```
cd ~/faculty-portal
export IMAGE_TAG=$(cat current_tag)
docker compose -p faculty-portal -f docker-compose.prod.yml ps          # status (should be "healthy")
docker compose -p faculty-portal -f docker-compose.prod.yml logs -f      # live logs (Ctrl+C to stop)
docker compose -p faculty-portal -f docker-compose.prod.yml restart      # restart (data resets to the samples)
curl -s http://localhost/api/health                    # health from the server itself
```

### 7.3 Optional hardening: restrict the deploy key to the deploy script

Prefix the key line in `/home/deploy/.ssh/authorized_keys` with options, so the key can't open a shell:
```
restrict,command="/home/deploy/faculty-portal/ssh-gate.sh" ssh-ed25519 AAAA... github-actions-deploy
```
This needs a small gate script that only allows the pipeline's exact commands. It isn't enabled by default, because it makes manual troubleshooting harder; ask if you want it.

---

## 8. Deployment verification

| Check | How | Expected |
|---|---|---|
| Pipeline | 🌐 Actions → latest run | `ci`, `publish`, `deploy` all ✅ |
| Images | 🌐 Packages | Both packages show the run's SHA tag |
| Frontend | Browser: `http://<EC2-IP>/` | Dashboard loads with counts and "Healthy" |
| Backend API | Browser: `http://<EC2-IP>/api/health` | JSON with `"status": "healthy"` and `"commit": "<sha>"` |
| Integration | Add a course in the UI | Appears and the counts update |
| Backend not exposed | 💻 `curl -m 5 http://<EC2-IP>:5000/api/health` | **Times out** (port closed) |
| Full check | 💻 `python scripts/smoke_test.py http://<EC2-IP> --read-only` | All checks pass |

---

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ci` fails at "Run automated backend tests" | A code change broke an API rule | Open the step log, fix the code or test, push again |
| `ci` fails at "Start both containers" | A container didn't become healthy | Read "Show container logs on failure" |
| `publish` fails with `denied: permission_denied` | Package exists but the repo has no write access to it | Package settings → Manage Actions access → add `faculty_course_portal` with **Write** |
| `publish` fails with `invalid reference format` | Uppercase letters in the image name | Names must stay lowercase (`jeslinjoyds`) |
| `deploy` is **skipped** | `DEPLOY_ENABLED` not set to `true` (expected until approval) | Set the variable when ready |
| `deploy`: `Missing secret: …` | A secret is not configured | Add it (section 6.5) |
| `deploy`: `Host key verification failed` | `EC2_KNOWN_HOSTS` is wrong, or the server changed | Re-check the fingerprint (6.4) and update the secret |
| `deploy`: `Connection timed out` | Port 22 blocked for GitHub runners, or the IP changed | Check the security group and approach (section 5); update `EC2_HOST` |
| `deploy`: `Permission denied (publickey)` | Wrong user or key | Check `EC2_USER=deploy`, `authorized_keys` content and permissions (600) |
| `deploy`: `permission denied … docker.sock` | `deploy` not in the `docker` group | `sudo usermod -aG docker deploy`, then reconnect |
| `deploy`: `unknown flag: --wait` | Docker Compose older than 2.17 | Install the current `docker-compose-plugin` |
| `deploy`: `bind: address already in use` (port 80) | Another web server is running on EC2 | `sudo ss -tlnp \| grep :80`; stop it (e.g. `sudo systemctl disable --now apache2`) |
| Verify step fails: commit mismatch | Old containers still running | `docker compose ps` on EC2; re-run the workflow |
| Browser shows "Backend API: Unavailable" | Backend container stopped or unhealthy | `docker compose logs backend`; `restart` |
| Site unreachable | Instance stopped, IP changed, or port 80 not allowed | Check the instance state, the public IP and the security group |

---

## 10. Rollback procedure

Every deployed version stays in GHCR under its own SHA tag, so going back is quick.

**Option 1: re-run an older pipeline (🌐, recommended)**
Actions → open the last **good** run → **Re-run all jobs**. That run deploys its own SHA tag.

**Option 2: on the server (🖥️ EC2 terminal, as `deploy`)**
```
cd ~/faculty-portal
cat current_tag previous_tag                 # see current and previous versions
bash deploy.sh "$(cat previous_tag)"         # roll back (images must be public, or log in first)
curl -s http://localhost/api/health          # "commit" must now show the previous SHA
```

**Option 3: fix forward.** Revert the bad commit (💻 `git revert <sha>` then `git push`). The pipeline then tests and deploys the reverted code.

Note: rolling back restarts the backend, so in-memory data returns to the sample data.
