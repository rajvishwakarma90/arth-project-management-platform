"""
Task endpoints (all require a logged-in user).

    POST   /api/projects/{id}/tasks   create a task in a project     (project members)
    GET    /api/projects/{id}/tasks   tasks of one project + filters (project members)
    GET    /api/tasks                 all MY tasks + search/filters/pagination
    GET    /api/tasks/{id}            task details                   (project members)
    PUT    /api/tasks/{id}            update fields                  (creator or assignee)
    PATCH  /api/tasks/{id}/status     change only the status         (creator or assignee)
    DELETE /api/tasks/{id}            delete                         (project owner, status Todo)

Every change that sends emails returns notification ids; we hand them to
FastAPI's BackgroundTasks so the emails go out AFTER the response is sent.
"""

from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import TaskPriority, TaskStatus, User
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.task import TaskCreate, TaskResponse, TaskStatusUpdate, TaskUpdate
from app.services import task_service
from app.services.notification_service import deliver_notifications

router = APIRouter(tags=["Tasks"])

SortField = Literal["created_at", "updated_at", "due_date", "priority", "title", "status"]


def _send_emails_later(background_tasks: BackgroundTasks, db: Session, notification_ids: list[int]) -> None:
    if notification_ids:
        # db.get_bind() = the database engine; the background job opens its own session
        background_tasks.add_task(deliver_notifications, db.get_bind(), notification_ids)


# ---------------------------------------------------------------------------
# Tasks inside a project
# ---------------------------------------------------------------------------
@router.post(
    "/api/projects/{project_id}/tasks",
    response_model=ApiResponse[TaskResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    project_id: int,
    data: TaskCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task, notification_ids = task_service.create_task(db, current_user, project_id, data)
    _send_emails_later(background_tasks, db, notification_ids)
    return ApiResponse(message="Task created", data=task_service.to_response(task, current_user))


@router.get("/api/projects/{project_id}/tasks", response_model=ApiResponse[PaginatedData[TaskResponse]])
def list_project_tasks(
    project_id: int,
    search: str | None = Query(default=None, max_length=100, description="Search in title and description"),
    status: TaskStatus | None = Query(default=None),
    priority: TaskPriority | None = Query(default=None),
    assignee_id: int | None = Query(default=None),
    sort_by: SortField = Query(default="created_at"),
    order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = task_service.list_tasks(
        db, current_user, project_id=project_id, search=search, status=status, priority=priority,
        assignee_id=assignee_id, sort_by=sort_by, order=order, page=page, limit=limit,
    )
    return ApiResponse(message="Tasks fetched", data=result)


# ---------------------------------------------------------------------------
# Tasks across all my projects
# ---------------------------------------------------------------------------
@router.get("/api/tasks", response_model=ApiResponse[PaginatedData[TaskResponse]])
def list_tasks(
    search: str | None = Query(default=None, max_length=100, description="Search in title and description"),
    status: TaskStatus | None = Query(default=None, description="Todo / In Progress / Completed"),
    priority: TaskPriority | None = Query(default=None, description="Low / Medium / High"),
    project_id: int | None = Query(default=None),
    assignee_id: int | None = Query(default=None),
    assigned_to_me: bool = Query(default=False, description="Only tasks assigned to me"),
    sort_by: SortField = Query(default="created_at"),
    order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = task_service.list_tasks(
        db, current_user, project_id=project_id, search=search, status=status, priority=priority,
        assignee_id=assignee_id, assigned_to_me=assigned_to_me, sort_by=sort_by, order=order,
        page=page, limit=limit,
    )
    return ApiResponse(message="Tasks fetched", data=result)


@router.get("/api/tasks/{task_id}", response_model=ApiResponse[TaskResponse])
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = task_service.get_task(db, current_user, task_id)
    return ApiResponse(message="Task fetched", data=task_service.to_response(task, current_user))


@router.put("/api/tasks/{task_id}", response_model=ApiResponse[TaskResponse])
def update_task(
    task_id: int,
    data: TaskUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task, notification_ids = task_service.update_task(db, current_user, task_id, data)
    _send_emails_later(background_tasks, db, notification_ids)
    return ApiResponse(message="Task updated", data=task_service.to_response(task, current_user))


@router.patch("/api/tasks/{task_id}/status", response_model=ApiResponse[TaskResponse])
def update_task_status(
    task_id: int,
    data: TaskStatusUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task, notification_ids = task_service.update_task_status(db, current_user, task_id, data)
    _send_emails_later(background_tasks, db, notification_ids)
    return ApiResponse(message="Task status updated", data=task_service.to_response(task, current_user))


@router.delete("/api/tasks/{task_id}", response_model=ApiResponse[None])
def delete_task(
    task_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notification_ids = task_service.delete_task(db, current_user, task_id)
    _send_emails_later(background_tasks, db, notification_ids)
    return ApiResponse(message="Task deleted")
