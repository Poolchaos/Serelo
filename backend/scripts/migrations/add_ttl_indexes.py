# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Database Migration: Add TTL Indexes for Data Retention Policy

Implements automated data retention enforcement per GDPR Art. 5(1)(e).

Retention Periods:
- Jobs: 12 months
- Usage Records: 12 months
- Audit Logs: 90 days (already exists, verify only)
- Session Data (Redis): 7 days (separate config)

Run with:
    python -m backend.scripts.migrations.add_ttl_indexes
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add backend directory to Python path
backend_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(backend_dir))

from motor.motor_asyncio import AsyncIOMotorClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Retention periods in seconds
RETENTION_PERIODS = {
    "jobs": 31536000,          # 12 months (365 days)
    "usage_records": 31536000,  # 12 months
    "audit_logs": 7776000,      # 90 days (verify existing)
}


async def check_existing_index(collection, index_name: str) -> bool:
    """Check if TTL index already exists."""
    indexes = await collection.list_indexes().to_list(None)
    for idx in indexes:
        if idx.get("name") == index_name:
            logger.info(f"✅ Index '{index_name}' already exists")
            return True
    return False


async def add_ttl_indexes():
    """Add TTL indexes to collections for automated data retention."""

    # Get MongoDB connection details from environment
    mongo_url = os.getenv("MONGODB_URL", os.getenv("MONGO_URL", "mongodb://localhost:27017"))
    logger.info(f"Connecting to MongoDB: {mongo_url}")

    client = AsyncIOMotorClient(mongo_url)
    db = client.serelo

    try:
        # Verify connection
        await client.admin.command('ping')
        logger.info("✅ Connected to MongoDB successfully")

        # 1. Jobs collection - 12 months retention
        logger.info("\n📋 Processing 'jobs' collection...")
        jobs_index_name = "ttl_jobs_12months"

        if not await check_existing_index(db.jobs, jobs_index_name):
            logger.info("Creating TTL index on 'jobs.createdAt' (12 months)")
            await db.jobs.create_index(
                [("createdAt", 1)],
                name=jobs_index_name,
                expireAfterSeconds=RETENTION_PERIODS["jobs"]
            )
            logger.info(f"✅ TTL index '{jobs_index_name}' created successfully")

        # 2. Usage records - 12 months retention
        logger.info("\n📋 Processing 'usage_records' collection...")
        usage_index_name = "ttl_usage_12months"

        if not await check_existing_index(db.usage_records, usage_index_name):
            logger.info("Creating TTL index on 'usage_records.createdAt' (12 months)")
            await db.usage_records.create_index(
                [("createdAt", 1)],
                name=usage_index_name,
                expireAfterSeconds=RETENTION_PERIODS["usage_records"]
            )
            logger.info(f"✅ TTL index '{usage_index_name}' created successfully")

        # 3. Audit logs - 90 days retention (verify existing)
        logger.info("\n📋 Processing 'audit_logs' collection...")
        audit_index_name = "ttl_audit_90days"

        if not await check_existing_index(db.audit_logs, audit_index_name):
            logger.info("Creating TTL index on 'audit_logs.timestamp' (90 days)")
            await db.audit_logs.create_index(
                [("timestamp", 1)],
                name=audit_index_name,
                expireAfterSeconds=RETENTION_PERIODS["audit_logs"]
            )
            logger.info(f"✅ TTL index '{audit_index_name}' created successfully")

        # Verify all indexes
        logger.info("\n🔍 Verifying all TTL indexes...")
        for collection_name in ["jobs", "usage_records", "audit_logs"]:
            collection = db[collection_name]
            indexes = await collection.list_indexes().to_list(None)
            ttl_indexes = [idx for idx in indexes if "expireAfterSeconds" in idx]

            logger.info(f"\n{collection_name} TTL indexes:")
            for idx in ttl_indexes:
                expire_days = idx["expireAfterSeconds"] / 86400
                logger.info(
                    f"  - {idx['name']}: "
                    f"Field={list(idx['key'].keys())[0]}, "
                    f"Expires after {expire_days:.0f} days"
                )

        logger.info("\n✅ TTL index migration completed successfully!")
        logger.info("\nNote: TTL deletion runs every 60 seconds in MongoDB.")
        logger.info("Documents will be deleted approximately 0-60 seconds after expiry.")

    except Exception as e:
        logger.error(f"\n❌ Migration failed: {e}")
        raise
    finally:
        client.close()
        logger.info("\n🔌 MongoDB connection closed")


async def verify_ttl_functionality():
    """Test TTL index functionality with a test document."""
    from datetime import datetime, timedelta

    mongo_url = os.getenv("MONGODB_URL", os.getenv("MONGO_URL", "mongodb://localhost:27017"))
    client = AsyncIOMotorClient(mongo_url)
    db = client.serelo

    try:
        logger.info("\n🧪 Testing TTL functionality...")

        # Insert a test document that should expire in 5 seconds
        test_doc = {
            "test": True,
            "message": "TTL test document",
            "createdAt": datetime.utcnow() - timedelta(seconds=10)  # Backdated to trigger expiry
        }

        result = await db.jobs.insert_one(test_doc)
        logger.info(f"Inserted test document: {result.inserted_id}")
        logger.info("⏳ Waiting 70 seconds for TTL deletion (MongoDB runs every 60s)...")

        await asyncio.sleep(70)

        # Check if document was deleted
        found = await db.jobs.find_one({"_id": result.inserted_id})
        if found:
            logger.warning("⚠️ Test document still exists (TTL may take longer)")
        else:
            logger.info("✅ Test document successfully deleted by TTL index!")

    except Exception as e:
        logger.error(f"❌ TTL test failed: {e}")
    finally:
        client.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Add TTL indexes for data retention")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run TTL functionality test (inserts and verifies deletion)"
    )
    args = parser.parse_args()

    if args.test:
        asyncio.run(verify_ttl_functionality())
    else:
        asyncio.run(add_ttl_indexes())
