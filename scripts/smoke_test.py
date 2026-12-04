"""
End-to-end smoke test for a running deployment (local Docker or EC2).

It talks to the FRONTEND address only, exactly like a browser does, so it
checks Nginx, the /api reverse proxy and the Flask backend together.
Every item it creates is deleted again at the end.

Usage (standard library only, no installs needed):
    python scripts/smoke_test.py http://127.0.0.1:8081
    python scripts/smoke_test.py http://<EC2-PUBLIC-IP> --expect-commit <sha> --read-only

--read-only skips the create/edit/delete checks (used for production, so the
verification does not add entries to the live activity list).

Exit code 0 = all checks passed, 1 = at least one check failed.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

results = []


def request(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            raw = res.read()
            status, headers = res.status, res.headers
    except urllib.error.HTTPError as err:
        raw, status, headers = err.read(), err.code, err.headers
    ms = (time.perf_counter() - started) * 1000
    content_type = headers.get("Content-Type", "")
    payload = json.loads(raw) if "json" in content_type and raw else raw.decode(errors="replace")
    return status, payload, ms


def check(name, condition, info=""):
    results.append(bool(condition))
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f"  ({info})" if info else ""))


def wait_for_health(base, attempts, delay):
    for attempt in range(1, attempts + 1):
        try:
            status, body, _ = request(base, "GET", "/api/health")
            if status == 200 and isinstance(body, dict) and body.get("status") == "healthy":
                return True
        except Exception as err:  # noqa: BLE001 - connection refused, timeouts, ...
            print(f"  waiting for application (attempt {attempt}/{attempts}): {err}")
        time.sleep(delay)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url", help="Frontend base URL, e.g. http://localhost:8081")
    parser.add_argument("--expect-commit", help="Fail unless /api/health reports this commit")
    parser.add_argument("--wait", type=int, default=10, help="Health-check attempts before giving up")
    parser.add_argument("--read-only", action="store_true", help="Skip create/edit/delete checks")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    print(f"Smoke test against {base}\n")

    if not wait_for_health(base, args.wait, 3):
        check("Application becomes healthy", False, "no healthy response from /api/health")
        return 1

    # Frontend served by Nginx
    status, html, ms = request(base, "GET", "/")
    check("Frontend page loads (GET /)", status == 200 and "Faculty Course Management Portal" in html,
          f"HTTP {status}, {ms:.0f} ms")
    for asset in ("/style.css", "/script.js"):
        status, _, _ = request(base, "GET", asset)
        check(f"Static file {asset}", status == 200, f"HTTP {status}")

    # Backend through the Nginx reverse proxy
    status, health, ms = request(base, "GET", "/api/health")
    check("Backend health via Nginx proxy", status == 200 and health.get("status") == "healthy",
          f"HTTP {status}, {ms:.0f} ms, version {health.get('version')}, commit {health.get('commit')}, "
          f"uptime {health.get('uptime_seconds')} s")
    if args.expect_commit:
        check("Deployed commit matches", health.get("commit") == args.expect_commit,
              f"expected {args.expect_commit}, got {health.get('commit')}")

    status, stats, _ = request(base, "GET", "/api/stats")
    check("Dashboard statistics", status == 200 and {"courses", "assignments", "resources"} <= stats.keys(),
          f"{stats}")
    before = stats

    for path in ("/api/courses", "/api/assignments", "/api/resources", "/api/activities"):
        status, body, _ = request(base, "GET", path)
        check(f"GET {path}", status == 200 and isinstance(body, list), f"HTTP {status}, {len(body)} item(s)")

    check("Deadline timezone consistent (stats = health)",
          stats.get("today") == health.get("today") and stats.get("timezone") == health.get("timezone"),
          f"{health.get('timezone')}, today {health.get('today')}")

    if args.read_only:
        passed = sum(results)
        print(f"\n{passed}/{len(results)} checks passed (read-only mode)")
        return 0 if all(results) else 1

    # CRUD round trip (cleaned up afterwards)
    code = "SMK" + str(int(time.time()) % 10000)
    status, course, _ = request(base, "POST", "/api/courses",
                                {"code": code, "name": "Smoke Test Course", "description": "Temporary"})
    check("Create course", status == 201, f"HTTP {status}")
    course_id = course.get("id") if isinstance(course, dict) else None

    status, _, _ = request(base, "PUT", f"/api/courses/{course_id}",
                           {"code": code, "name": "Smoke Test Course (edited)"})
    check("Edit course", status == 200, f"HTTP {status}")

    status, assignment, _ = request(base, "POST", "/api/assignments",
                                    {"course": code, "title": "Smoke Assignment",
                                     "due_date": "2000-01-01", "status": "Published"})
    check("Create assignment", status == 201, f"HTTP {status}")
    check("Overdue flag and days_until_due computed",
          isinstance(assignment, dict) and assignment.get("is_overdue") is True
          and assignment.get("days_until_due", 0) < 0)

    status, resource, _ = request(base, "POST", "/api/resources",
                                  {"course": code, "title": "Smoke Resource", "url": "https://example.com"})
    check("Create resource", status == 201, f"HTTP {status}")

    status, filtered, _ = request(base, "GET", f"/api/resources?course={code}")
    check("Filter resources by course", status == 200 and len(filtered) == 1, f"{len(filtered)} item(s)")

    status, body, _ = request(base, "DELETE", f"/api/courses/{course_id}")
    check("Delete of course in use is refused (409)", status == 409, f"HTTP {status}")

    status, body, _ = request(base, "POST", "/api/assignments", {"course": code, "title": "x", "due_date": "bad"})
    check("Invalid input rejected (400)", status == 400 and "details" in body, f"HTTP {status}")

    status, _, _ = request(base, "GET", "/api/unknown-endpoint")
    check("Unknown API route returns 404", status == 404, f"HTTP {status}")

    # Clean up
    ok = True
    for path in (f"/api/assignments/{assignment.get('id')}", f"/api/resources/{resource.get('id')}",
                 f"/api/courses/{course_id}"):
        status, _, _ = request(base, "DELETE", path)
        ok = ok and status == 200
    check("Delete assignment, resource and course", ok)

    status, after, _ = request(base, "GET", "/api/stats")
    check("Statistics back to original counts",
          all(after[k] == before[k] for k in ("courses", "assignments", "resources")), f"{after}")

    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
