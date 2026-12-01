"""
Entry point of the backend.

Run locally with:   uvicorn app.main:app --reload
Then open:          http://localhost:8000/docs   (Swagger UI)
"""

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.routers import auth, dashboard, members, notifications, projects, tasks

setup_logging(settings.LOG_LEVEL)
request_logger = logging.getLogger("app.request")

app = FastAPI(
    title=settings.APP_NAME,
    description="A lightweight Jira/Trello-style project management API with PBAC authorization.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# CORS: the browser blocks a page on localhost:5173 (React) from calling an
# API on localhost:8000 unless the API says that origin is allowed.
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Middleware = code that runs around EVERY request.
# This one logs method, path, status code and how long the request took.
# ---------------------------------------------------------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    request_logger.info(
        "%s %s -> %s (%.0f ms)", request.method, request.url.path, response.status_code, duration_ms
    )
    return response


# Turn every error into the same JSON shape (see core/exceptions.py)
register_exception_handlers(app)

# ---------------------------------------------------------------------------
# Routers = groups of endpoints. Each feature has its own file in app/routers.
# ---------------------------------------------------------------------------
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(members.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(notifications.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple endpoint to check that the server is running."""
    return {"status": "ok", "environment": settings.ENVIRONMENT}
