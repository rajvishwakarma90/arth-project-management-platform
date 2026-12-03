"""
PROJECT_DOCUMENTS table - links to a project's documents (SOP, SOW, ...).

We store LINKS (e.g. a Google Drive URL), not the files themselves:
  * teams already keep SOPs / SOWs in Drive, Docs, Notion ...
  * no file storage, size limits or virus scanning needed on our side
  * who may OPEN the file is still decided by Drive's own sharing settings

Rules (checked by PBAC, see policies.json):
  document:view   -> any project member can see the list
  document:manage -> only the project owner can add / remove links
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import DocumentType
from app.models.task import _enum_column


class ProjectDocument(Base):
    __tablename__ = "project_documents"

    id: Mapped[int] = mapped_column(primary_key=True)

    # CASCADE -> when the project is deleted, its document links go too
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(2000), nullable=False)  # always https:// (checked in the schema)
    doc_type: Mapped[DocumentType] = mapped_column(
        _enum_column(DocumentType), default=DocumentType.OTHER, nullable=False
    )

    # Who added it. SET NULL keeps the link even if that user is ever removed.
    added_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    project: Mapped["Project"] = relationship(back_populates="documents")
    author: Mapped["User | None"] = relationship()

    def __repr__(self) -> str:
        return f"<ProjectDocument id={self.id} title={self.title}>"
