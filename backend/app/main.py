"""
Entry point of the backend.

Run locally with:   uvicorn app.main:app --reload
Then open:          http://localhost:8000/docs   (Swagger UI)
"""

import asyncio
import logging
import time
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.connection import engine
from app.routers import activity, auth, dashboard, documents, members, notifications, projects, tasks
from app.services.reminder_service import run_reminder_loop

setup_logging(settings.LOG_LEVEL)
request_logger = logging.getLogger("app.request")

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Code that runs when the app STARTS (before yield) and STOPS (after).

    Starts the "deadline approaching" reminder job in the background.
    """
    reminder_job = None
    if settings.DEADLINE_REMINDERS_ENABLED:
        reminder_job = asyncio.create_task(run_reminder_loop(engine))
    yield
    if reminder_job:
        reminder_job.cancel()  # stop the loop cleanly on shutdown
        with suppress(asyncio.CancelledError):
            await reminder_job


app = FastAPI(
    title=settings.APP_NAME,
    description="A lightweight Jira/Trello-style project management API with PBAC authorization.",
    version="1.0.0",
    lifespan=lifespan,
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
app.include_router(documents.router)
app.include_router(activity.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(notifications.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple endpoint to check that the server is running."""
    return {"status": "ok", "environment": settings.ENVIRONMENT}
