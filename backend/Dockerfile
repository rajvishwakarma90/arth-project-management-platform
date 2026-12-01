# ---------------------------------------------------------------------------
# Backend image: Python + FastAPI
#
# On start it:
#   1. runs database migrations (alembic upgrade head)
#   2. starts the API with uvicorn on port 8000
# ---------------------------------------------------------------------------
FROM python:3.12-slim

# Don't write .pyc files; print logs immediately (no buffering)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies FIRST (separate layer) - Docker caches this step,
# so changing app code doesn't reinstall every package.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy the application code
COPY . .

# Run as a normal user, not root (security best practice)
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

# Docker marks the container "healthy" when /health answers
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["sh", "-c", "python -m alembic upgrade head && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
