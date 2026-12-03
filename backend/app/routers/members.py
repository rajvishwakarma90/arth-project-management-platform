"""
Project member endpoints (all require a logged-in user).

    GET    /api/projects/{id}/members            list members        (members)
    POST   /api/projects/{id}/members            add member by email (owner) -> emails them
    DELETE /api/projects/{id}/members/{user_id}  remove member       (owner)
"""

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse
from app.schemas.member import AddMemberRequest, MemberResponse
from app.services import member_service
from app.services.notification_service import deliver_notifications

router = APIRouter(prefix="/api/projects/{project_id}/members", tags=["Project Members"])


@router.get("", response_model=ApiResponse[list[MemberResponse]])
def list_members(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    members = member_service.list_members(db, current_user, project_id)
    return ApiResponse(message="Members fetched", data=members)


@router.post("", response_model=ApiResponse[MemberResponse], status_code=status.HTTP_201_CREATED)
def add_member(
    project_id: int,
    data: AddMemberRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member, notification_ids = member_service.add_member(db, current_user, project_id, data)
    if notification_ids:
        # the email is sent AFTER the response, so adding a member stays fast
        background_tasks.add_task(deliver_notifications, db.get_bind(), notification_ids)
    return ApiResponse(message="Member added", data=member)


@router.delete("/{user_id}", response_model=ApiResponse[None])
def remove_member(
    project_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member_service.remove_member(db, current_user, project_id, user_id)
    return ApiResponse(message="Member removed")
