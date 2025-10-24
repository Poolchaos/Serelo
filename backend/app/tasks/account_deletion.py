# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Scheduled Account Deletion Task

Celery Beat task to process accounts scheduled for permanent deletion.
Runs daily at 3 AM UTC.
"""

import logging
from celery import shared_task
from app.db.mongodb import get_database
from app.services.account_deletion_service import AccountDeletionService

logger = logging.getLogger(__name__)


@shared_task(name="process_scheduled_deletions", bind=True)
def process_scheduled_deletions(self):
    """
    Process all accounts scheduled for deletion.

    Scheduled via Celery Beat (daily at 3 AM UTC).
    """
    logger.info("Starting scheduled account deletion processing")

    try:
        db = get_database()
        deletion_service = AccountDeletionService(db)

        # Note: Running async function in sync context
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            deletion_service.process_scheduled_deletions()
        )
        loop.close()

        logger.info(
            f"Scheduled deletion processing complete: "
            f"Total={result['total']}, Succeeded={result['succeeded']}, Failed={result['failed']}"
        )

        return {
            "status": "completed",
            "result": result
        }

    except Exception as e:
        logger.error(f"Scheduled deletion task failed: {e}")
        raise self.retry(exc=e, countdown=300, max_retries=3)  # Retry after 5 minutes
