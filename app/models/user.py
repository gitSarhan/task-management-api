"""User request/response schemas."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.common import PyObjectId


class UserCreate(BaseModel):
    """Body for POST /auth/register."""

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    """Body for POST /auth/login."""

    email: EmailStr
    password: str


class UserOut(BaseModel):
    """Public user representation (never includes the password hash)."""

    id: PyObjectId = Field(alias="_id")
    name: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(populate_by_name=True)


class Token(BaseModel):
    """JWT response from login."""

    access_token: str
    token_type: str = "bearer"
