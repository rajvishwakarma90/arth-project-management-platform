"""
Schemas = the SHAPE of data going in and out of the API (Pydantic models).

  * Request schemas  -> validate what the client sends. If something is wrong,
                        FastAPI automatically returns 422 before our code runs.
  * Response schemas -> control what we send back. UserResponse has NO
                        password_hash field, so the hash can never leak.
"""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.common import UTCDateTime


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Rahul Sharma"])
    email: EmailStr = Field(examples=["rahul@example.com"])  # EmailStr checks the format
    # bcrypt only uses the first 72 bytes of a password, so we cap the length.
    password: str = Field(min_length=8, max_length=72, examples=["StrongPass1"])

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Name must be at least 2 characters")
        return value

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        # "Rahul@Example.com" and "rahul@example.com" are the same person
        return value.lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one letter and one number")
        return value


class LoginRequest(BaseModel):
    email: EmailStr = Field(examples=["rahul@example.com"])
    password: str = Field(min_length=1, examples=["StrongPass1"])

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class UserResponse(BaseModel):
    # from_attributes=True lets us build this directly from a SQLAlchemy User object
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    created_at: UTCDateTime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until the token expires
    user: UserResponse
