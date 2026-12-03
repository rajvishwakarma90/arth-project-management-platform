"""
Business logic for PROJECT DOCUMENT LINKS (SOP, SOW, ...).

Same pattern as every service:  load -> authorize (PBAC) -> change -> commit
  list   -> document:view    (any project member)
  add    -> document:manage  (project owner)
  delete -> document:manage  (project owner)
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.authorization import Action, authorize
from app.core.exceptions import NotFoundError
from app.models import ProjectDocument, User
from app.schemas.document import DocumentCreate, DocumentResponse
from app.services.project_service import get_project_or_404

logger = logging.getLogger(__name__)


def list_documents(db: Session, current_user: User, project_id: int) -> list[DocumentResponse]:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.DOCUMENT_VIEW, project)

    documents = db.scalars(
        select(ProjectDocument)
        .where(ProjectDocument.project_id == project_id)
        .options(selectinload(ProjectDocument.author))  # load the authors in one extra query, not one per row
        .order_by(ProjectDocument.created_at.desc(), ProjectDocument.id.desc())  # newest first
    ).all()
    return [DocumentResponse.model_validate(d) for d in documents]


def add_document(db: Session, current_user: User, project_id: int, data: DocumentCreate) -> DocumentResponse:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.DOCUMENT_MANAGE, project)

    document = ProjectDocument(
        project_id=project_id,
        title=data.title,
        url=data.url,
        doc_type=data.doc_type,
        added_by=current_user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    logger.info("Document %s added to project %s by user %s", document.id, project_id, current_user.id)
    return DocumentResponse.model_validate(document)


def delete_document(db: Session, current_user: User, project_id: int, document_id: int) -> None:
    project = get_project_or_404(db, project_id)
    authorize(current_user, Action.DOCUMENT_MANAGE, project)

    # The document must belong to THIS project - an id from another
    # project gives 404, so you can't delete through a different project's URL.
    document = db.scalar(
        select(ProjectDocument).where(ProjectDocument.id == document_id, ProjectDocument.project_id == project_id)
    )
    if document is None:
        raise NotFoundError("Document not found")
    db.delete(document)
    db.commit()
    logger.info("Document %s removed from project %s by user %s", document_id, project_id, current_user.id)
