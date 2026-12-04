"""
Faculty Course Management Portal - Backend API

A small Flask REST API that keeps courses, assignments and academic
resources in memory (no database).

IMPORTANT: all data lives in this process's memory. Any change made through
the API is lost when the backend restarts or is redeployed, and the sample
data below is loaded again.

Run in production with ONE Gunicorn worker (and several threads) so that
every request sees the same in-memory data. See backend/Dockerfile.
"""

from collections import deque
from datetime import date, datetime, timedelta, timezone
from itertools import count
import os
import re
import threading
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException


# ----------------------------------
# Application setup
# ----------------------------------

app = Flask(__name__)

# Keep JSON output in the order fields are defined.
app.json.sort_keys = False

# CORS is only needed for the optional "two local servers" development mode
# (frontend on :8080, Flask on :5000). In Docker, Nginx serves the frontend
# and the API from the same origin, so CORS is not used.
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                "http://localhost:8080",
                "http://127.0.0.1:8080"
            ]
        }
    }
)

APP_NAME = "Faculty Course Management Portal"
APP_VERSION = os.getenv("APP_VERSION", "1.1.0")
GIT_SHA = os.getenv("GIT_SHA", "local")
APP_ENV = os.getenv("APP_ENV", "development")

DEFAULT_TIMEZONE = "Asia/Kolkata"


def load_timezone(name):
    """Return a ZoneInfo for `name`, falling back to the default timezone
    when the name is empty or unknown (the problem is logged, not fatal)."""

    try:
        return ZoneInfo((name or DEFAULT_TIMEZONE).strip())
    except (ZoneInfoNotFoundError, ValueError):
        app.logger.warning("Unknown APP_TIMEZONE %r; using %s", name, DEFAULT_TIMEZONE)
        return ZoneInfo(DEFAULT_TIMEZONE)


# All deadline calculations use this timezone (configurable with APP_TIMEZONE).
# The backend is the single source of truth for "today", so the frontend shows
# exactly the same overdue / days-remaining values as the API.
APP_TZ = load_timezone(os.getenv("APP_TIMEZONE", DEFAULT_TIMEZONE))


def _now():
    """Current time in UTC (a separate function so tests can control it)."""
    return datetime.now(timezone.utc)


def app_today():
    """Today's date in the application timezone."""
    return _now().astimezone(APP_TZ).date()


# Recorded once when the process starts; used for uptime.
STARTED_AT = datetime.now(timezone.utc)
_START_MONOTONIC = time.monotonic()

ASSIGNMENT_STATUSES = ("Draft", "Published", "Closed")
MAX_ACTIVITIES = 20

# One lock protects all in-memory data. Gunicorn runs with several threads,
# so two requests could otherwise change the same list at the same time.
data_lock = threading.RLock()

courses = []
assignments = []
resources = []
activities = deque(maxlen=MAX_ACTIVITIES)
_id_counters = {}


# ----------------------------------
# Sample data (fictional)
# ----------------------------------

def _sample_data():
    """Return fictional sample data. Deadlines are relative to today so the
    demo always shows upcoming and overdue assignments."""

    today = app_today()

    def due(days):
        return (today + timedelta(days=days)).isoformat()

    sample_courses = [
        {"code": "MSE", "name": "Management for Software Engineering",
         "description": "Software engineering principles, process models and project management."},
        {"code": "WAD", "name": "Web Analytics and Development",
         "description": "Web development technologies, website analytics and interactive applications."},
        {"code": "PY", "name": "Introduction to Python",
         "description": "Python programming fundamentals, functions and data structures."},
        {"code": "C", "name": "Advanced C Programming",
         "description": "Pointers, structures, dynamic memory allocation and advanced programming."},
    ]

    sample_assignments = [
        {"course": "MSE", "title": "Software Engineering Case Study",
         "description": "Analyse a software application and its development process.",
         "due_date": due(14), "status": "Published"},
        {"course": "WAD", "title": "Review Article",
         "description": "Prepare a review article on a selected web technology topic.",
         "due_date": due(-3), "status": "Published"},
        {"course": "PY", "title": "Python Programming Exercise",
         "description": "Implement basic Python programs using functions and loops.",
         "due_date": due(7), "status": "Draft"},
        {"course": "C", "title": "Pointers and Structures",
         "description": "Implement programs using pointers and structures.",
         "due_date": due(-10), "status": "Closed"},
    ]

    sample_resources = [
        {"course": "MSE", "title": "Software Engineering Notes",
         "description": "Introduction to software engineering and process models.",
         "url": "https://en.wikipedia.org/wiki/Software_engineering"},
        {"course": "WAD", "title": "MDN Web Docs",
         "description": "HTML, CSS and JavaScript reference and tutorials.",
         "url": "https://developer.mozilla.org/"},
        {"course": "PY", "title": "Official Python Tutorial",
         "description": "Python syntax, functions and programming examples.",
         "url": "https://docs.python.org/3/tutorial/"},
        {"course": "C", "title": "C Language Reference",
         "description": "Reference for the C language and standard library.",
         "url": "https://en.cppreference.com/w/c"},
    ]

    return sample_courses, sample_assignments, sample_resources


def reset_data():
    """Load the sample data. Called at startup (and by the tests)."""

    with data_lock:
        courses.clear()
        assignments.clear()
        resources.clear()
        activities.clear()
        _id_counters.clear()
        for name in ("course", "assignment", "resource", "activity"):
            _id_counters[name] = count(1)

        sample_courses, sample_assignments, sample_resources = _sample_data()

        for item in sample_courses:
            courses.append({"id": _next_id("course"), **item})
        for item in sample_assignments:
            assignments.append({"id": _next_id("assignment"), **item})
        for item in sample_resources:
            resources.append({"id": _next_id("resource"), **item})

        _log_activity("loaded", "system", "Sample academic data")


def _next_id(name):
    return next(_id_counters[name])


def _now_iso():
    return _now().isoformat(timespec="seconds")


def _log_activity(action, entity, title):
    activities.appendleft({
        "id": _next_id("activity"),
        "action": action,          # created / updated / deleted / loaded
        "entity": entity,          # course / assignment / resource / system
        "title": title,
        "timestamp": _now_iso()
    })


# ----------------------------------
# Helpers
# ----------------------------------

class ValidationError(Exception):
    """Raised when request data is invalid. Becomes a 400 response."""

    def __init__(self, details):
        super().__init__("Validation failed")
        self.details = details


def error_response(status_code, message, details=None):
    body = {"error": message}
    if details:
        body["details"] = details
    return jsonify(body), status_code


def get_json_body():
    """Return the request's JSON object or raise an HTTP-style error."""

    if not request.is_json:
        raise ApiError(415, "Request body must be JSON (Content-Type: application/json).")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "Request body must be a valid JSON object.")
    return data


class ApiError(Exception):
    def __init__(self, status_code, message, details=None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.details = details


def _text(data, field, errors, *, label, min_len=0, max_len=None, required=True):
    value = data.get(field, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        errors[field] = f"{label} must be text."
        return None
    value = value.strip()
    if not value:
        if required:
            errors[field] = f"{label} is required."
        return value
    if len(value) < min_len:
        errors[field] = f"{label} must be at least {min_len} characters."
    elif max_len is not None and len(value) > max_len:
        errors[field] = f"{label} must be at most {max_len} characters."
    return value


def _find(collection, item_id):
    for item in collection:
        if item["id"] == item_id:
            return item
    return None


def _course_codes():
    return {course["code"] for course in courses}


def _validate_course_ref(data, errors):
    code = _text(data, "course", errors, label="Course")
    if code:
        code = code.upper()
        if code not in _course_codes():
            errors["course"] = f"Course '{code}' does not exist."
    return code


def _is_overdue(assignment, today=None):
    """Overdue = Published and the deadline date has passed in APP_TZ.
    An assignment due today is not overdue until the day ends."""
    today = today or app_today()
    return (
        assignment["status"] == "Published"
        and date.fromisoformat(assignment["due_date"]) < today
    )


def _assignment_view(assignment, today=None):
    """Assignment as returned by the API, with values computed in APP_TZ:
    is_overdue and days_until_due (negative = days since the deadline)."""
    today = today or app_today()
    days_until_due = (date.fromisoformat(assignment["due_date"]) - today).days
    return {
        **assignment,
        "is_overdue": _is_overdue(assignment, today),
        "days_until_due": days_until_due
    }


# ----------------------------------
# Validators
# ----------------------------------

COURSE_CODE_PATTERN = re.compile(r"^[A-Za-z0-9]{1,10}$")
URL_PATTERN = re.compile(r"^https?://[^\s/$.?#][^\s]*$", re.IGNORECASE)
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_course(data, current_id=None):
    errors = {}

    code = _text(data, "code", errors, label="Course code", max_len=10)
    if code:
        if not COURSE_CODE_PATTERN.match(code):
            errors["code"] = "Course code may contain only letters and digits (max 10)."
        else:
            code = code.upper()
            for course in courses:
                if course["code"] == code and course["id"] != current_id:
                    raise ApiError(409, f"Course code '{code}' already exists.",
                                   {"code": "Course code must be unique."})

    name = _text(data, "name", errors, label="Course name", min_len=3, max_len=100)
    description = _text(data, "description", errors, label="Description",
                        max_len=300, required=False)

    if errors:
        raise ValidationError(errors)
    return {"code": code, "name": name, "description": description}


def validate_assignment(data):
    errors = {}

    course = _validate_course_ref(data, errors)
    title = _text(data, "title", errors, label="Title", min_len=3, max_len=100)
    description = _text(data, "description", errors, label="Description",
                        max_len=500, required=False)

    due_date = _text(data, "due_date", errors, label="Due date")
    if due_date:
        try:
            if not DATE_PATTERN.match(due_date):
                raise ValueError
            due_date = date.fromisoformat(due_date).isoformat()
        except ValueError:
            errors["due_date"] = "Due date must be a valid date in YYYY-MM-DD format."

    status = _text(data, "status", errors, label="Status")
    if status and status not in ASSIGNMENT_STATUSES:
        errors["status"] = "Status must be one of: " + ", ".join(ASSIGNMENT_STATUSES) + "."

    if errors:
        raise ValidationError(errors)
    return {"course": course, "title": title, "description": description,
            "due_date": due_date, "status": status}


def validate_resource(data):
    errors = {}

    course = _validate_course_ref(data, errors)
    title = _text(data, "title", errors, label="Title", min_len=3, max_len=100)
    url = _text(data, "url", errors, label="Link (URL)", max_len=500)
    if url and not URL_PATTERN.match(url):
        errors["url"] = "Link must be a valid URL starting with http:// or https://."
    description = _text(data, "description", errors, label="Description",
                        max_len=300, required=False)

    if errors:
        raise ValidationError(errors)
    return {"course": course, "title": title, "description": description, "url": url}


# ----------------------------------
# Error handlers (always return JSON)
# ----------------------------------

@app.errorhandler(ValidationError)
def handle_validation_error(error):
    return error_response(400, "Validation failed. Please correct the highlighted fields.",
                          error.details)


@app.errorhandler(ApiError)
def handle_api_error(error):
    return error_response(error.status_code, error.message, error.details)


@app.errorhandler(HTTPException)
def handle_http_error(error):
    messages = {
        404: "The requested resource was not found.",
        405: "This HTTP method is not allowed for this endpoint.",
    }
    return error_response(error.code, messages.get(error.code, error.description))


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    app.logger.exception("Unexpected error: %s", error)
    return error_response(500, "Internal server error.")


# ----------------------------------
# Home API
# ----------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": APP_NAME,
        "message": "Backend API is running",
        "version": APP_VERSION,
        "endpoints": [
            "/api/health",
            "/api/stats",
            "/api/activities",
            "/api/courses",
            "/api/assignments",
            "/api/resources"
        ]
    })


# ----------------------------------
# Health Check API
# ----------------------------------

@app.route("/api/health", methods=["GET"])
def health_check():
    # "healthy" means this process is up and its data store can be read.
    with data_lock:
        record_counts = {
            "courses": len(courses),
            "assignments": len(assignments),
            "resources": len(resources)
        }

    return jsonify({
        "status": "healthy",
        "service": "Faculty Portal Backend",
        "version": APP_VERSION,
        "commit": GIT_SHA,
        "environment": APP_ENV,
        "started_at": STARTED_AT.isoformat(timespec="seconds"),
        "uptime_seconds": int(time.monotonic() - _START_MONOTONIC),
        "data_store": "in-memory",
        "records": record_counts,
        "timezone": str(APP_TZ),
        "today": app_today().isoformat(),
        "timestamp": _now_iso()
    }), 200


# ----------------------------------
# Dashboard Statistics API
# ----------------------------------

@app.route("/api/stats", methods=["GET"])
def get_stats():
    today = app_today()
    with data_lock:
        by_status = {status: 0 for status in ASSIGNMENT_STATUSES}
        overdue = 0
        for assignment in assignments:
            by_status[assignment["status"]] += 1
            if _is_overdue(assignment, today):
                overdue += 1

        return jsonify({
            "courses": len(courses),
            "assignments": len(assignments),
            "resources": len(resources),
            "assignments_by_status": by_status,
            "overdue_assignments": overdue,
            "today": today.isoformat(),
            "timezone": str(APP_TZ)
        })


@app.route("/api/activities", methods=["GET"])
def get_activities():
    with data_lock:
        return jsonify(list(activities)[:10])


# ----------------------------------
# Courses API
# ----------------------------------

@app.route("/api/courses", methods=["GET"])
def get_courses():
    with data_lock:
        return jsonify(courses)


@app.route("/api/courses/<int:course_id>", methods=["GET"])
def get_course(course_id):
    with data_lock:
        course = _find(courses, course_id)
        if course is None:
            raise ApiError(404, f"Course {course_id} not found.")
        return jsonify(course)


@app.route("/api/courses", methods=["POST"])
def create_course():
    data = get_json_body()
    with data_lock:
        fields = validate_course(data)
        course = {"id": _next_id("course"), **fields}
        courses.append(course)
        _log_activity("created", "course", f"{course['code']} - {course['name']}")
        return jsonify(course), 201


@app.route("/api/courses/<int:course_id>", methods=["PUT"])
def update_course(course_id):
    data = get_json_body()
    with data_lock:
        course = _find(courses, course_id)
        if course is None:
            raise ApiError(404, f"Course {course_id} not found.")

        fields = validate_course(data, current_id=course_id)
        old_code = course["code"]
        course.update(fields)

        # Keep assignments and resources linked when the code changes.
        if fields["code"] != old_code:
            for item in assignments + resources:
                if item["course"] == old_code:
                    item["course"] = fields["code"]

        _log_activity("updated", "course", f"{course['code']} - {course['name']}")
        return jsonify(course)


@app.route("/api/courses/<int:course_id>", methods=["DELETE"])
def delete_course(course_id):
    with data_lock:
        course = _find(courses, course_id)
        if course is None:
            raise ApiError(404, f"Course {course_id} not found.")

        linked_assignments = sum(1 for a in assignments if a["course"] == course["code"])
        linked_resources = sum(1 for r in resources if r["course"] == course["code"])
        if linked_assignments or linked_resources:
            raise ApiError(
                409,
                f"Course {course['code']} still has {linked_assignments} assignment(s) "
                f"and {linked_resources} resource(s). Delete or move them first.",
                {"assignments": linked_assignments, "resources": linked_resources}
            )

        courses.remove(course)
        _log_activity("deleted", "course", f"{course['code']} - {course['name']}")
        return jsonify({"message": f"Course {course['code']} deleted.", "id": course_id})


# ----------------------------------
# Assignments API
# ----------------------------------

@app.route("/api/assignments", methods=["GET"])
def get_assignments():
    today = app_today()
    with data_lock:
        return jsonify([_assignment_view(a, today) for a in assignments])


@app.route("/api/assignments/<int:assignment_id>", methods=["GET"])
def get_assignment(assignment_id):
    with data_lock:
        assignment = _find(assignments, assignment_id)
        if assignment is None:
            raise ApiError(404, f"Assignment {assignment_id} not found.")
        return jsonify(_assignment_view(assignment))


@app.route("/api/assignments", methods=["POST"])
def create_assignment():
    data = get_json_body()
    with data_lock:
        fields = validate_assignment(data)
        assignment = {"id": _next_id("assignment"), **fields}
        assignments.append(assignment)
        _log_activity("created", "assignment", f"{assignment['course']} - {assignment['title']}")
        return jsonify(_assignment_view(assignment)), 201


@app.route("/api/assignments/<int:assignment_id>", methods=["PUT"])
def update_assignment(assignment_id):
    data = get_json_body()
    with data_lock:
        assignment = _find(assignments, assignment_id)
        if assignment is None:
            raise ApiError(404, f"Assignment {assignment_id} not found.")
        assignment.update(validate_assignment(data))
        _log_activity("updated", "assignment", f"{assignment['course']} - {assignment['title']}")
        return jsonify(_assignment_view(assignment))


@app.route("/api/assignments/<int:assignment_id>", methods=["DELETE"])
def delete_assignment(assignment_id):
    with data_lock:
        assignment = _find(assignments, assignment_id)
        if assignment is None:
            raise ApiError(404, f"Assignment {assignment_id} not found.")
        assignments.remove(assignment)
        _log_activity("deleted", "assignment", f"{assignment['course']} - {assignment['title']}")
        return jsonify({"message": "Assignment deleted.", "id": assignment_id})


# ----------------------------------
# Resources API
# ----------------------------------

@app.route("/api/resources", methods=["GET"])
def get_resources():
    course_filter = request.args.get("course", "").strip().upper()
    with data_lock:
        if course_filter:
            return jsonify([r for r in resources if r["course"] == course_filter])
        return jsonify(resources)


@app.route("/api/resources/<int:resource_id>", methods=["GET"])
def get_resource(resource_id):
    with data_lock:
        resource = _find(resources, resource_id)
        if resource is None:
            raise ApiError(404, f"Resource {resource_id} not found.")
        return jsonify(resource)


@app.route("/api/resources", methods=["POST"])
def create_resource():
    data = get_json_body()
    with data_lock:
        fields = validate_resource(data)
        resource = {"id": _next_id("resource"), **fields}
        resources.append(resource)
        _log_activity("created", "resource", f"{resource['course']} - {resource['title']}")
        return jsonify(resource), 201


@app.route("/api/resources/<int:resource_id>", methods=["PUT"])
def update_resource(resource_id):
    data = get_json_body()
    with data_lock:
        resource = _find(resources, resource_id)
        if resource is None:
            raise ApiError(404, f"Resource {resource_id} not found.")
        resource.update(validate_resource(data))
        _log_activity("updated", "resource", f"{resource['course']} - {resource['title']}")
        return jsonify(resource)


@app.route("/api/resources/<int:resource_id>", methods=["DELETE"])
def delete_resource(resource_id):
    with data_lock:
        resource = _find(resources, resource_id)
        if resource is None:
            raise ApiError(404, f"Resource {resource_id} not found.")
        resources.remove(resource)
        _log_activity("deleted", "resource", f"{resource['course']} - {resource['title']}")
        return jsonify({"message": "Resource deleted.", "id": resource_id})


# Load sample data when the module is imported (by Gunicorn or by tests).
reset_data()


# ----------------------------------
# Run Flask Application (local development only)
# ----------------------------------

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
