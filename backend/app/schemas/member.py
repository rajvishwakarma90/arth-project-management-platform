"""
Request / response shapes for PROJECT MEMBERS.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class AddMemberRequest(BaseModel):
    # We add people by EMAIL - that's what a user knows about a teammate,
    # not their internal database id.
    email: EmailStr = Field(examples=["teammate@example.com"])

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class MemberResponse(BaseModel):
    user_id: int
    name: str
    email: str
    is_owner: bool
    joined_at: datetime
