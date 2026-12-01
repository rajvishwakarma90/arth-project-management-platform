"""
Dashboard numbers for the logged-in user.

DEFINITIONS (also written in the README):
  * "my projects"     = projects where I am a member (the owner is a member too)
  * active project    = has at least one task that is NOT Completed
  * pending task      = status is Todo or In Progress
  * overdue task      = pending AND due date is before today

Everything is counted by the DATABASE (COUNT / GROUP BY), not by loading
all rows into Python - so it stays fast even with thousands of tasks.
"""

from datetime import datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Project, ProjectMember, Task, TaskPriority, TaskStatus, User
from app.schemas.dashboard import DashboardStats, TasksByPriority, TasksByStatus


def get_stats(db: Session, current_user: User) -> DashboardStats:
    my_project_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == current_user.id)
    my_tasks = Task.project_id.in_(my_project_ids)
    not_completed = Task.status != TaskStatus.COMPLETED

    # ---- Projects ----
    total_projects = db.scalar(select(func.count()).select_from(Project).where(Project.id.in_(my_project_ids)))
    owned_projects = db.scalar(select(func.count()).select_from(Project).where(Project.owner_id == current_user.id))
    active_projects = db.scalar(
        select(func.count(func.distinct(Task.project_id))).where(my_tasks, not_completed)
    )

    # ---- Tasks grouped by status:  SELECT status, COUNT(*) ... GROUP BY status ----
    by_status = dict(db.execute(select(Task.status, func.count()).where(my_tasks).group_by(Task.status)).all())
    by_priority = dict(db.execute(select(Task.priority, func.count()).where(my_tasks).group_by(Task.priority)).all())

    todo = by_status.get(TaskStatus.TODO, 0)
    in_progress = by_status.get(TaskStatus.IN_PROGRESS, 0)
    completed = by_status.get(TaskStatus.COMPLETED, 0)
    total_tasks = todo + in_progress + completed

    # ---- Extras ----
    my_open_tasks = db.scalar(
        select(func.count()).select_from(Task).where(my_tasks, not_completed, Task.assignee_id == current_user.id)
    )
    start_of_today = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    overdue_tasks = db.scalar(
        select(func.count()).select_from(Task).where(my_tasks, not_completed, Task.due_date < start_of_today)
    )

    return DashboardStats(
        total_projects=total_projects,
        active_projects=active_projects,
        total_tasks=total_tasks,
        completed_tasks=completed,
        pending_tasks=todo + in_progress,
        owned_projects=owned_projects,
        my_open_tasks=my_open_tasks,
        overdue_tasks=overdue_tasks,
        completion_rate=round(completed / total_tasks * 100, 1) if total_tasks else 0.0,
        tasks_by_status=TasksByStatus(todo=todo, in_progress=in_progress, completed=completed),
        tasks_by_priority=TasksByPriority(
            low=by_priority.get(TaskPriority.LOW, 0),
            medium=by_priority.get(TaskPriority.MEDIUM, 0),
            high=by_priority.get(TaskPriority.HIGH, 0),
        ),
    )
