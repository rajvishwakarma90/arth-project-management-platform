"""
Project document link endpoints (all require a logged-in user).

    GET    /api/projects/{id}/documents          list links       (members)
    POST   /api/projects/{id}/documents          add a link       (owner)
    DELETE /api/projects/{id}/documents/{doc_id} remove a link    (owner)
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas.common import ApiResponse
from app.schemas.document import DocumentCreate, DocumentResponse
from app.services import document_service

router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["Project Documents"])


@router.get("", response_model=ApiResponse[list[DocumentResponse]])
def list_documents(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    documents = document_service.list_documents(db, current_user, project_id)
    return ApiResponse(message="Documents fetched", data=documents)


@router.post("", response_model=ApiResponse[DocumentResponse], status_code=status.HTTP_201_CREATED)
def add_document(
    project_id: int,
    data: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = document_service.add_document(db, current_user, project_id, data)
    return ApiResponse(message="Document added", data=document)


@router.delete("/{document_id}", response_model=ApiResponse[None])
def delete_document(
    project_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document_service.delete_document(db, current_user, project_id, document_id)
    return ApiResponse(message="Document removed")
