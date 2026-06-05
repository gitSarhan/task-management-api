"""Database operations for the `users` collection."""
from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.core.security import hash_password
from app.models.user import UserCreate


async def get_by_email(db: AsyncIOMotorDatabase, email: str) -> dict | None:
    return await db.users.find_one({"email": email.lower()})


async def get_by_id(db: AsyncIOMotorDatabase, user_id: str) -> dict | None:
    if not ObjectId.is_valid(user_id):
        return None
    return await db.users.find_one({"_id": ObjectId(user_id)})


async def create(db: AsyncIOMotorDatabase, data: UserCreate) -> dict:
    """Insert a new user. Raises DuplicateKeyError if the email exists."""
    doc = {
        "name": data.name,
        "email": data.email.lower(),
        "password": hash_password(data.password),
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = await db.users.insert_one(doc)
    except DuplicateKeyError:
        raise
    doc["_id"] = result.inserted_id
    return doc
