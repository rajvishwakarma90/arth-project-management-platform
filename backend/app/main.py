"""
Entry point of the backend.

Run locally with:   uvicorn app.main:app --reload
Then open:          http://localhost:8000/docs   (Swagger UI)
"""

from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="A lightweight Jira/Trello-style project management API with PBAC authorization.",
    version="1.0.0",
)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple endpoint to check that the server is running."""
    return {"status": "ok", "environment": settings.ENVIRONMENT}
