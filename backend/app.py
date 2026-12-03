
from flask import Flask, jsonify
from flask_cors import CORS
from datetime import datetime, timezone
import os


# Initialize Flask application

app = Flask(__name__)


# Allow frontend communication during local development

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


# ----------------------------------
# Course Data
# ----------------------------------

courses = [
    {
        "id": 1,
        "code": "MSE",
        "name": "Management for Software Engineering",
        "description": "Software engineering principles, process models and project management."
    },
    {
        "id": 2,
        "code": "WAD",
        "name": "Web Analytics and Development",
        "description": "Web development technologies, website analytics and interactive applications."
    },
    {
        "id": 3,
        "code": "PY",
        "name": "Introduction to Python",
        "description": "Python programming fundamentals, functions and data structures."
    },
    {
        "id": 4,
        "code": "C",
        "name": "Advanced C Programming",
        "description": "Pointers, structures, dynamic memory allocation and advanced programming."
    }
]


# ----------------------------------
# Assignment Data
# ----------------------------------

assignments = [
    {
        "id": 1,
        "course": "MSE",
        "title": "Software Engineering Case Study",
        "description": "Analyse a real-world software application and its development process."
    },
    {
        "id": 2,
        "course": "WAD",
        "title": "Review Article",
        "description": "Prepare a review article on a selected web technology topic."
    },
    {
        "id": 3,
        "course": "PY",
        "title": "Python Programming Exercise",
        "description": "Implement basic Python programs using functions and loops."
    },
    {
        "id": 4,
        "course": "C",
        "title": "Pointers and Structures",
        "description": "Implement programs using pointers and structures."
    }
]


# ----------------------------------
# Learning Resource Data
# ----------------------------------

resources = [
    {
        "id": 1,
        "course": "MSE",
        "title": "Software Engineering Notes",
        "description": "Introduction to software engineering and process models."
    },
    {
        "id": 2,
        "course": "WAD",
        "title": "Web Development Notes",
        "description": "HTML, CSS, JavaScript and web analytics fundamentals."
    },
    {
        "id": 3,
        "course": "PY",
        "title": "Python Reference Guide",
        "description": "Python syntax, functions and programming examples."
    },
    {
        "id": 4,
        "course": "C",
        "title": "C Programming Notes",
        "description": "Advanced C programming concepts and examples."
    }
]


# ----------------------------------
# Home API
# ----------------------------------

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "application": "Faculty Course Management Portal",
        "message": "Backend API is running successfully",
        "version": "1.0.0",
        "endpoints": [
            "/api/courses",
            "/api/assignments",
            "/api/resources",
            "/api/stats",
            "/api/health"
        ]
    })


# ----------------------------------
# Courses API
# ----------------------------------

@app.route("/api/courses", methods=["GET"])
def get_courses():

    return jsonify(courses)


# ----------------------------------
# Assignments API
# ----------------------------------

@app.route("/api/assignments", methods=["GET"])
def get_assignments():

    return jsonify(assignments)


# ----------------------------------
# Resources API
# ----------------------------------

@app.route("/api/resources", methods=["GET"])
def get_resources():

    return jsonify(resources)


# ----------------------------------
# Dashboard Statistics API
# ----------------------------------

@app.route("/api/stats", methods=["GET"])
def get_stats():

    return jsonify({
        "courses": len(courses),
        "assignments": len(assignments),
        "resources": len(resources)
    })


# ----------------------------------
# Health Check API
# ----------------------------------

@app.route("/api/health", methods=["GET"])
def health_check():

    return jsonify({
        "status": "healthy",
        "service": "Faculty Portal Backend",
        "version": "1.0.0",
        "environment": os.getenv("APP_ENV", "development"),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


# ----------------------------------
# Run Flask Application
# ----------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
