"""
Business logic for PROJECTS.

Every function that touches ONE existing project follows the same 2 steps:
    1. load it           -> 404 if it doesn't exist
    2. authorize(...)    -> 403 if this user isn't allowed (PBAC)
Only then do we read / change anything.
"""

import logging
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.authorization import Action, authorize
from app.core.exceptions import NotFoundError
from app.models import ActivityAction, Project, ProjectMember, TaskStatus, User
from app.schemas.common import PaginatedData
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate, UserSummary
from app.services.activity_service import log_activity

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    return project


def to_response(project: Project, current_user: User) -> ProjectResponse:
    """Convert a database Project into the JSON shape we send back."""
    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        owner=UserSummary.model_validate(project.owner),
        member_count=len(project.members),
        task_count=len(project.tasks),
        completed_task_count=sum(1 for t in project.tasks if t.status == TaskStatus.COMPLETED),
        members_preview=[UserSummary.model_validate(m.user) for m in project.members[:5]],
        is_owner=project.owner_id == current_user.id,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------
def create_project(db: Session, current_user: User, data: ProjectCreate) -> Project:
    # No policy needed here: any logged-in user may create a project.
    project = Project(name=data.name, description=data.description, owner_id=current_user.id)

    # The owner automatically becomes the first member of the project.
    project.members.append(ProjectMember(user_id=current_user.id))

    db.add(project)
    log_activity(db, ActivityAction.PROJECT_CREATED, actor=current_user, project=project)
    db.commit()
    db.refresh(project)
    logger.info("Project created: id=%s by user=%s", project.id, current_user.id)
    return project


def list_projects(
    db: Session, current_user: User, search: str | None, page: int, limit: int
) -> PaginatedData[ProjectResponse]:
    """Only projects the user is a MEMBER of (owners are members too)."""
    query = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == current_user.id)
    )
    if search:
        # case-insensitive "contains" search on the name
        query = query.where(Project.name.ilike(f"%{search.strip()}%"))

    # 1) count all matching rows (for total / total_pages)
    total = db.scalar(select(func.count()).select_from(query.subquery()))

    # 2) fetch only the rows for this page
    projects = db.scalars(
        query.options(
            # load owner, members and tasks in a few extra queries,
            # instead of one query PER project (the "N+1 problem")
            selectinload(Project.owner),
            selectinload(Project.members).selectinload(ProjectMember.user),
            selectinload(Project.tasks),
        )
        .order_by(Project.created_at.desc(), Project.id.desc())  # newest first
        .offset((page - 1) * limit)  # skip earlier pages
        .limit(limit)
    ).all()

    return PaginatedData[ProjectResponse](
        items=[to_response(p, current_user) for p in projects],
        total=total,
        page=page,
        limit=limit,
        total_pages=math.ceil(total / limit) if total else 0,
    )


def get_project(db: Session, current_user: User, project_id: int) -> Project:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.PROJECT_VIEW, project)
    return project


def update_project(db: Session, current_user: User, project_id: int, data: ProjectUpdate) -> Project:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.PROJECT_UPDATE, project)

    # exclude_unset=True -> only the fields the client actually sent
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    logger.info("Project updated: id=%s by user=%s", project.id, current_user.id)
    return project


def delete_project(db: Session, current_user: User, project_id: int) -> None:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.PROJECT_DELETE, project)

    # Log it FIRST, while we still know the members: they all stay viewers
    # of this entry, so they still see "project deleted" in their feed.
    log_activity(db, ActivityAction.PROJECT_DELETED, actor=current_user, project=project)

    # Members and tasks are removed too (ON DELETE CASCADE in the database).
    # The log entries stay; their project_id becomes empty (SET NULL).
    db.delete(project)
    db.commit()
    logger.info("Project deleted: id=%s by user=%s", project_id, current_user.id)
