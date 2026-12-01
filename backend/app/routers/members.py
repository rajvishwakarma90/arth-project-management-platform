"""
Project member endpoints (all require a logged-in user).

    GET    /api/projects/{id}/members            list members        (members)
    POST   /api/projects/{id}/members            add member by email (owner)
    DELETE /api/projects/{id}/members/{user_id}  remove member       (owner)
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse
from app.schemas.member import AddMemberRequest, MemberResponse
from app.services import member_service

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member = member_service.add_member(db, current_user, project_id, data)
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
