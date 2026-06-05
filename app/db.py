"""MongoDB connection management and index setup.

A single AsyncIOMotorClient is created on application startup and closed on
shutdown. Collections are exposed as module-level accessors so CRUD modules
can import them lazily.
"""
import logging

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings

logger = logging.getLogger("app.db")


class _Mongo:
    client: AsyncIOMotorClient | None = None
    db: AsyncIOMotorDatabase | None = None


mongo = _Mongo()


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database handle (raises if not connected)."""
    if mongo.db is None:
        raise RuntimeError("Database is not initialised. Did startup run?")
    return mongo.db


async def connect_to_mongo() -> None:
    """Open the Motor client and create indexes. Called on startup."""
    logger.info("Connecting to MongoDB at %s", settings.mongo_uri)
    mongo.client = AsyncIOMotorClient(settings.mongo_uri)
    mongo.db = mongo.client[settings.mongo_db]
    # Fail fast if the server is unreachable.
    await mongo.client.admin.command("ping")
    await _create_indexes(mongo.db)
    logger.info("MongoDB connected; database=%s", settings.mongo_db)


async def close_mongo_connection() -> None:
    """Close the Motor client. Called on shutdown."""
    if mongo.client is not None:
        mongo.client.close()
        logger.info("MongoDB connection closed")


async def _create_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create indexes used for uniqueness and query performance."""
    # Unique email so registration cannot create duplicates.
    await db.users.create_index("email", unique=True)

    # Indexes on the task fields we filter by.
    await db.tasks.create_index("status")
    await db.tasks.create_index("assignee")
    await db.tasks.create_index("due_date")
    await db.tasks.create_index("project_id")

    # Helpful for listing projects a user owns / belongs to.
    await db.projects.create_index("owner")
    await db.projects.create_index("members")
    logger.info("Indexes ensured")
