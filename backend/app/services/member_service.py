"""
Business logic for PROJECT MEMBERS.

RULES (assumptions written in the README):
  * Members can SEE the member list (same rule as viewing the project).
  * Only the project OWNER can add or remove members.
  * The owner can never be removed from their own project.
  * When someone is removed, tasks assigned to them in that project become
    UNASSIGNED - they should not keep work in a project they can't see.
  * When someone is added, they get an email + in-app notification.
"""

import logging

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.authorization import Action, authorize
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import ActivityAction, ProjectMember, Task, User
from app.schemas.member import AddMemberRequest, MemberResponse
from app.services.activity_service import log_activity
from app.services.auth_service import get_user_by_email
from app.services.notification_service import notify_member_added
from app.services.project_service import get_project_or_404

logger = logging.getLogger(__name__)


def _to_response(member: ProjectMember, owner_id: int) -> MemberResponse:
    return MemberResponse(
        user_id=member.user_id,
        name=member.user.name,
        email=member.user.email,
        is_owner=member.user_id == owner_id,
        joined_at=member.joined_at,
    )


def _find_membership(db: Session, project_id: int, user_id: int) -> ProjectMember | None:
    return db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )


def list_members(db: Session, current_user: User, project_id: int) -> list[MemberResponse]:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.PROJECT_VIEW, project)

    members = db.scalars(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id)
        .options(selectinload(ProjectMember.user))
        .order_by(ProjectMember.joined_at, ProjectMember.id)  # oldest first -> owner on top
    ).all()
    return [_to_response(m, project.owner_id) for m in members]


def add_member(
    db: Session, current_user: User, project_id: int, data: AddMemberRequest
) -> tuple[MemberResponse, list[int]]:
    """Returns (the new member, notification ids to email in the background)."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.PROJECT_MANAGE_MEMBERS, project)

    # 1. The person must already have an account
    user = get_user_by_email(db, data.email)
    if user is None:
        raise NotFoundError("No registered user found with this email")

    # 2. Can't add the same person twice
    #    (the database also blocks this with a UNIQUE constraint - double safety)
    if _find_membership(db, project_id, user.id):
        raise ConflictError("This user is already a member of the project")

    member = ProjectMember(project_id=project_id, user_id=user.id)
    db.add(member)
    # "You were added to project X" - saved in the SAME transaction as the
    # membership, so we never have one without the other.
    notification_ids = notify_member_added(db, project, user, current_user)
    # Logged after the membership row, so the new member sees their own "added" entry
    log_activity(db, ActivityAction.MEMBER_ADDED, actor=current_user, project=project, target_name=user.name)
    db.commit()
    db.refresh(member)
    logger.info("User %s added to project %s by user %s", user.id, project_id, current_user.id)
    return _to_response(member, project.owner_id), notification_ids


def remove_member(db: Session, current_user: User, project_id: int, user_id: int) -> None:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.PROJECT_MANAGE_MEMBERS, project)

    if user_id == project.owner_id:
        raise BusinessRuleError("The project owner cannot be removed from the project")

    member = _find_membership(db, project_id, user_id)
    if member is None:
        raise NotFoundError("This user is not a member of the project")

    # Logged BEFORE the membership is deleted, so the removed person is
    # still a viewer and can see why they lost access.
    removed_user = db.get(User, user_id)
    log_activity(db, ActivityAction.MEMBER_REMOVED, actor=current_user, project=project,
                 target_name=removed_user.name)

    # Unassign this person's tasks in THIS project (other projects untouched)
    db.execute(
        update(Task)
        .where(Task.project_id == project_id, Task.assignee_id == user_id)
        .values(assignee_id=None)
    )
    db.delete(member)
    db.commit()  # all changes saved together (one transaction)
    logger.info("User %s removed from project %s by user %s", user_id, project_id, current_user.id)
