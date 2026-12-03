"""
Business logic for the ACTIVITY LOG (project timeline + audit history).

WRITING:  log_activity(...) is called by the project, member and task
          services, INSIDE their transaction (before their commit). So the
          action and its log entry are saved together - a failed or
          forbidden action never leaves an entry behind.

READING:  list_project_activity -> the timeline of one project (PBAC
                                   "activity:view" = project members only)
          list_my_activity      -> my personal feed: every entry I was
                                   allowed to see when it happened, even if
                                   the project is deleted now.

There is no update or delete - an audit log is read-only.
"""

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.authorization import Action, authorize
from app.core.exceptions import NotFoundError
from app.models import ActivityAction, ActivityLog, ActivityLogViewer, Project, ProjectMember, Task, User
from app.schemas.activity import ActivityResponse
from app.schemas.common import PaginatedData


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------
def log_activity(
    db: Session,
    action: ActivityAction,
    *,
    actor: User,
    project: Project,
    task: Task | None = None,
    target_name: str | None = None,
    details: str | None = None,
) -> ActivityLog:
    """Add one entry + its viewers (the project's CURRENT members).

    Does NOT commit - the calling service commits once for everything.
    """
    db.flush()  # make sure the project / task / membership rows exist and have ids

    entry = ActivityLog(
        action=action.value,
        project_id=project.id,
        project_name=project.name,
        actor_id=actor.id,
        actor_name=actor.name,
        task_id=task.id if task else None,
        target_name=target_name,
        details=details,
    )
    db.add(entry)
    db.flush()  # get entry.id for the viewer rows

    member_ids = db.scalars(select(ProjectMember.user_id).where(ProjectMember.project_id == project.id)).all()
    db.add_all(ActivityLogViewer(activity_id=entry.id, user_id=user_id) for user_id in set(member_ids))
    return entry


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------
def _paginate(db: Session, query, page: int, limit: int) -> PaginatedData[ActivityResponse]:
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    entries = db.scalars(
        query.order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())  # newest first
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return PaginatedData[ActivityResponse](
        items=[ActivityResponse.model_validate(e) for e in entries],
        total=total,
        page=page,
        limit=limit,
        total_pages=math.ceil(total / limit) if total else 0,
    )


def list_project_activity(
    db: Session, current_user: User, project_id: int, page: int, limit: int
) -> PaginatedData[ActivityResponse]:
    # (Not project_service.get_project_or_404: project_service imports THIS
    #  file to write log entries, and two files importing each other fails.)
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    authorize(current_user, Action.ACTIVITY_VIEW, project)

    query = select(ActivityLog).where(ActivityLog.project_id == project_id)
    return _paginate(db, query, page, limit)


def list_my_activity(db: Session, current_user: User, page: int, limit: int) -> PaginatedData[ActivityResponse]:
    # Only entries this user was a viewer of - the "WHERE user_id = me" is in
    # the query itself, so nobody can read someone else's feed.
    query = (
        select(ActivityLog)
        .join(ActivityLogViewer, ActivityLogViewer.activity_id == ActivityLog.id)
        .where(ActivityLogViewer.user_id == current_user.id)
    )
    return _paginate(db, query, page, limit)
