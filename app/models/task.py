"""Task request/response schemas."""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.models.common import PyObjectId


class TaskStatus(str, Enum):
    """Allowed task statuses. Anything else is rejected with 422."""

    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class ActivityEntry(BaseModel):
    """A single audit-log entry recorded against a task."""

    action: str
    detail: str | None = None
    by: PyObjectId
    at: datetime


class TaskCreate(BaseModel):
    """Body for POST /tasks. `created_by` comes from the JWT."""

    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus = TaskStatus.todo
    due_date: datetime | None = None
    project_id: str = Field(description="ObjectId of an existing project")
    assignee: str | None = Field(
        default=None, description="ObjectId of an existing user"
    )


class TaskUpdate(BaseModel):
    """Body for PUT /tasks/{id}. All fields optional; only provided ones change."""

    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus | None = None
    due_date: datetime | None = None
    project_id: str | None = None
    assignee: str | None = None


class TaskOut(BaseModel):
    """Task representation returned to clients."""

    id: PyObjectId = Field(alias="_id")
    title: str
    description: str | None = None
    status: TaskStatus
    due_date: datetime | None = None
    project_id: PyObjectId
    assignee: PyObjectId | None = None
    created_by: PyObjectId
    created_at: datetime
    updated_at: datetime | None = None
    activity: list[ActivityEntry] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)
