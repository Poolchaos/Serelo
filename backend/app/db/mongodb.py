# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""MongoDB async client setup and database utilities."""
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ServerSelectionTimeoutError

from app.core.config import settings

# Global database client and database instances
_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo() -> None:
    """Establish connection to MongoDB.

    Called during application startup to initialize the database connection.
    """
    global _client, _database

    try:
        _client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000
        )

        # Verify connection by pinging the server
        await _client.admin.command("ping")

        _database = _client[settings.MONGODB_DB_NAME]

        # Create indexes
        await _create_indexes()

        print(f"✅ Connected to MongoDB: {settings.MONGODB_DB_NAME}")
    except ServerSelectionTimeoutError as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        raise


async def close_mongo_connection() -> None:
    """Close MongoDB connection.

    Called during application shutdown to cleanly close the database connection.
    """
    global _client, _database

    if _client:
        _client.close()
        _client = None
        _database = None
        print("✅ Closed MongoDB connection")


def get_database() -> AsyncIOMotorDatabase:
    """Get the MongoDB database instance.

    Returns:
        AsyncIOMotorDatabase instance

    Raises:
        RuntimeError: If database is not initialized
    """
    if _database is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongo() first.")
    return _database


async def _create_indexes() -> None:
    """Create database indexes for optimal query performance.

    This ensures efficient lookups for common queries.
    Handles duplicate key errors gracefully when indexes already exist with data.
    """
    from pymongo.errors import DuplicateKeyError

    db = get_database()

    # Users collection indexes
    try:
        await db.users.create_index("email", unique=True)
    except DuplicateKeyError:
        # Index already exists with duplicate data - drop and recreate is not safe
        # Log and continue (index likely already exists)
        print("⚠️  Email index already exists or has duplicate data, skipping...")

    # Projects collection indexes
    await db.projects.create_index([("userId", 1), ("createdAt", -1)])
    await db.projects.create_index("name")

    # Sources collection indexes
    await db.sources.create_index([("projectId", 1), ("createdAt", -1)])
    await db.sources.create_index("userId")

    # Posts collection indexes
    await db.posts.create_index([("projectId", 1), ("createdAt", -1)])
    await db.posts.create_index("userId")
    await db.posts.create_index("slug")

    # Link checks collection indexes
    await db.link_checks.create_index("url", unique=True)
    await db.link_checks.create_index("lastChecked")

    # Jobs collection indexes
    await db.jobs.create_index([("userId", 1), ("createdAt", -1)])
    await db.jobs.create_index("celeryTaskId")
    await db.jobs.create_index("status")
    # S1-05: Compound index for active-job guard query (projectId, userId, status, jobType)
    await db.jobs.create_index(
        [("projectId", 1), ("userId", 1), ("status", 1), ("jobType", 1)],
        name="idx_jobs_active_guard",
        background=True
    )

    # Organizations collection indexes
    await db.organizations.create_index("slug", unique=True)
    await db.organizations.create_index([("createdBy", 1), ("createdAt", -1)])

    # Organization members collection indexes
    await db.organization_members.create_index([("organizationId", 1), ("userId", 1)], unique=True)
    await db.organization_members.create_index("userId")
    await db.organization_members.create_index([("organizationId", 1), ("role", 1)])

    # Organization invitations collection indexes
    await db.organization_invitations.create_index("token", unique=True)
    await db.organization_invitations.create_index([("organizationId", 1), ("status", 1)])
    await db.organization_invitations.create_index([("email", 1), ("organizationId", 1)])
    await db.organization_invitations.create_index("expiresAt")

    # Audit logs collection indexes (may conflict with existing indexes from audit_log_service)
    try:
        await db.audit_logs.create_index([("organizationId", 1), ("createdAt", -1)])
    except Exception:
        pass  # Index may already exist from audit_log_service

    try:
        await db.audit_logs.create_index([("userId", 1), ("createdAt", -1)])
    except Exception:
        pass  # Index may already exist

    try:
        await db.audit_logs.create_index("action")
    except Exception:
        pass  # Index may already exist with different name (action_index)

    # Prompt templates collection indexes (Release 3.0)
    await db.prompt_templates.create_index([("userId", 1), ("createdAt", -1)])
    await db.prompt_templates.create_index([("organizationId", 1), ("createdAt", -1)])
    await db.prompt_templates.create_index([("scope", 1), ("is_active", 1)])
    await db.prompt_templates.create_index([("llm_provider", 1), ("is_active", 1)])
    await db.prompt_templates.create_index("tags")
    # Unique constraint: name must be unique within scope+owner
    await db.prompt_templates.create_index(
        [("name", 1), ("scope", 1), ("userId", 1)],
        unique=True,
        partialFilterExpression={"scope": "user", "is_active": True}
    )
    await db.prompt_templates.create_index(
        [("name", 1), ("scope", 1), ("organizationId", 1)],
        unique=True,
        partialFilterExpression={"scope": "organization", "is_active": True}
    )

    print("✅ Database indexes created")
async def check_database_health() -> bool:
    """Check if database connection is healthy.

    Returns:
        True if database is accessible, False otherwise
    """
    global _client

    if _client is None:
        return False

    try:
        await _client.admin.command("ping")
        return True
    except Exception:
        return False
