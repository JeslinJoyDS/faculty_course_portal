# Use an official lightweight Python image
FROM python:3.12-slim

# Build information (set by the CI/CD pipeline; defaults for local builds)
ARG APP_VERSION=1.1.0
ARG GIT_SHA=local

# Configure Python environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    APP_TIMEZONE=Asia/Kolkata \
    APP_VERSION=${APP_VERSION} \
    GIT_SHA=${GIT_SHA}

# Set working directory
WORKDIR /app

# Copy dependency file and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create a non-root application user
RUN useradd --create-home appuser

# Copy backend application
COPY app.py .

# Run application as non-root user
USER appuser

# Document the application port (internal only; Nginx proxies to it)
EXPOSE 5000

# Docker marks the container "healthy" only when /api/health answers
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=3)" || exit 1

# Start Flask using Gunicorn.
# ONE worker process so that all requests share the same in-memory data;
# four threads so several requests can still be handled at the same time.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
