"""Database operations for the `tasks` collection, including filtering."""
from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.task import TaskCreate


async def create(
    db: AsyncIOMotorDatabase,
    data: TaskCreate,
    created_by: ObjectId,
) -> dict:
    now = datetime.now(timezone.utc)
    doc = {
        "title": data.title,
        "description": data.description,
        "status": data.status.value,
        "due_date": data.due_date,
        "project_id": ObjectId(data.project_id),
        "assignee": ObjectId(data.assignee) if data.assignee else None,
        "created_by": created_by,
        "created_at": now,
        "updated_at": None,
        "activity": [
            {
                "action": "created",
                "detail": f"Task created with status '{data.status.value}'",
                "by": created_by,
                "at": now,
            }
        ],
    }
    result = await db.tasks.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_by_id(db: AsyncIOMotorDatabase, task_id: str) -> dict | None:
    if not ObjectId.is_valid(task_id):
        return None
    return await db.tasks.find_one({"_id": ObjectId(task_id)})


async def update(
    db: AsyncIOMotorDatabase,
    task_id: str,
    changes: dict,
    activity: list[dict],
) -> dict | None:
    """Apply `changes` to a task and append `activity` entries.

    Returns the updated document, or None if the task does not exist.
    """
    if not ObjectId.is_valid(task_id):
        return None

    update_doc: dict = {}
    if changes:
        changes["updated_at"] = datetime.now(timezone.utc)
        update_doc["$set"] = changes
    if activity:
        update_doc["$push"] = {"activity": {"$each": activity}}

    if not update_doc:
        # Nothing to change; just return the current document.
        return await db.tasks.find_one({"_id": ObjectId(task_id)})

    return await db.tasks.find_one_and_update(
        {"_id": ObjectId(task_id)},
        update_doc,
        return_document=True,  # pymongo.ReturnDocument.AFTER == True
    )


async def delete(db: AsyncIOMotorDatabase, task_id: str) -> bool:
    if not ObjectId.is_valid(task_id):
        return False
    result = await db.tasks.delete_one({"_id": ObjectId(task_id)})
    return result.deleted_count == 1


async def list_filtered(
    db: AsyncIOMotorDatabase,
    *,
    status: str | None = None,
    assignee: str | None = None,
    due_date: datetime | None = None,
    project_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[dict]:
    """List tasks matching any combination of the optional filters."""
    query: dict = {}
    if status is not None:
        query["status"] = status
    if assignee is not None and ObjectId.is_valid(assignee):
        query["assignee"] = ObjectId(assignee)
    if project_id is not None and ObjectId.is_valid(project_id):
        query["project_id"] = ObjectId(project_id)
    if due_date is not None:
        query["due_date"] = due_date

    cursor = db.tasks.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return await cursor.to_list(length=limit)
