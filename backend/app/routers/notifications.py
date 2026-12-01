"""
Notification endpoints.

    GET /api/notifications    my notifications (newest first, paginated)

No PBAC policy is needed: the query itself only returns rows where
user_id == the logged-in user, so nobody can see someone else's emails.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.notification import NotificationResponse
from app.services import notification_service

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("", response_model=ApiResponse[PaginatedData[NotificationResponse]])
def list_my_notifications(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = notification_service.list_my_notifications(db, current_user, page, limit)
    return ApiResponse(message="Notifications fetched", data=result)
