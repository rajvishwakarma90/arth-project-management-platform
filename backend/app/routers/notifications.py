"""
Notification endpoints.

    GET   /api/notifications               my notifications (newest first, paginated)
    GET   /api/notifications/unread-count  how many I haven't opened (sidebar badge)
    PATCH /api/notifications/{id}/read     mark one as read
    PATCH /api/notifications/read-all      mark all of mine as read

No PBAC policy is needed: every query only touches rows where
user_id == the logged-in user, so nobody can see or change someone else's
notifications (another user's id -> 404).
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.notification import NotificationResponse, UnreadCount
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


# NOTE: these fixed paths are declared BEFORE "/{notification_id}/read",
# so "read-all" is never mistaken for an id.
@router.get("/unread-count", response_model=ApiResponse[UnreadCount])
def unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    count = notification_service.count_unread(db, current_user)
    return ApiResponse(message="Unread count fetched", data=UnreadCount(unread=count))


@router.patch("/read-all", response_model=ApiResponse[UnreadCount])
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    changed = notification_service.mark_all_as_read(db, current_user)
    return ApiResponse(message=f"{changed} notification(s) marked as read", data=UnreadCount(unread=0))


@router.patch("/{notification_id}/read", response_model=ApiResponse[NotificationResponse])
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notification = notification_service.mark_as_read(db, current_user, notification_id)
    return ApiResponse(message="Notification marked as read", data=notification)
