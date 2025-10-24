# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Database initialization tasks for incident management."""
import logging
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)


async def ensure_template_indexes():
    """
    Ensure all required indexes exist for the templates collection.

    This runs automatically on application startup to create indexes if they don't exist.
    Safe to call multiple times - MongoDB will skip existing indexes.
    """
    try:
        db = get_database()
        templates = db.templates

        # Index on userId for quick lookup of user's personal templates
        await templates.create_index("userId", name="idx_user_id")

        # Compound index on type and category for filtering system/personal templates by category
        await templates.create_index(
            [("type", 1), ("category", 1)],
            name="idx_type_category"
        )

        # Index on tags for tag-based filtering
        await templates.create_index("tags", name="idx_tags")

        # Index on isDeleted for filtering out deleted templates
        await templates.create_index("isDeleted", name="idx_is_deleted")

        # Compound unique index on userId + name to prevent duplicate names per user
        # Partial index only for non-deleted personal templates
        await templates.create_index(
            [("userId", 1), ("name", 1)],
            unique=True,
            partialFilterExpression={"isDeleted": False, "type": "personal"},
            name="idx_unique_user_template_name"
        )

        logger.info("✅ Template indexes verified/created")

    except Exception as e:
        logger.error(f"❌ Error ensuring template indexes: {e}")
        # Don't raise - we don't want to prevent app startup


async def ensure_incident_indexes():
    """
    Ensure all required indexes exist for incident management collections.

    This runs automatically on application startup to create indexes if they don't exist.
    Safe to call multiple times - MongoDB will skip existing indexes.
    """
    try:
        # Get the database instance
        db = get_database()

        # Security Incidents Collection Indexes
        incidents = db.security_incidents

        # Index on incident_id (unique)
        await incidents.create_index("incident_id", unique=True, name="idx_incident_id")

        # Index on status for filtering active incidents
        await incidents.create_index("status", name="idx_status")

        # Index on severity for prioritization
        await incidents.create_index("severity", name="idx_severity")

        # Index on detected_at for timeline queries
        await incidents.create_index([("detected_at", -1)], name="idx_detected_at")

        # Compound index for filtering by status and severity
        await incidents.create_index(
            [("status", 1), ("severity", 1)],
            name="idx_status_severity"
        )

        # Index on personal_data_involved for GDPR-related queries
        await incidents.create_index("personal_data_involved", name="idx_personal_data")

        # Breach Register Collection Indexes
        breaches = db.breach_register

        # Index on breach_id (unique)
        await breaches.create_index("breach_id", unique=True, name="idx_breach_id")

        # Index on notification_deadline for deadline monitoring
        await breaches.create_index(
            [("notification_deadline", 1)],
            name="idx_notification_deadline"
        )

        # Index on authority_notification_status for pending notifications
        await breaches.create_index(
            "authority_notification_status",
            name="idx_authority_status"
        )

        # Index on subject_notification_status for pending notifications
        await breaches.create_index(
            "subject_notification_status",
            name="idx_subject_status"
        )

        # Compound index for pending notifications with deadline
        await breaches.create_index(
            [
                ("authority_notification_status", 1),
                ("notification_deadline", 1)
            ],
            name="idx_pending_authority"
        )

        await breaches.create_index(
            [
                ("subject_notification_status", 1),
                ("notification_deadline", 1)
            ],
            name="idx_pending_subjects"
        )

        # Index on risk_level for risk-based filtering
        await breaches.create_index("risk_level", name="idx_risk_level")

        # Index on detected_at for timeline queries
        await breaches.create_index([("detected_at", -1)], name="idx_breach_detected_at")

        logger.info("✅ Incident management indexes verified/created")

    except Exception as e:
        logger.error(f"❌ Error ensuring incident indexes: {e}")
        # Don't raise - we don't want to prevent app startup
