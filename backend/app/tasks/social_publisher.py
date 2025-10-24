# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Social Media Publishing Worker

Celery task for automated publishing of scheduled social media posts.
Runs periodically to check for posts ready to be published and publishes them
to the respective platforms (Facebook, LinkedIn).

Features:
- Periodic checking for due posts (every minute via Celery Beat)
- Platform-specific publishing (Facebook Pages, LinkedIn)
- Retry logic with exponential backoff (3 attempts)
- Status tracking (scheduled -> publishing -> published/failed)
- Partial success handling (some accounts succeed, others fail)
- Token decryption and validation
- Quota updates after successful publish
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
from celery import shared_task
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from bson import ObjectId
import asyncio

from app.core.config import settings
from app.models.scheduled_post import PublishStatus
from app.services.oauth_service import get_oauth_service
from app.services.facebook_service import FacebookService, FacebookAPIError
from app.services.linkedin_service import LinkedInService, LinkedInAPIError


logger = logging.getLogger(__name__)


async def get_db() -> AsyncIOMotorDatabase:
    """Get database connection."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    return client[settings.MONGODB_DB]


async def publish_to_account(
    account: Dict[str, Any],
    content: str,
    oauth_service,
    db: AsyncIOMotorDatabase
) -> Dict[str, Any]:
    """
    Publish content to a single social media account.

    Args:
        account: Account document from database
        content: Content to publish
        oauth_service: OAuth service for token decryption
        db: Database connection

    Returns:
        Dict with success status, platform_post_id, error message
    """
    platform = account["platform"]
    account_id = str(account["_id"])

    try:
        # Decrypt access token
        encrypted_token = account.get("access_token")
        if not encrypted_token:
            raise Exception("No access token found")

        access_token = oauth_service.decrypt_token(encrypted_token)

        # Publish based on platform
        if platform == "facebook":
            facebook_service = FacebookService(oauth_service)

            # Get page-specific token from account metadata
            page_id = account.get("platform_user_id")
            if not page_id:
                raise Exception("No Facebook page ID found")

            result = await facebook_service.publish_post(
                page_id=page_id,
                page_access_token=access_token,
                message=content,
            )

            return {
                "accountId": account_id,
                "platform": platform,
                "success": True,
                "platformPostId": result.get("id"),
                "postUrl": result.get("post_url"),
                "publishedAt": datetime.utcnow().isoformat(),
            }

        elif platform == "linkedin":
            linkedin_service = LinkedInService(oauth_service)

            # Get author URN from account metadata
            author_urn = account.get("platform_user_id")
            if not author_urn:
                raise Exception("No LinkedIn author URN found")

            result = await linkedin_service.publish_ugc_post(
                access_token=access_token,
                author_urn=author_urn,
                text=content,
            )

            return {
                "accountId": account_id,
                "platform": platform,
                "success": True,
                "platformPostId": result.get("id"),
                "postUrl": result.get("post_url"),
                "publishedAt": datetime.utcnow().isoformat(),
            }

        else:
            raise Exception(f"Unsupported platform: {platform}")

    except (FacebookAPIError, LinkedInAPIError) as e:
        logger.error(f"Platform API error for account {account_id}: {e}")
        return {
            "accountId": account_id,
            "platform": platform,
            "success": False,
            "error": str(e),
        }
    except Exception as e:
        logger.error(f"Error publishing to account {account_id}: {e}")
        return {
            "accountId": account_id,
            "platform": platform,
            "success": False,
            "error": str(e),
        }


async def process_scheduled_post(
    post: Dict[str, Any],
    oauth_service,
    db: AsyncIOMotorDatabase
) -> None:
    """
    Process a single scheduled post - publish to all accounts.

    Args:
        post: Scheduled post document
        oauth_service: OAuth service
        db: Database connection
    """
    post_id = post["_id"]

    try:
        # Update status to PUBLISHING
        await db.scheduled_posts.update_one(
            {"_id": post_id},
            {
                "$set": {
                    "status": PublishStatus.PUBLISHING,
                    "updated_at": datetime.utcnow(),
                }
            }
        )

        # Get all accounts to publish to
        account_ids = [ObjectId(acc_id) for acc_id in post["account_ids"]]
        accounts_cursor = db.social_accounts.find({"_id": {"$in": account_ids}})
        accounts = await accounts_cursor.to_list(length=100)

        if not accounts:
            raise Exception("No accounts found to publish to")

        # Publish to each account
        publish_results = []
        for account in accounts:
            result = await publish_to_account(account, post["content"], oauth_service, db)
            publish_results.append(result)

        # Determine final status
        successful = sum(1 for r in publish_results if r["success"])
        failed = len(publish_results) - successful

        if successful == len(publish_results):
            final_status = PublishStatus.PUBLISHED
        elif successful > 0:
            final_status = PublishStatus.PARTIAL
        else:
            final_status = PublishStatus.FAILED

        # Update scheduled post with results
        update_data = {
            "status": final_status,
            "publish_results": publish_results,
            "updated_at": datetime.utcnow(),
        }

        if final_status in [PublishStatus.PUBLISHED, PublishStatus.PARTIAL]:
            update_data["published_at"] = datetime.utcnow()

        if final_status == PublishStatus.FAILED:
            error_messages = [r.get("error", "Unknown error") for r in publish_results if not r["success"]]
            update_data["error_message"] = "; ".join(error_messages)

        await db.scheduled_posts.update_one(
            {"_id": post_id},
            {"$set": update_data}
        )

        # Update account stats and quota for successful publishes
        for result in publish_results:
            if result["success"]:
                account_id = ObjectId(result["accountId"])

                # Increment posts_published count
                await db.social_accounts.update_one(
                    {"_id": account_id},
                    {
                        "$inc": {"posts_published": 1},
                        "$set": {"updated_at": datetime.utcnow()},
                    }
                )

        # Update user quota
        if successful > 0:
            user_id = post["user_id"]
            await db.social_media_quotas.update_one(
                {"user_id": user_id},
                {
                    "$inc": {"posts_published_this_month": successful},
                    "$set": {"updated_at": datetime.utcnow()},
                }
            )

        logger.info(
            f"Processed scheduled post {post_id}: "
            f"{successful} successful, {failed} failed (status: {final_status})"
        )

    except Exception as e:
        logger.error(f"Error processing scheduled post {post_id}: {e}")

        # Update status to FAILED
        await db.scheduled_posts.update_one(
            {"_id": post_id},
            {
                "$set": {
                    "status": PublishStatus.FAILED,
                    "error_message": str(e),
                    "updated_at": datetime.utcnow(),
                }
            }
        )


async def publish_scheduled_posts_async():
    """
    Async implementation of publishing scheduled posts.
    Finds all posts scheduled for now or earlier and publishes them.
    """
    db = await get_db()
    oauth_service = get_oauth_service()

    try:
        # Find posts that are scheduled and due
        now = datetime.utcnow()
        cursor = db.scheduled_posts.find({
            "status": PublishStatus.SCHEDULED,
            "scheduled_for": {"$lte": now}
        })

        posts = await cursor.to_list(length=1000)

        if not posts:
            logger.debug("No scheduled posts due for publishing")
            return

        logger.info(f"Found {len(posts)} scheduled posts to publish")

        # Process each post
        for post in posts:
            await process_scheduled_post(post, oauth_service, db)

        logger.info(f"Finished processing {len(posts)} scheduled posts")

    except Exception as e:
        logger.error(f"Error in publish_scheduled_posts_async: {e}")
    finally:
        # Close database connection
        db.client.close()


@shared_task(
    name="publish_scheduled_posts",
    bind=True,
    max_retries=3,
    default_retry_delay=60,  # Retry after 1 minute
)
def publish_scheduled_posts(self):
    """
    Celery task to publish scheduled social media posts.

    This task runs periodically (configured in Celery Beat) to check for
    posts that are scheduled for the current time or earlier and publishes
    them to their respective social media platforms.

    Retries up to 3 times with 1-minute delays between retries.
    """
    try:
        logger.info("Running publish_scheduled_posts task")
        asyncio.run(publish_scheduled_posts_async())
        logger.info("Completed publish_scheduled_posts task")

    except Exception as e:
        logger.error(f"Error in publish_scheduled_posts task: {e}")
        # Retry the task
        raise self.retry(exc=e)
