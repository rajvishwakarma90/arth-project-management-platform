"""
Project endpoints (all require a logged-in user).

    POST   /api/projects          create a project (you become the owner)
    GET    /api/projects          list projects you are a member of
    GET    /api/projects/{id}     project details            (members)
    PUT    /api/projects/{id}     update name / description  (owner)
    DELETE /api/projects/{id}     delete project + its tasks (owner)

The router stays thin: read the request -> call the service -> wrap the result.
Permission checks happen inside the service through authorize().
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.post("", response_model=ApiResponse[ProjectResponse], status_code=status.HTTP_201_CREATED)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = project_service.create_project(db, current_user, data)
    return ApiResponse(message="Project created", data=project_service.to_response(project, current_user))


@router.get("", response_model=ApiResponse[PaginatedData[ProjectResponse]])
def list_projects(
    # Query(...) = values from the URL, e.g. /api/projects?search=web&page=1&limit=10
    search: str | None = Query(default=None, max_length=100, description="Search by project name"),
    page: int = Query(default=1, ge=1, description="Page number (starts at 1)"),
    limit: int = Query(default=10, ge=1, le=100, description="Items per page (max 100)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = project_service.list_projects(db, current_user, search, page, limit)
    return ApiResponse(message="Projects fetched", data=result)


@router.get("/{project_id}", response_model=ApiResponse[ProjectResponse])
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = project_service.get_project(db, current_user, project_id)
    return ApiResponse(message="Project fetched", data=project_service.to_response(project, current_user))


@router.put("/{project_id}", response_model=ApiResponse[ProjectResponse])
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = project_service.update_project(db, current_user, project_id, data)
    return ApiResponse(message="Project updated", data=project_service.to_response(project, current_user))


@router.delete("/{project_id}", response_model=ApiResponse[None])
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_service.delete_project(db, current_user, project_id)
    return ApiResponse(message="Project deleted")
