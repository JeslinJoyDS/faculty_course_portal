
# Faculty Course Management Portal

## NeST Digital Academy - Faculty Internship Programme on DevOps

### Project Overview

The Faculty Course Management Portal is a full-stack web
application developed as part of the Faculty Internship
Programme on DevOps conducted by NeST Digital Academy.

The project demonstrates the implementation of an end-to-end
DevOps workflow, including application development, version
control, containerization, cloud deployment, CI/CD automation,
monitoring and troubleshooting.

## Objectives

- Develop a responsive frontend application.
- Implement REST APIs using Python Flask.
- Integrate frontend and backend services.
- Manage source code using Git and GitHub.
- Containerize the application using Docker.
- Deploy the application on AWS EC2.
- Implement automated CI/CD pipelines.
- Monitor application health and troubleshoot failures.

## Application Features

- Faculty dashboard
- Course information
- Course search functionality
- Assignment information
- Learning resource information
- Dashboard statistics
- Backend API health monitoring
- Responsive user interface
- API error handling

## Technology Stack

### Frontend

- HTML5
- CSS3
- JavaScript

### Backend

- Python
- Flask
- Flask-CORS
- REST API

### DevOps Tools

- Git
- GitHub

### Planned Deployment Technologies

- Docker
- Docker Compose
- Nginx
- Gunicorn
- AWS EC2
- GitHub Actions

## Application Architecture

Browser
    |
Frontend Application
    |
REST API Communication
    |
Python Flask Backend
    |
Application Data

## Project Structure

    faculty_course_portal/
    |
    |-- frontend/
    |   |-- index.html
    |   |-- style.css
    |   |-- script.js
    |
    |-- backend/
    |   |-- app.py
    |   |-- requirements.txt
    |
    |-- .github/
    |   |-- workflows/
    |
    |-- .gitignore
    |-- README.md

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| / | GET | Backend application information |
| /api/courses | GET | Retrieve courses |
| /api/assignments | GET | Retrieve assignments |
| /api/resources | GET | Retrieve learning resources |
| /api/stats | GET | Retrieve dashboard statistics |
| /api/health | GET | Check backend health |

## Local Installation and Execution

### Prerequisites

- Python 3.9 or later
- Git
- Web browser

### Backend Setup (Windows Command Prompt)

    cd backend
    python -m venv .venv
    .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt
    python app.py

Backend URL:

    http://127.0.0.1:5000

### Frontend Setup

Open a second terminal from the project root.

    cd frontend
    python -m http.server 8080 --bind 127.0.0.1

Frontend URL:

    http://127.0.0.1:8080

Keep both servers running simultaneously.

## Testing

The application has been tested for:

- Frontend navigation
- Course search
- REST API functionality
- Frontend and backend integration
- Backend health monitoring
- Backend failure detection
- Service recovery

## Project Status

- [x] Environment setup
- [x] Frontend development
- [x] Backend development
- [x] Frontend and backend integration
- [x] GitHub repository setup
- [ ] Docker containerization
- [ ] AWS configuration
- [ ] Cloud deployment
- [ ] CI/CD pipeline
- [ ] Monitoring and troubleshooting
- [ ] Final documentation

## Current Limitations

The application currently uses sample in-memory academic data.
It does not include user authentication, persistent database
storage or administrative editing functionality.

## Internship Details

Programme: Faculty Internship Programme on DevOps

Organization: NeST Digital Academy

Duration: 45 Hours

## Author

Jeslin Joy

Assistant Professor

Rajagiri School of Engineering & Technology

## Acknowledgement

I acknowledge NeST Digital Academy for providing training
and guidance through the Faculty Internship Programme on DevOps.
