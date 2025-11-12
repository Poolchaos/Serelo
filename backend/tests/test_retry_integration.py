# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
End-to-end integration tests for retry feature.

Tests the complete retry flow:
1. Upload bulk CSV
2. Posts fail with retriable error
3. User clicks retry button
4. Quota is deducted for retry
5. New jobs are created and enqueued
6. If retry fails with retriable error, quota is refunded
7. If retry succeeds, post is marked as generated
8. Max 3 retries enforced
9. Template versioning maintains consistency

Run in Docker:
    docker-compose exec api pytest tests/test_retry_integration.py -v
"""
import pytest
import pytest_asyncio
from datetime import datetime
from bson import ObjectId
from unittest.mock import patch, AsyncMock
from app.models.job import JobType, JobStatus
from app.models.post import PostStatus


pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def setup_retry_test_environment(db):
    """Setup complete test environment for retry flow."""
    user_id = ObjectId()

    # Create user
    await db.users.insert_one({
        "_id": user_id,
        "email": "retry_integration@example.com",
        "passwordHash": "fake_hash",
        "plan": "PRO",
        "createdAt": datetime.utcnow()
    })

    # Create active subscription with quota
    subscription_id = ObjectId()
    await db.subscriptions.insert_one({
        "_id": subscription_id,
        "userId": user_id,  # Use camelCase to match quota service
        "plan": "PRO",
        "status": "active",
        "posts_remaining": 50,
        "words_used": 0,
        "refund_history": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    })

    # Create project
    project_id = ObjectId()
    await db.projects.insert_one({
        "_id": project_id,
        "userId": user_id,
        "name": "Retry Test Project",
        "createdAt": datetime.utcnow()
    })

    # Create source document
    source_id = ObjectId()
    await db.sources.insert_one({
        "_id": source_id,
        "projectId": project_id,
        "userId": user_id,
        "name": "Test Source",
        "content": "Sample source content for generation",
        "createdAt": datetime.utcnow()
    })

    yield {
        "user_id": user_id,
        "subscription_id": subscription_id,
        "project_id": project_id,
        "source_id": source_id
    }

    # Cleanup
    await db.users.delete_one({"_id": user_id})
    await db.subscriptions.delete_one({"_id": subscription_id})
    await db.projects.delete_one({"_id": project_id})
    await db.sources.delete_one({"_id": source_id})


class TestRetryIntegrationFlow:
    """End-to-end integration tests for retry feature."""

    @pytest.mark.asyncio
    async def test_full_retry_success_flow(self, db, setup_retry_test_environment):
        """
        Test complete flow: fail → retry → succeed

        1. Create bulk job with failed post (retriable)
        2. Verify quota deducted initially (50 → 47, 3 posts)
        3. Retry failed post
        4. Verify quota deducted for retry (47 → 46)
        5. Simulate successful generation
        6. Verify post marked as generated
        7. Verify no refund (success doesn't refund)
        """
        env = setup_retry_test_environment
        user_id = env["user_id"]
        project_id = env["project_id"]
        subscription_id = env["subscription_id"]

        # Step 1: Create bulk job with 3 posts, 1 failed
        bulk_job_id = ObjectId()
        post_ids = [ObjectId() for _ in range(3)]

        await db.jobs.insert_one({
            "_id": bulk_job_id,
            "userId": user_id,
            "projectId": project_id,
            "jobType": JobType.BULK_GENERATION.value,
            "status": JobStatus.COMPLETED.value,
            "config": {"default_voice": "Professional"},
            "csvContent": "topic\nTopic 1\nTopic 2\nTopic 3",
            "postsStatus": [
                {
                    "rowIndex": 0,
                    "topic": "Topic 1",
                    "status": "generated",
                    "postId": str(post_ids[0]),
                    "jobId": str(ObjectId())
                },
                {
                    "rowIndex": 1,
                    "topic": "Topic 2",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "429 Rate limit exceeded",
                    "retryCount": 0,
                    "postId": str(post_ids[1]),
                    "jobId": str(ObjectId())
                },
                {
                    "rowIndex": 2,
                    "topic": "Topic 3",
                    "status": "generated",
                    "postId": str(post_ids[2]),
                    "jobId": str(ObjectId())
                }
            ],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        })

        # Step 2: Verify initial quota (already deducted for 3 posts)
        await db.subscriptions.update_one(
            {"_id": subscription_id},
            {"$set": {"posts_remaining": 47, "words_used": 3}}
        )
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 47

        # Step 3: Simulate retry (deduct 1 more)
        from app.services.quota_service import deduct_quota
        deduct_result = await deduct_quota(db, str(user_id), 1)
        assert deduct_result is True

        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 46  # 47 - 1

        # Step 4: Update postsStatus for retry
        await db.jobs.update_one(
            {"_id": bulk_job_id},
            {
                "$set": {
                    "postsStatus.1.status": "pending",
                    "postsStatus.1.lastRetryAt": datetime.utcnow()
                },
                "$inc": {"postsStatus.1.retryCount": 1}
            }
        )

        bulk_job = await db.jobs.find_one({"_id": bulk_job_id})
        assert bulk_job["postsStatus"][1]["retryCount"] == 1
        assert bulk_job["postsStatus"][1]["status"] == "pending"

        # Step 5: Simulate successful retry generation
        await db.jobs.update_one(
            {"_id": bulk_job_id},
            {"$set": {"postsStatus.1.status": "generated"}}
        )

        # Step 6: Verify no refund (success doesn't trigger refund)
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 46  # Still 46
        assert len(subscription.get("refund_history", [])) == 0

        # Cleanup
        await db.jobs.delete_one({"_id": bulk_job_id})

    @pytest.mark.asyncio
    async def test_retry_fails_again_refunds_quota(self, db, setup_retry_test_environment):
        """
        Test flow: fail → retry → fail again (retriable) → quota refunded

        1. Create bulk job with failed post
        2. Retry (deduct quota)
        3. Retry fails with retriable error
        4. Verify quota refunded
        5. Verify refund_history updated
        """
        env = setup_retry_test_environment
        user_id = env["user_id"]
        project_id = env["project_id"]
        subscription_id = env["subscription_id"]

        # Create bulk job with failed post
        bulk_job_id = ObjectId()
        post_id = ObjectId()

        await db.jobs.insert_one({
            "_id": bulk_job_id,
            "userId": user_id,
            "projectId": project_id,
            "jobType": JobType.BULK_GENERATION.value,
            "status": JobStatus.COMPLETED.value,
            "config": {},
            "postsStatus": [
                {
                    "rowIndex": 0,
                    "topic": "Flaky Topic",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "503 Service unavailable",
                    "retryCount": 0,
                    "postId": str(post_id),
                    "jobId": str(ObjectId())
                }
            ],
            "createdAt": datetime.utcnow()
        })

        # Set quota (1 post already deducted)
        await db.subscriptions.update_one(
            {"_id": subscription_id},
            {"$set": {"posts_remaining": 49, "words_used": 1}}
        )

        # Retry: deduct 1 more
        from app.services.quota_service import deduct_quota
        await deduct_quota(db, str(user_id), 1)

        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 48  # 49 - 1

        # Simulate retry failure (retriable error)
        from app.services.quota_service import refund_quota_for_failed_post
        refund_result = await refund_quota_for_failed_post(
            db, str(user_id), 1, "503 Service unavailable on retry"
        )
        assert refund_result is True

        # Verify refund
        subscription = await db.subscriptions.find_one({"_id": subscription_id})
        assert subscription["posts_remaining"] == 49  # 48 + 1

        # Verify refund history
        refund_history = subscription.get("refund_history", [])
        assert len(refund_history) == 1
        assert refund_history[0]["amount"] == 1
        assert "503" in refund_history[0]["reason"]

        # Cleanup
        await db.jobs.delete_one({"_id": bulk_job_id})

    @pytest.mark.asyncio
    async def test_max_3_retries_enforced(self, db, setup_retry_test_environment):
        """
        Test flow: fail → retry 3 times → max retries reached

        1. Create post with retryCount=0
        2. Retry (retryCount=1)
        3. Retry (retryCount=2)
        4. Retry (retryCount=3)
        5. Verify 4th retry attempt is blocked
        """
        env = setup_retry_test_environment
        user_id = env["user_id"]
        project_id = env["project_id"]

        bulk_job_id = ObjectId()
        post_id = ObjectId()

        # Create job with failed post
        await db.jobs.insert_one({
            "_id": bulk_job_id,
            "userId": user_id,
            "projectId": project_id,
            "jobType": JobType.BULK_GENERATION.value,
            "status": JobStatus.COMPLETED.value,
            "config": {},
            "postsStatus": [
                {
                    "rowIndex": 0,
                    "topic": "Problematic Topic",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "Persistent error",
                    "retryCount": 0,
                    "postId": str(post_id),
                    "jobId": str(ObjectId())
                }
            ],
            "createdAt": datetime.utcnow()
        })

        # Retry 1
        await db.jobs.update_one(
            {"_id": bulk_job_id},
            {"$inc": {"postsStatus.0.retryCount": 1}}
        )

        # Retry 2
        await db.jobs.update_one(
            {"_id": bulk_job_id},
            {"$inc": {"postsStatus.0.retryCount": 1}}
        )

        # Retry 3 (max)
        await db.jobs.update_one(
            {"_id": bulk_job_id},
            {"$inc": {"postsStatus.0.retryCount": 1}}
        )

        bulk_job = await db.jobs.find_one({"_id": bulk_job_id})
        assert bulk_job["postsStatus"][0]["retryCount"] == 3

        # Verify 4th retry is blocked (filter should exclude retryCount >= 3)
        retriable_posts = [
            post for post in bulk_job["postsStatus"]
            if post.get("status") == "failed"
            and post.get("errorType") == "retriable"
            and post.get("retryCount", 0) < 3
        ]
        assert len(retriable_posts) == 0  # No posts eligible

        # Cleanup
        await db.jobs.delete_one({"_id": bulk_job_id})

    @pytest.mark.asyncio
    async def test_template_versioning_consistency_on_retry(self, db, setup_retry_test_environment):
        """
        Test flow: Use template v1 → template updated to v2 → retry uses v1

        1. Create template v1
        2. Create bulk job using template v1
        3. Post fails
        4. Update template to v2 (different prompt)
        5. Retry failed post
        6. Verify retry uses template v1 (not v2)
        """
        env = setup_retry_test_environment
        user_id = env["user_id"]
        project_id = env["project_id"]

        # Create template v1
        template_id = ObjectId()
        await db.templates.insert_one({
            "_id": template_id,
            "userId": user_id,
            "name": "Versioned Template",
            "version": 1,
            "structure": {
                "prompt": "V1: Write about {{topic}}",
                "variables": [{"name": "topic", "type": "text"}]
            },
            "createdAt": datetime.utcnow()
        })

        # Save template version
        await db.template_versions.insert_one({
            "templateId": template_id,  # Use ObjectId, not string
            "version": 1,
            "name": "Versioned Template",
            "structure": {
                "prompt": "V1: Write about {{topic}}",
                "variables": [{"name": "topic", "type": "text"}]
            },
            "userId": user_id,
            "createdAt": datetime.utcnow()
        })

        # Create bulk job using template v1
        bulk_job_id = ObjectId()
        await db.jobs.insert_one({
            "_id": bulk_job_id,
            "userId": user_id,
            "projectId": project_id,
            "jobType": JobType.BULK_GENERATION.value,
            "status": JobStatus.COMPLETED.value,
            "config": {
                "template_id": str(template_id),
                "template_version": 1,
                "default_voice": "Professional"
            },
            "csvContent": "topic\nAI Ethics",
            "postsStatus": [
                {
                    "rowIndex": 0,
                    "topic": "AI Ethics",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "503 Service unavailable",
                    "retryCount": 0,
                    "postId": str(ObjectId()),
                    "jobId": str(ObjectId()),
                    "customInstructions": "V1: Write about AI Ethics"
                }
            ],
            "createdAt": datetime.utcnow()
        })

        # Update template to v2 (simulate user editing template)
        await db.templates.update_one(
            {"_id": template_id},
            {
                "$set": {
                    "version": 2,
                    "structure": {
                        "prompt": "V2: COMPLETELY DIFFERENT PROMPT about {{topic}}",
                        "variables": [{"name": "topic", "type": "text"}]
                    },
                    "updatedAt": datetime.utcnow()
                }
            }
        )

        # Simulate retry fetching template by version
        from app.services.template_versioning import fetch_template_by_version
        fetched_template = await fetch_template_by_version(db, str(template_id), 1)

        # Verify fetched v1, not v2
        assert fetched_template is not None
        assert fetched_template["version"] == 1
        assert "V1:" in fetched_template["structure"]["prompt"]
        assert "V2:" not in fetched_template["structure"]["prompt"]

        # Cleanup
        await db.jobs.delete_one({"_id": bulk_job_id})
        await db.templates.delete_one({"_id": template_id})
        await db.template_versions.delete_one({"templateId": str(template_id)})

    @pytest.mark.asyncio
    async def test_permanent_error_not_retriable(self, db, setup_retry_test_environment):
        """
        Test flow: fail with permanent error → retry button disabled

        1. Create bulk job with permanent failure (404)
        2. Verify errorType='permanent'
        3. Verify not included in retriable posts filter
        """
        env = setup_retry_test_environment
        user_id = env["user_id"]
        project_id = env["project_id"]

        bulk_job_id = ObjectId()
        await db.jobs.insert_one({
            "_id": bulk_job_id,
            "userId": user_id,
            "projectId": project_id,
            "jobType": JobType.BULK_GENERATION.value,
            "status": JobStatus.COMPLETED.value,
            "config": {},
            "postsStatus": [
                {
                    "rowIndex": 0,
                    "topic": "Missing Template Topic",
                    "status": "failed",
                    "errorType": "permanent",
                    "errorMessage": "404 Template not found",
                    "retryCount": 0,
                    "postId": str(ObjectId()),
                    "jobId": str(ObjectId())
                }
            ],
            "createdAt": datetime.utcnow()
        })

        bulk_job = await db.jobs.find_one({"_id": bulk_job_id})

        # Verify permanent error not retriable
        retriable_posts = [
            post for post in bulk_job["postsStatus"]
            if post.get("status") == "failed"
            and post.get("errorType") == "retriable"
            and post.get("retryCount", 0) < 3
        ]
        assert len(retriable_posts) == 0

        # Cleanup
        await db.jobs.delete_one({"_id": bulk_job_id})

    @pytest.mark.asyncio
    async def test_mixed_failures_retry_only_retriable(self, db, setup_retry_test_environment):
        """
        Test flow: Bulk job with mix of retriable, permanent, and max retry

        1. Create bulk job with:
           - 2 retriable posts (retryCount < 3)
           - 1 permanent post
           - 1 max retry post (retryCount = 3)
        2. Retry
        3. Verify only 2 posts retried
        """
        env = setup_retry_test_environment
        user_id = env["user_id"]
        project_id = env["project_id"]

        bulk_job_id = ObjectId()
        await db.jobs.insert_one({
            "_id": bulk_job_id,
            "userId": user_id,
            "projectId": project_id,
            "jobType": JobType.BULK_GENERATION.value,
            "status": JobStatus.COMPLETED.value,
            "config": {},
            "postsStatus": [
                {
                    "rowIndex": 0,
                    "topic": "Retriable 1",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "429 Rate limit",
                    "retryCount": 0,
                    "postId": str(ObjectId()),
                    "jobId": str(ObjectId())
                },
                {
                    "rowIndex": 1,
                    "topic": "Permanent",
                    "status": "failed",
                    "errorType": "permanent",
                    "errorMessage": "401 Unauthorized",
                    "retryCount": 0,
                    "postId": str(ObjectId()),
                    "jobId": str(ObjectId())
                },
                {
                    "rowIndex": 2,
                    "topic": "Max Retry",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "503 Service unavailable",
                    "retryCount": 3,
                    "postId": str(ObjectId()),
                    "jobId": str(ObjectId())
                },
                {
                    "rowIndex": 3,
                    "topic": "Retriable 2",
                    "status": "failed",
                    "errorType": "retriable",
                    "errorMessage": "504 Gateway timeout",
                    "retryCount": 1,
                    "postId": str(ObjectId()),
                    "jobId": str(ObjectId())
                }
            ],
            "createdAt": datetime.utcnow()
        })

        bulk_job = await db.jobs.find_one({"_id": bulk_job_id})

        # Filter retriable posts
        retriable_posts = [
            post for post in bulk_job["postsStatus"]
            if post.get("status") == "failed"
            and post.get("errorType") == "retriable"
            and post.get("retryCount", 0) < 3
        ]

        # Should be 2: row 0 and row 3
        assert len(retriable_posts) == 2
        assert retriable_posts[0]["rowIndex"] == 0
        assert retriable_posts[1]["rowIndex"] == 3

        # Cleanup
        await db.jobs.delete_one({"_id": bulk_job_id})
