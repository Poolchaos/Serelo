# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Template versioning service for maintaining template history."""
import logging
from datetime import datetime
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


async def save_template_version(
    db: AsyncIOMotorDatabase,
    template_id: str,
    template_data: dict,
    version: int
) -> bool:
    """
    Save a version of a template to the template_versions collection.

    Args:
        db: Database connection
        template_id: ID of the template
        template_data: Complete template data to archive
        version: Version number

    Returns:
        True if version was saved successfully
    """
    try:
        version_doc = {
            "templateId": ObjectId(template_id),
            "version": version,
            "name": template_data.get("name"),
            "description": template_data.get("description"),
            "category": template_data.get("category"),
            "tags": template_data.get("tags", []),
            "type": template_data.get("type"),
            "structure": template_data.get("structure"),
            "userId": template_data.get("userId"),
            "createdAt": datetime.utcnow()
        }

        # Upsert to prevent duplicate versions
        await db.template_versions.update_one(
            {
                "templateId": ObjectId(template_id),
                "version": version
            },
            {"$set": version_doc},
            upsert=True
        )

        logger.info(f"Saved template version: template_id={template_id}, version={version}")
        return True

    except Exception as e:
        logger.error(f"Failed to save template version: {e}")
        return False


async def fetch_template_by_version(
    db: AsyncIOMotorDatabase,
    template_id: str,
    version: int
) -> Optional[dict]:
    """
    Fetch a specific version of a template.

    First checks the current templates collection (for current version),
    then falls back to template_versions collection (for historical versions).

    Args:
        db: Database connection
        template_id: Template ID
        version: Version number to fetch

    Returns:
        Template document if found, None otherwise
    """
    try:
        # First check current template (most common case)
        current_template = await db.templates.find_one({"_id": ObjectId(template_id)})

        if current_template and current_template.get("version") == version:
            # Current version requested
            logger.debug(f"Fetched current template version: {template_id} v{version}")
            return current_template

        # Fetch from version history
        historical_version = await db.template_versions.find_one({
            "templateId": ObjectId(template_id),
            "version": version
        })

        if historical_version:
            logger.debug(f"Fetched historical template version: {template_id} v{version}")
            # Add _id for compatibility with code expecting template format
            historical_version["_id"] = historical_version["templateId"]
            return historical_version

        logger.warning(f"Template version not found: template_id={template_id}, version={version}")
        return None

    except Exception as e:
        logger.error(f"Error fetching template version: {e}")
        return None


async def get_template_version_history(
    db: AsyncIOMotorDatabase,
    template_id: str,
    limit: int = 10
) -> list:
    """
    Get version history for a template.

    Args:
        db: Database connection
        template_id: Template ID
        limit: Maximum number of versions to return

    Returns:
        List of version documents, newest first
    """
    try:
        cursor = db.template_versions.find(
            {"templateId": ObjectId(template_id)}
        ).sort("version", -1).limit(limit)

        versions = await cursor.to_list(length=limit)

        logger.debug(f"Retrieved {len(versions)} versions for template {template_id}")
        return versions

    except Exception as e:
        logger.error(f"Error fetching template version history: {e}")
        return []
