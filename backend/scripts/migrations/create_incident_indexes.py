# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Create MongoDB indexes for incident and breach collections."""
import asyncio
import logging
import os
from motor.motor_asyncio import AsyncIOMotorClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def create_incident_indexes():
    """Create indexes for security_incidents and breach_register collections."""
    # Connect to MongoDB
    mongodb_url = os.getenv("MONGODB_URL", "mongodb://mongodb:27017")
    client = AsyncIOMotorClient(mongodb_url)
    db = client.serelo_db

    try:
        logger.info("✅ Connected to MongoDB successfully")

        # Security Incidents Collection Indexes
        incidents = db.security_incidents

        # Index on incident_id (unique)
        await incidents.create_index("incident_id", unique=True, name="idx_incident_id")
        logger.info("✅ Index 'idx_incident_id' created")

        # Index on status for filtering active incidents
        await incidents.create_index("status", name="idx_status")
        logger.info("✅ Index 'idx_status' created")

        # Index on severity for prioritization
        await incidents.create_index("severity", name="idx_severity")
        logger.info("✅ Index 'idx_severity' created")

        # Index on detected_at for timeline queries
        await incidents.create_index([("detected_at", -1)], name="idx_detected_at")
        logger.info("✅ Index 'idx_detected_at' created")

        # Compound index for filtering by status and severity
        await incidents.create_index(
            [("status", 1), ("severity", 1)],
            name="idx_status_severity"
        )
        logger.info("✅ Index 'idx_status_severity' created")

        # Index on personal_data_involved for GDPR-related queries
        await incidents.create_index("personal_data_involved", name="idx_personal_data")
        logger.info("✅ Index 'idx_personal_data' created")

        # Breach Register Collection Indexes
        breaches = db.breach_register

        # Index on breach_id (unique)
        await breaches.create_index("breach_id", unique=True, name="idx_breach_id")
        logger.info("✅ Index 'idx_breach_id' created")

        # Index on notification_deadline for deadline monitoring
        await breaches.create_index(
            [("notification_deadline", 1)],
            name="idx_notification_deadline"
        )
        logger.info("✅ Index 'idx_notification_deadline' created")

        # Index on authority_notification_status for pending notifications
        await breaches.create_index(
            "authority_notification_status",
            name="idx_authority_status"
        )
        logger.info("✅ Index 'idx_authority_status' created")

        # Index on subject_notification_status for pending notifications
        await breaches.create_index(
            "subject_notification_status",
            name="idx_subject_status"
        )
        logger.info("✅ Index 'idx_subject_status' created")

        # Compound index for pending notifications with deadline
        await breaches.create_index(
            [
                ("authority_notification_status", 1),
                ("notification_deadline", 1)
            ],
            name="idx_pending_authority"
        )
        logger.info("✅ Index 'idx_pending_authority' created")

        await breaches.create_index(
            [
                ("subject_notification_status", 1),
                ("notification_deadline", 1)
            ],
            name="idx_pending_subjects"
        )
        logger.info("✅ Index 'idx_pending_subjects' created")

        # Index on risk_level for risk-based filtering
        await breaches.create_index("risk_level", name="idx_risk_level")
        logger.info("✅ Index 'idx_risk_level' created")

        # Index on detected_at for timeline queries
        await breaches.create_index([("detected_at", -1)], name="idx_breach_detected_at")
        logger.info("✅ Index 'idx_breach_detected_at' created")

        logger.info("\n✅ All incident management indexes created successfully!")

        # Verify indexes
        logger.info("\n📋 Verifying indexes...")
        incident_indexes = await incidents.list_indexes().to_list(None)
        logger.info(f"  Security Incidents: {len(incident_indexes)} indexes")

        breach_indexes = await breaches.list_indexes().to_list(None)
        logger.info(f"  Breach Register: {len(breach_indexes)} indexes")

    except Exception as e:
        logger.error(f"❌ Error creating indexes: {e}")
        raise
    finally:
        client.close()
        logger.info("✅ MongoDB connection closed")


if __name__ == "__main__":
    asyncio.run(create_incident_indexes())
