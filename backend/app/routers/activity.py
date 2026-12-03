"""
Activity log endpoints - READ ONLY (all require a logged-in user).

    GET /api/projects/{id}/activity   one project's timeline   (project members)
    GET /api/activity                 my feed: everything I could see when it
                                      happened, incl. deleted projects

Entries are written by the project / member / task services, never by a
client - so there is no POST, PUT or DELETE here.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.activity import ActivityResponse
from app.schemas.common import ApiResponse, PaginatedData
from app.services import activity_service

router = APIRouter(tags=["Activity"])


@router.get("/api/projects/{project_id}/activity", response_model=ApiResponse[PaginatedData[ActivityResponse]])
def project_activity(
    project_id: int,
    page: int = Query(default=1, ge=1, description="Page number (starts at 1)"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page (max 100)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = activity_service.list_project_activity(db, current_user, project_id, page, limit)
    return ApiResponse(message="Activity fetched", data=data)


@router.get("/api/activity", response_model=ApiResponse[PaginatedData[ActivityResponse]])
def my_activity(
    page: int = Query(default=1, ge=1, description="Page number (starts at 1)"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page (max 100)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = activity_service.list_my_activity(db, current_user, page, limit)
    return ApiResponse(message="Activity fetched", data=data)
