"""
Request / response shapes for PROJECTS.
"""

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import UTCDateTime


def _clean_name(value: str) -> str:
    value = value.strip()
    if len(value) < 2:
        raise ValueError("Project name must be at least 2 characters")
    return value


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------
class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150, examples=["Website Redesign"])
    description: str = Field(default="", max_length=2000, examples=["New landing page and blog"])

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _clean_name(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class ProjectUpdate(BaseModel):
    """Every field is optional - send only what you want to change.
    But at least ONE field must be sent."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return None if value is None else _clean_name(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return None if value is None else value.strip()

    @model_validator(mode="after")  # runs after all fields are checked
    def at_least_one_field(self):
        if self.name is None and self.description is None:
            raise ValueError("Send at least one field to update: name or description")
        return self


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------
class UserSummary(BaseModel):
    """A small user object to embed in other responses (never the password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    owner: UserSummary
    member_count: int
    task_count: int
    completed_task_count: int          # for the progress bar on project cards
    members_preview: list[UserSummary]  # first few members, for avatars
    is_owner: bool  # handy for the frontend: show Edit/Delete buttons or not
    created_at: UTCDateTime
    updated_at: UTCDateTime
