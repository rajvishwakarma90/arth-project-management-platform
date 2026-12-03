"""
Business logic for TASKS.

Each "write" function follows the same recipe:
    1. load the task / project        -> 404 if missing
    2. authorize(...)                 -> 403 / 422 via the PBAC engine
    3. validate business data         -> e.g. assignee must be a member
    4. change the database
    5. notify_task_event(...)         -> pending emails (sent after the response)
       log_activity(...)              -> entry on the project timeline
    6. commit                         -> everything saved together
and returns the ids of the notifications to deliver in the background.
"""

import logging
import math
from datetime import date, datetime, time, timezone

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.authorization import Action, authorize, can
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models import ActivityAction, Project, ProjectMember, Task, TaskPriority, TaskStatus, User
from app.schemas.common import PaginatedData
from app.schemas.project import UserSummary
from app.schemas.task import TaskCreate, TaskPermissions, TaskResponse, TaskStatusUpdate, TaskUpdate
from app.services.activity_service import log_activity
from app.services.notification_service import TaskEvent, notify_task_event
from app.services.project_service import get_project_or_404

logger = logging.getLogger(__name__)

# Priority / status are stored as text, and sorting text gives
# "High, Low, Medium" (alphabetical). CASE turns them into numbers
# so they sort by meaning:  Low=1 < Medium=2 < High=3.
PRIORITY_ORDER = case(
    (Task.priority == TaskPriority.LOW, 1),
    (Task.priority == TaskPriority.MEDIUM, 2),
    (Task.priority == TaskPriority.HIGH, 3),
)
STATUS_ORDER = case(
    (Task.status == TaskStatus.TODO, 1),
    (Task.status == TaskStatus.IN_PROGRESS, 2),
    (Task.status == TaskStatus.COMPLETED, 3),
)

# Allowed values for ?sort_by=  (a whitelist - never put raw user text into ORDER BY)
SORT_FIELDS = {
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
    "due_date": Task.due_date,
    "priority": PRIORITY_ORDER,
    "title": func.lower(Task.title),  # case-insensitive A-Z
    "status": STATUS_ORDER,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_task_or_404(db: Session, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    return task


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _to_datetime(value: date | None) -> datetime | None:
    """We store due dates as datetime (midnight UTC) in the database."""
    return None if value is None else datetime.combine(value, time.min, tzinfo=timezone.utc)


def _check_due_date(value: date | None) -> None:
    if value is not None and value < _today():
        raise BusinessRuleError("Due date cannot be in the past")


def _get_assignee(db: Session, project: Project, assignee_id: int | None) -> User | None:
    """The assignee must be an existing user AND a member of the project."""
    if assignee_id is None:
        return None
    is_member = db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id, ProjectMember.user_id == assignee_id
        )
    )
    if is_member is None:
        raise BusinessRuleError("Assignee must be a member of this project")
    return db.get(User, assignee_id)


def to_response(task: Task, current_user: User) -> TaskResponse:
    due = task.due_date.date() if task.due_date else None
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        project_name=task.project.name,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=due,
        is_overdue=due is not None and due < _today() and task.status != TaskStatus.COMPLETED,
        creator=UserSummary.model_validate(task.creator),
        assignee=UserSummary.model_validate(task.assignee) if task.assignee else None,
        permissions=TaskPermissions(
            can_update=can(current_user, Action.TASK_UPDATE, task),
            can_delete=can(current_user, Action.TASK_DELETE, task),
            can_complete=can(current_user, Action.TASK_COMPLETE, task),
        ),
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
def create_task(db: Session, current_user: User, project_id: int, data: TaskCreate) -> tuple[Task, list[int]]:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.TASK_CREATE, project)

    assignee = _get_assignee(db, project, data.assignee_id)
    _check_due_date(data.due_date)

    task = Task(
        project=project,
        title=data.title,
        description=data.description,
        creator=current_user,
        assignee=assignee,
        priority=data.priority,
        status=TaskStatus.TODO,
        due_date=_to_datetime(data.due_date),
    )
    db.add(task)
    db.flush()  # get task.id before creating notifications

    notification_ids = notify_task_event(db, TaskEvent.CREATED, task, current_user)
    log_activity(db, ActivityAction.TASK_CREATED, actor=current_user, project=project, task=task,
                 target_name=task.title, details=assignee.name if assignee else None)
    db.commit()
    db.refresh(task)
    logger.info("Task created: id=%s project=%s by user=%s", task.id, project.id, current_user.id)
    return task, notification_ids


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------
def get_task(db: Session, current_user: User, task_id: int) -> Task:
    task = get_task_or_404(db, task_id)
    authorize(current_user, Action.TASK_VIEW, task)
    return task


def list_tasks(
    db: Session,
    current_user: User,
    *,
    project_id: int | None = None,
    search: str | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    assigned_to_me: bool = False,
    sort_by: str = "created_at",
    order: str = "desc",
    page: int = 1,
    limit: int = 10,
) -> PaginatedData[TaskResponse]:
    """Search + filter + sort + paginate.

    A user only ever sees tasks of projects they are a MEMBER of - this is
    applied in the query itself, so filters can't leak other projects' tasks.
    """
    if project_id is not None:
        # Explicit project -> give a clear 404/403 instead of an empty list
        authorize(current_user, Action.PROJECT_VIEW, get_project_or_404(db, project_id))

    my_project_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == current_user.id)
    query = select(Task).where(Task.project_id.in_(my_project_ids))

    if project_id is not None:
        query = query.where(Task.project_id == project_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    if status is not None:
        query = query.where(Task.status == status)
    if priority is not None:
        query = query.where(Task.priority == priority)
    if assignee_id is not None:
        query = query.where(Task.assignee_id == assignee_id)
    if assigned_to_me:
        query = query.where(Task.assignee_id == current_user.id)

    total = db.scalar(select(func.count()).select_from(query.subquery()))

    sort_column = SORT_FIELDS.get(sort_by, Task.created_at)
    sort_expression = sort_column.asc() if order == "asc" else sort_column.desc()

    tasks = db.scalars(
        query.options(
            selectinload(Task.project).selectinload(Project.members),
            selectinload(Task.creator),
            selectinload(Task.assignee),
        )
        .order_by(sort_expression, Task.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    return PaginatedData[TaskResponse](
        items=[to_response(t, current_user) for t in tasks],
        total=total,
        page=page,
        limit=limit,
        total_pages=math.ceil(total / limit) if total else 0,
    )


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------
def _apply_changes(db: Session, current_user: User, task: Task, changes_requested: dict) -> list[int]:
    """Shared by PUT (many fields) and PATCH /status (one field).
    Applies the changes, checks the completion rule, creates notifications."""
    old_status = task.status
    old_assignee = task.assignee
    changes: dict[str, tuple] = {}  # field -> (old, new), used in the email

    for field, new_value in changes_requested.items():
        if field == "assignee_id":
            if new_value != task.assignee_id:
                new_assignee = _get_assignee(db, task.project, new_value)
                changes["assignee"] = (
                    old_assignee.name if old_assignee else None,
                    new_assignee.name if new_assignee else None,
                )
                task.assignee = new_assignee
        elif field == "due_date":
            old_due = task.due_date.date() if task.due_date else None
            if new_value != old_due:
                _check_due_date(new_value)
                changes["due_date"] = (old_due.isoformat() if old_due else None,
                                       new_value.isoformat() if new_value else None)
                task.due_date = _to_datetime(new_value)
        else:
            old_value = getattr(task, field)
            if new_value != old_value:
                if field != "description":  # descriptions are long - don't put them in the email
                    changes[field] = (old_value, new_value)
                else:
                    changes[field] = ("(old text)", "(new text)")
                setattr(task, field, new_value)

    # Moving INTO "Completed" needs the completion policy, checked on the
    # task's NEW data (e.g. assignee + description set in this same request).
    becomes_completed = task.status == TaskStatus.COMPLETED and old_status != TaskStatus.COMPLETED
    if becomes_completed:
        authorize(current_user, Action.TASK_COMPLETE, task)

    if not changes:
        return []

    db.flush()

    # ---- Project timeline (only the changes the assignment asks to track) ----
    if "assignee" in changes:
        # details = the NEW assignee's name, or None when the task was unassigned
        log_activity(db, ActivityAction.TASK_ASSIGNED, actor=current_user, project=task.project, task=task,
                     target_name=task.title, details=changes["assignee"][1])
    if "status" in changes:
        old, new = changes["status"]
        log_activity(db, ActivityAction.TASK_STATUS_CHANGED, actor=current_user, project=task.project, task=task,
                     target_name=task.title, details=f"{old.value} -> {new.value}")

    # ---- Which emails? ----
    notification_ids: list[int] = []
    new_assignee_id = task.assignee_id
    assignee_changed = "assignee" in changes and new_assignee_id is not None
    if assignee_changed:
        notification_ids += notify_task_event(db, TaskEvent.ASSIGNED, task, current_user)

    if becomes_completed:
        event = TaskEvent.COMPLETED
    elif "status" in changes:
        event = TaskEvent.STATUS_CHANGED
    else:
        event = TaskEvent.UPDATED

    # If the ONLY change was the assignee, the "assigned" email is enough.
    if assignee_changed and len(changes) == 1:
        return notification_ids

    # The new assignee already got an "assigned" email - don't send them a second one
    notification_ids += notify_task_event(
        db, event, task, current_user, changes=changes,
        exclude_user_ids={new_assignee_id} if assignee_changed else None,
    )
    return notification_ids


def update_task(db: Session, current_user: User, task_id: int, data: TaskUpdate) -> tuple[Task, list[int]]:
    task = get_task_or_404(db, task_id)
    authorize(current_user, Action.TASK_UPDATE, task)

    notification_ids = _apply_changes(db, current_user, task, data.model_dump(exclude_unset=True))
    db.commit()
    db.refresh(task)
    logger.info("Task updated: id=%s by user=%s", task.id, current_user.id)
    return task, notification_ids


def update_task_status(
    db: Session, current_user: User, task_id: int, data: TaskStatusUpdate
) -> tuple[Task, list[int]]:
    task = get_task_or_404(db, task_id)
    authorize(current_user, Action.TASK_UPDATE, task)

    notification_ids = _apply_changes(db, current_user, task, {"status": data.status})
    db.commit()
    db.refresh(task)
    logger.info("Task status changed: id=%s -> %s by user=%s", task.id, task.status.value, current_user.id)
    return task, notification_ids


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------
def delete_task(db: Session, current_user: User, task_id: int) -> list[int]:
    task = get_task_or_404(db, task_id)
    authorize(current_user, Action.TASK_DELETE, task)

    # Create the "deleted" emails FIRST - we need the task's data for them.
    notification_ids = notify_task_event(db, TaskEvent.DELETED, task, current_user)
    log_activity(db, ActivityAction.TASK_DELETED, actor=current_user, project=task.project, task=task,
                 target_name=task.title)
    db.delete(task)
    db.commit()
    logger.info("Task deleted: id=%s by user=%s", task_id, current_user.id)
    return notification_ids
