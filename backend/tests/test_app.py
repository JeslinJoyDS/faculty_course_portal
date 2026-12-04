"""Automated API tests for the Faculty Course Management Portal backend.

Run from the backend folder:
    python -m pytest -v
"""

from datetime import date, datetime, timedelta, timezone
import os
import sys
import threading
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as backend  # noqa: E402


@pytest.fixture
def client():
    backend.reset_data()
    backend.app.config["TESTING"] = True
    with backend.app.test_client() as test_client:
        yield test_client


def future(days=10):
    return (backend.app_today() + timedelta(days=days)).isoformat()


def past(days=10):
    return (backend.app_today() - timedelta(days=days)).isoformat()


VALID_COURSE = {"code": "DEV", "name": "DevOps Fundamentals", "description": "CI/CD and containers."}


def valid_assignment(**overrides):
    data = {"course": "PY", "title": "Loops Worksheet", "description": "Practice loops.",
            "due_date": future(), "status": "Published"}
    data.update(overrides)
    return data


def valid_resource(**overrides):
    data = {"course": "PY", "title": "Python Docs", "url": "https://docs.python.org/3/",
            "description": "Official documentation."}
    data.update(overrides)
    return data


# ---------- General ----------

def test_home(client):
    res = client.get("/")
    assert res.status_code == 200
    assert res.get_json()["application"] == "Faculty Course Management Portal"


def test_health(client):
    res = client.get("/api/health")
    body = res.get_json()
    assert res.status_code == 200
    assert body["status"] == "healthy"
    for key in ("version", "commit", "environment", "started_at", "uptime_seconds", "timestamp"):
        assert key in body
    assert isinstance(body["uptime_seconds"], int) and body["uptime_seconds"] >= 0
    assert body["records"] == {"courses": 4, "assignments": 4, "resources": 4}


def test_unknown_route_returns_json_404(client):
    res = client.get("/api/does-not-exist")
    assert res.status_code == 404
    assert "error" in res.get_json()


def test_wrong_method_returns_json_405(client):
    res = client.patch("/api/courses")
    assert res.status_code == 405
    assert "error" in res.get_json()


def test_stats_reflect_data(client):
    body = client.get("/api/stats").get_json()
    assert body["courses"] == 4
    assert body["assignments"] == 4
    assert body["resources"] == 4
    assert sum(body["assignments_by_status"].values()) == 4
    # Sample data contains exactly one published assignment past its deadline.
    assert body["overdue_assignments"] == 1


def test_activities_record_changes(client):
    client.post("/api/courses", json=VALID_COURSE)
    activities = client.get("/api/activities").get_json()
    assert activities[0]["action"] == "created"
    assert activities[0]["entity"] == "course"
    assert "DEV" in activities[0]["title"]
    assert len(activities) <= 10


# ---------- Courses ----------

def test_list_courses(client):
    res = client.get("/api/courses")
    assert res.status_code == 200
    assert len(res.get_json()) == 4


def test_create_course(client):
    res = client.post("/api/courses", json={**VALID_COURSE, "code": "dev"})
    assert res.status_code == 201
    body = res.get_json()
    assert body["code"] == "DEV"          # stored uppercase
    assert body["id"] == 5
    assert client.get("/api/stats").get_json()["courses"] == 5


def test_get_single_course_and_404(client):
    assert client.get("/api/courses/1").status_code == 200
    assert client.get("/api/courses/999").status_code == 404


def test_create_course_missing_fields(client):
    res = client.post("/api/courses", json={})
    assert res.status_code == 400
    details = res.get_json()["details"]
    assert "code" in details and "name" in details


def test_create_course_invalid_code_and_short_name(client):
    res = client.post("/api/courses", json={"code": "C S!", "name": "ab"})
    assert res.status_code == 400
    details = res.get_json()["details"]
    assert "code" in details and "name" in details


def test_create_course_duplicate_code(client):
    res = client.post("/api/courses", json={**VALID_COURSE, "code": "py"})
    assert res.status_code == 409


def test_create_course_requires_json(client):
    res = client.post("/api/courses", data="code=DEV", content_type="text/plain")
    assert res.status_code == 415


def test_create_course_rejects_non_object_json(client):
    res = client.post("/api/courses", json=["not", "an", "object"])
    assert res.status_code == 400


def test_create_course_rejects_non_text_values(client):
    res = client.post("/api/courses", json={"code": 123, "name": ["x"]})
    assert res.status_code == 400


def test_update_course(client):
    res = client.put("/api/courses/3", json={"code": "PY", "name": "Python Basics", "description": ""})
    assert res.status_code == 200
    assert res.get_json()["name"] == "Python Basics"


def test_update_course_code_cascades_to_linked_items(client):
    res = client.put("/api/courses/3", json={"code": "PYT", "name": "Introduction to Python"})
    assert res.status_code == 200
    assignments = client.get("/api/assignments").get_json()
    resources = client.get("/api/resources").get_json()
    assert not any(a["course"] == "PY" for a in assignments)
    assert any(a["course"] == "PYT" for a in assignments)
    assert any(r["course"] == "PYT" for r in resources)


def test_update_course_to_existing_code_conflicts(client):
    res = client.put("/api/courses/3", json={"code": "MSE", "name": "Introduction to Python"})
    assert res.status_code == 409


def test_update_missing_course(client):
    res = client.put("/api/courses/999", json=VALID_COURSE)
    assert res.status_code == 404


def test_delete_course_in_use_is_blocked(client):
    res = client.delete("/api/courses/1")
    assert res.status_code == 409
    assert res.get_json()["details"] == {"assignments": 1, "resources": 1}


def test_delete_unused_course(client):
    new_id = client.post("/api/courses", json=VALID_COURSE).get_json()["id"]
    res = client.delete(f"/api/courses/{new_id}")
    assert res.status_code == 200
    assert client.get(f"/api/courses/{new_id}").status_code == 404
    assert client.delete(f"/api/courses/{new_id}").status_code == 404


# ---------- Assignments ----------

def test_list_assignments_have_status_deadline_and_overdue(client):
    items = client.get("/api/assignments").get_json()
    assert len(items) == 4
    for item in items:
        assert item["status"] in ("Draft", "Published", "Closed")
        date.fromisoformat(item["due_date"])
        assert isinstance(item["is_overdue"], bool)


def test_create_assignment(client):
    res = client.post("/api/assignments", json=valid_assignment(course="py"))
    assert res.status_code == 201
    body = res.get_json()
    assert body["course"] == "PY"
    assert body["is_overdue"] is False


def test_overdue_only_for_published_past_deadline(client):
    published = client.post("/api/assignments", json=valid_assignment(due_date=past())).get_json()
    draft = client.post("/api/assignments", json=valid_assignment(due_date=past(), status="Draft")).get_json()
    closed = client.post("/api/assignments", json=valid_assignment(due_date=past(), status="Closed")).get_json()
    assert published["is_overdue"] is True
    assert draft["is_overdue"] is False
    assert closed["is_overdue"] is False


@pytest.mark.parametrize("overrides, field", [
    ({"course": "NOPE"}, "course"),
    ({"title": ""}, "title"),
    ({"title": "ab"}, "title"),
    ({"due_date": "31-12-2026"}, "due_date"),
    ({"due_date": "2026-02-30"}, "due_date"),
    ({"due_date": ""}, "due_date"),
    ({"status": "Finished"}, "status"),
    ({"description": "x" * 501}, "description"),
])
def test_create_assignment_validation(client, overrides, field):
    res = client.post("/api/assignments", json=valid_assignment(**overrides))
    assert res.status_code == 400
    assert field in res.get_json()["details"]


def test_update_assignment(client):
    res = client.put("/api/assignments/1", json=valid_assignment(course="MSE", status="Closed"))
    assert res.status_code == 200
    assert res.get_json()["status"] == "Closed"
    assert client.get("/api/assignments/1").get_json()["status"] == "Closed"


def test_update_assignment_invalid_and_missing(client):
    assert client.put("/api/assignments/1", json=valid_assignment(status="bad")).status_code == 400
    assert client.put("/api/assignments/999", json=valid_assignment()).status_code == 404


def test_delete_assignment(client):
    assert client.delete("/api/assignments/1").status_code == 200
    assert client.get("/api/assignments/1").status_code == 404
    assert client.delete("/api/assignments/1").status_code == 404


# ---------- Resources ----------

def test_create_resource(client):
    res = client.post("/api/resources", json=valid_resource())
    assert res.status_code == 201
    assert res.get_json()["url"] == "https://docs.python.org/3/"


def test_filter_resources_by_course(client):
    client.post("/api/resources", json=valid_resource())
    items = client.get("/api/resources?course=py").get_json()
    assert len(items) == 2
    assert all(item["course"] == "PY" for item in items)


@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://example.com", "example.com", "http://", ""])
def test_create_resource_rejects_bad_urls(client, url):
    res = client.post("/api/resources", json=valid_resource(url=url))
    assert res.status_code == 400
    assert "url" in res.get_json()["details"]


def test_create_resource_unknown_course(client):
    res = client.post("/api/resources", json=valid_resource(course="XYZ"))
    assert res.status_code == 400
    assert "course" in res.get_json()["details"]


def test_update_resource(client):
    res = client.put("/api/resources/1", json=valid_resource(course="MSE", title="Updated Notes"))
    assert res.status_code == 200
    assert res.get_json()["title"] == "Updated Notes"
    assert client.put("/api/resources/999", json=valid_resource()).status_code == 404


def test_delete_resource(client):
    assert client.delete("/api/resources/1").status_code == 200
    assert client.get("/api/resources/1").status_code == 404
    assert client.get("/api/stats").get_json()["resources"] == 3


# ---------- Timezone (deadlines) ----------

# 2026-12-04 20:00 UTC is already 2026-12-05 01:30 in India (UTC+5:30).
LATE_EVENING_UTC = datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc)


@pytest.fixture
def frozen_clock(monkeypatch):
    """Freeze the backend clock and let a test choose the timezone."""
    monkeypatch.setattr(backend, "_now", lambda: LATE_EVENING_UTC)

    def use_timezone(name):
        monkeypatch.setattr(backend, "APP_TZ", ZoneInfo(name))

    return use_timezone


def test_default_timezone_is_asia_kolkata():
    assert backend.DEFAULT_TIMEZONE == "Asia/Kolkata"
    assert str(backend.load_timezone("")) == "Asia/Kolkata"
    assert str(backend.load_timezone(None)) == "Asia/Kolkata"


def test_configured_timezone_is_used():
    assert str(backend.load_timezone("Europe/London")) == "Europe/London"


def test_unknown_timezone_falls_back_to_default():
    assert str(backend.load_timezone("Mars/Olympus_Mons")) == "Asia/Kolkata"


def test_today_follows_application_timezone(frozen_clock):
    frozen_clock("Asia/Kolkata")
    assert backend.app_today() == date(2026, 12, 5)
    frozen_clock("UTC")
    assert backend.app_today() == date(2026, 12, 4)


def test_overdue_uses_application_timezone_not_utc(client, frozen_clock):
    """Due 2026-12-04, checked at 01:30 IST on 2026-12-05 (still 4 Dec in UTC)."""
    frozen_clock("Asia/Kolkata")
    created = client.post("/api/assignments",
                          json=valid_assignment(due_date="2026-12-04", status="Published")).get_json()
    assert created["is_overdue"] is True
    assert created["days_until_due"] == -1

    frozen_clock("UTC")
    same = client.get(f"/api/assignments/{created['id']}").get_json()
    assert same["is_overdue"] is False
    assert same["days_until_due"] == 0


def test_assignment_due_today_is_not_overdue(client, frozen_clock):
    frozen_clock("Asia/Kolkata")
    item = client.post("/api/assignments",
                       json=valid_assignment(due_date="2026-12-05", status="Published")).get_json()
    assert item["is_overdue"] is False
    assert item["days_until_due"] == 0


def test_days_until_due_for_future_deadline(client, frozen_clock):
    frozen_clock("Asia/Kolkata")
    item = client.post("/api/assignments",
                       json=valid_assignment(due_date="2026-12-15")).get_json()
    assert item["days_until_due"] == 10


def test_stats_and_health_report_same_today_and_timezone(client, frozen_clock):
    frozen_clock("Asia/Kolkata")
    stats = client.get("/api/stats").get_json()
    health = client.get("/api/health").get_json()
    assert stats["today"] == health["today"] == "2026-12-05"
    assert stats["timezone"] == health["timezone"] == "Asia/Kolkata"


def test_stats_overdue_count_matches_assignment_flags(client, frozen_clock):
    frozen_clock("Asia/Kolkata")
    client.post("/api/assignments", json=valid_assignment(due_date="2026-12-04", status="Published"))
    flagged = sum(a["is_overdue"] for a in client.get("/api/assignments").get_json())
    assert client.get("/api/stats").get_json()["overdue_assignments"] == flagged


# ---------- Concurrency ----------

def test_concurrent_creates_get_unique_ids(client):
    """Many threads creating at once must not lose items or reuse IDs."""
    errors = []

    def worker(n):
        with backend.app.test_client() as c:
            res = c.post("/api/resources", json=valid_resource(title=f"Concurrent {n}"))
            if res.status_code != 201:
                errors.append(res.status_code)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(40)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    items = client.get("/api/resources").get_json()
    ids = [item["id"] for item in items]
    assert not errors
    assert len(items) == 44
    assert len(ids) == len(set(ids))
