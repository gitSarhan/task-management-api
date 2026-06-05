"""Project request/response schemas."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.common import PyObjectId


class ProjectCreate(BaseModel):
    """Body for POST /projects. `owner` is taken from the JWT, not the body."""

    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    # Optional list of user ids (24-char hex strings) to add as members.
    members: list[str] = Field(default_factory=list)


class ProjectOut(BaseModel):
    """Project representation returned to clients."""

    id: PyObjectId = Field(alias="_id")
    name: str
    description: str | None = None
    owner: PyObjectId
    members: list[PyObjectId] = Field(default_factory=list)
    created_at: datetime

    model_config = ConfigDict(populate_by_name=True)
