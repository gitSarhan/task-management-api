"""Database operations for the `projects` collection."""
from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.project import ProjectCreate


async def create(
    db: AsyncIOMotorDatabase,
    data: ProjectCreate,
    owner_id: ObjectId,
    member_ids: list[ObjectId],
) -> dict:
    doc = {
        "name": data.name,
        "description": data.description,
        "owner": owner_id,
        "members": member_ids,
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.projects.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_by_id(db: AsyncIOMotorDatabase, project_id: str) -> dict | None:
    if not ObjectId.is_valid(project_id):
        return None
    return await db.projects.find_one({"_id": ObjectId(project_id)})


async def list_all(
    db: AsyncIOMotorDatabase, skip: int = 0, limit: int = 20
) -> list[dict]:
    cursor = db.projects.find().sort("created_at", -1).skip(skip).limit(limit)
    return await cursor.to_list(length=limit)


async def delete(db: AsyncIOMotorDatabase, project_id: str) -> bool:
    """Delete a project; returns True if a document was removed."""
    if not ObjectId.is_valid(project_id):
        return False
    result = await db.projects.delete_one({"_id": ObjectId(project_id)})
    return result.deleted_count == 1
