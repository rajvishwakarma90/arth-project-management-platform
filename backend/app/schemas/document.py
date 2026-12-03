"""
Request / response shapes for PROJECT DOCUMENT LINKS (SOP, SOW, ...).
"""

from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import DocumentType
from app.schemas.common import UTCDateTime
from app.schemas.project import UserSummary


class DocumentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200, examples=["Website SOW v2"])
    url: str = Field(max_length=2000, examples=["https://drive.google.com/file/d/abc123/view"])
    doc_type: DocumentType = Field(default=DocumentType.OTHER, examples=["SOW"])

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Title must be at least 2 characters")
        return value

    @field_validator("url")
    @classmethod
    def only_https_links(cls, value: str) -> str:
        """SECURITY: accept only real https:// web links.

        A link like  javascript:alert(document.cookie)  would run code in the
        browser of every member who clicks it (an XSS attack). Allowing only
        "https" + a host name blocks that, and plain http (not encrypted) too.
        """
        value = value.strip()
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.netloc or " " in value:
            raise ValueError("Link must be a valid https:// URL")
        return value


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    url: str
    doc_type: DocumentType
    added_by: UserSummary | None = Field(validation_alias="author")  # who added it
    created_at: UTCDateTime
