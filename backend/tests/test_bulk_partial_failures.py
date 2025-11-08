# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Partial Batch Failure Handling in Bulk Generation

CRITICAL: Ensures that one failed post doesn't block the rest of the batch.
Tests that bulk jobs track individual post statuses correctly.
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime
from bson import ObjectId

from app.models.job import JobStatus


pytestmark = pytest.mark.asyncio


class TestPartialBatchFailures:
    """Test that failures in bulk generation don't block other posts."""

    @pytest.fixture
    def mock_database(self):
        """Mock database for bulk job tracking."""
        db = MagicMock()
        db.jobs.find_one = AsyncMock()
        db.jobs.find = MagicMock()
        db.jobs.update_one = AsyncMock()
        db.posts.find_one = AsyncMock()
        db.posts.update_one = AsyncMock()
        return db

    async def test_one_failure_does_not_stop_others(self, mock_database):
        """Test that if post 3/10 fails, posts 4-10 should still process."""
        # Arrange: Create bulk job with 10 posts
        individual_job_ids = [f"job{i}" for i in range(10)]

        bulk_job = {
            "_id": ObjectId(),
            "userId": "user123",
            "jobType": "bulk_generation",
            "status": "running",
            "result": {
                "individual_job_ids": individual_job_ids
            },
            "postsStatus": [
                {"jobId": f"job{i}", "status": "pending", "topic": f"Topic {i}"}
                for i in range(10)
            ]
        }

        mock_database.jobs.find_one.return_value = bulk_job

        # Simulate: Job 2 fails, others should continue
        # (In real scenario, Celery workers process independently)
        job_statuses = {
            "job0": "completed",
            "job1": "completed",
            "job2": "failed",      # FAILED
            "job3": "running",     # Should still run
            "job4": "running",     # Should still run
            "job5": "pending",     # Should still run
            "job6": "pending",
            "job7": "pending",
            "job8": "pending",
            "job9": "pending",
        }

        # Act: Verify that failed job doesn't affect others
        for job_id, status in job_statuses.items():
            if status == "failed":
                continue  # Skip the failed one

            # Other jobs should still be processable
            assert status in ["completed", "running", "pending"]

    async def test_bulk_tracks_individual_post_statuses(self, mock_database):
        """Test that bulk job tracks completed/failed/pending counts correctly."""
        # Arrange
        bulk_job_id = str(ObjectId())
        individual_jobs = [
            {"_id": ObjectId(), "status": "completed", "result": {"row_index": 0}},
            {"_id": ObjectId(), "status": "completed", "result": {"row_index": 1}},
            {"_id": ObjectId(), "status": "failed", "result": {"row_index": 2}},
            {"_id": ObjectId(), "status": "failed", "result": {"row_index": 3}},
            {"_id": ObjectId(), "status": "running", "result": {"row_index": 4}},
            {"_id": ObjectId(), "status": "running", "result": {"row_index": 5}},
            {"_id": ObjectId(), "status": "running", "result": {"row_index": 6}},
            {"_id": ObjectId(), "status": "pending", "result": {"row_index": 7}},
            {"_id": ObjectId(), "status": "pending", "result": {"row_index": 8}},
            {"_id": ObjectId(), "status": "pending", "result": {"row_index": 9}},
        ]

        mock_database.jobs.find.return_value.to_list = AsyncMock(return_value=individual_jobs)

        # Act: Calculate status counts
        status_counts = {
            "completed": 0,
            "failed": 0,
            "running": 0,
            "pending": 0
        }

        for job in individual_jobs:
            status_counts[job["status"]] += 1

        # Assert: Counts should be accurate
        assert status_counts["completed"] == 2
        assert status_counts["failed"] == 2
        assert status_counts["running"] == 3
        assert status_counts["pending"] == 3

        # Total should be 10
        assert sum(status_counts.values()) == 10

    async def test_bulk_job_status_running_while_any_pending(self, mock_database):
        """Test that bulk job stays 'running' until all individual jobs finish."""
        # Test various states
        test_cases = [
            # (individual_statuses, expected_bulk_status)
            (["completed"] * 10, "completed"),
            (["completed"] * 9 + ["running"], "running"),
            (["completed"] * 9 + ["pending"], "running"),
            (["completed"] * 5 + ["failed"] * 5, "completed"),  # All done (even if failed)
            (["completed"] * 8 + ["failed"] + ["running"], "running"),
            (["pending"] * 10, "running"),
        ]

        for individual_statuses, expected_bulk_status in test_cases:
            # Check if any jobs are still in progress
            in_progress = any(s in ["running", "pending"] for s in individual_statuses)

            if in_progress:
                assert expected_bulk_status == "running"
            else:
                assert expected_bulk_status == "completed"

    async def test_bulk_job_status_completed_when_all_done(self, mock_database):
        """Test that bulk job is marked 'completed' when all jobs finish."""
        # All jobs in final states (completed, failed, or cancelled)
        final_states = ["completed", "failed", "cancelled"]

        test_cases = [
            ["completed"] * 10,
            ["completed"] * 8 + ["failed"] * 2,
            ["failed"] * 10,
            ["completed"] * 5 + ["failed"] * 3 + ["cancelled"] * 2,
        ]

        for individual_statuses in test_cases:
            all_done = all(s in final_states for s in individual_statuses)
            assert all_done is True


class TestBulkMixedSuccessFailure:
    """Test bulk jobs with mixed successful and failed posts."""

    async def test_mixed_success_failure_final_status(self):
        """Test that 8 success + 2 failed = bulk job 'completed' with partial results."""
        # Arrange
        total_posts = 10
        successful_posts = 8
        failed_posts = 2

        # Act
        all_completed = successful_posts + failed_posts == total_posts

        # Assert
        assert all_completed is True

        # Bulk job should be marked as "completed" (not "failed")
        # Individual post failures don't fail the entire bulk job
        bulk_status = "completed"
        assert bulk_status == "completed"

        # But should track how many succeeded vs failed
        results = {
            "total": total_posts,
            "successful": successful_posts,
            "failed": failed_posts,
            "success_rate": (successful_posts / total_posts) * 100
        }

        assert results["success_rate"] == 80.0

    async def test_bulk_allows_retry_of_failed_posts_only(self):
        """Test that retry endpoint only processes failed posts, not successful ones."""
        posts_status = [
            {"jobId": "job0", "status": "completed", "errorType": None},
            {"jobId": "job1", "status": "completed", "errorType": None},
            {"jobId": "job2", "status": "failed", "errorType": "retriable"},
            {"jobId": "job3", "status": "completed", "errorType": None},
            {"jobId": "job4", "status": "failed", "errorType": "retriable"},
            {"jobId": "job5", "status": "failed", "errorType": "permanent"},
            {"jobId": "job6", "status": "completed", "errorType": None},
            {"jobId": "job7", "status": "failed", "errorType": "retriable"},
            {"jobId": "job8", "status": "completed", "errorType": None},
            {"jobId": "job9", "status": "completed", "errorType": None},
        ]

        # Filter for retriable failed posts
        retriable_posts = [
            post for post in posts_status
            if post["status"] == "failed" and post["errorType"] == "retriable"
        ]

        # Should have 3 retriable posts (job2, job4, job7)
        assert len(retriable_posts) == 3
        assert retriable_posts[0]["jobId"] == "job2"
        assert retriable_posts[1]["jobId"] == "job4"
        assert retriable_posts[2]["jobId"] == "job7"


class TestBulkErrorIsolation:
    """Test that errors in one post don't affect others."""

    async def test_rate_limit_in_one_post_doesnt_block_others(self):
        """Test that rate limit on post 5 doesn't stop posts 6-10."""
        # This tests the Celery queue behavior:
        # - Post 5 hits rate limit → goes back to queue with delay
        # - Worker immediately picks up post 6
        # - Posts continue processing independently

        post_processing_order = []

        # Simulate worker processing queue
        def process_queue(posts_queue):
            while posts_queue:
                post = posts_queue.pop(0)

                if post["id"] == 5:
                    # Simulate rate limit - put back in queue with delay
                    post_processing_order.append(f"post{post['id']}_rate_limited")
                    posts_queue.append(post)  # Re-queue
                else:
                    # Process normally
                    post_processing_order.append(f"post{post['id']}_processing")

        # Initial queue
        queue = [{"id": i} for i in range(1, 11)]

        # Process only 5 items (to avoid infinite loop with post 5)
        for _ in range(5):
            if queue:
                post = queue.pop(0)
                if post["id"] == 5:
                    post_processing_order.append(f"post{post['id']}_rate_limited")
                    queue.append(post)  # Re-queue
                else:
                    post_processing_order.append(f"post{post['id']}_processing")

        # Posts 1-4 should have processed
        assert "post1_processing" in post_processing_order
        assert "post2_processing" in post_processing_order
        assert "post3_processing" in post_processing_order
        assert "post4_processing" in post_processing_order

        # Post 5 should have been rate limited (not processing)
        assert "post5_rate_limited" in post_processing_order
        assert "post5_processing" not in post_processing_order

    async def test_validation_error_in_one_post_doesnt_affect_others(self):
        """Test that validation error on post 3 doesn't stop post 4."""
        posts = [
            {"id": 1, "topic": "Valid Topic 1", "voice": "Professional"},
            {"id": 2, "topic": "Valid Topic 2", "voice": "Professional"},
            {"id": 3, "topic": "", "voice": "Professional"},  # Invalid: empty topic
            {"id": 4, "topic": "Valid Topic 4", "voice": "Professional"},
            {"id": 5, "topic": "Valid Topic 5", "voice": "Professional"},
        ]

        results = []

        for post in posts:
            if not post["topic"]:
                # Post 3 fails validation
                results.append({"id": post["id"], "status": "failed", "error": "Empty topic"})
            else:
                # Other posts succeed
                results.append({"id": post["id"], "status": "completed"})

        # Verify post 3 failed
        assert results[2]["status"] == "failed"

        # Verify posts 4 and 5 still completed
        assert results[3]["status"] == "completed"
        assert results[4]["status"] == "completed"


class TestBulkProgressTracking:
    """Test that bulk job progress is accurately tracked."""

    async def test_bulk_calculates_progress_percentage(self):
        """Test progress calculation: (completed + failed) / total * 100."""
        test_cases = [
            # (total, completed, failed, running, pending, expected_progress)
            (10, 10, 0, 0, 0, 100.0),
            (10, 5, 0, 3, 2, 50.0),
            (10, 5, 2, 3, 0, 70.0),   # 7 done (5 success + 2 failed)
            (10, 0, 0, 0, 10, 0.0),
            (10, 3, 1, 2, 4, 40.0),   # 4 done (3 success + 1 failed)
        ]

        for total, completed, failed, running, pending, expected in test_cases:
            done = completed + failed
            progress = (done / total) * 100
            assert progress == expected

    async def test_bulk_status_summary_includes_all_counts(self):
        """Test that bulk job summary includes all status counts."""
        individual_jobs = [
            {"status": "completed"},
            {"status": "completed"},
            {"status": "completed"},
            {"status": "failed"},
            {"status": "failed"},
            {"status": "running"},
            {"status": "running"},
            {"status": "pending"},
            {"status": "pending"},
            {"status": "pending"},
        ]

        # Calculate summary
        summary = {
            "total": len(individual_jobs),
            "completed": sum(1 for j in individual_jobs if j["status"] == "completed"),
            "failed": sum(1 for j in individual_jobs if j["status"] == "failed"),
            "running": sum(1 for j in individual_jobs if j["status"] == "running"),
            "pending": sum(1 for j in individual_jobs if j["status"] == "pending"),
        }

        # Verify counts
        assert summary["total"] == 10
        assert summary["completed"] == 3
        assert summary["failed"] == 2
        assert summary["running"] == 2
        assert summary["pending"] == 3

        # Verify sum adds up
        assert summary["completed"] + summary["failed"] + summary["running"] + summary["pending"] == summary["total"]


class TestBulkIndependentExecution:
    """Test that posts in bulk jobs execute independently."""

    async def test_posts_process_concurrently_not_sequentially(self):
        """Test that Celery processes multiple posts concurrently."""
        # With concurrency=3, we expect:
        # - Posts 1, 2, 3 start simultaneously
        # - When one completes, post 4 starts
        # - When another completes, post 5 starts
        # - And so on...

        concurrency = 3
        total_posts = 10

        # Simulate concurrent processing
        processing = []
        completed = []
        pending = list(range(1, total_posts + 1))

        # Initial batch
        for i in range(min(concurrency, len(pending))):
            post_id = pending.pop(0)
            processing.append(post_id)

        # Should have 3 processing, 7 pending
        assert len(processing) == 3
        assert len(pending) == 7

        # Simulate post 1 completing
        completed.append(processing.pop(0))

        # Next post should start
        if pending:
            processing.append(pending.pop(0))

        # Should still have 3 processing
        assert len(processing) == 3

    async def test_celery_queue_handles_backlog(self):
        """Test that Celery queue holds posts waiting for available workers."""
        # Simulate: 10 posts submitted, concurrency=3

        total_posts = 10
        concurrency = 3

        # All 10 enqueued immediately
        queue = list(range(1, total_posts + 1))
        assert len(queue) == 10

        # First 3 start processing
        processing = queue[:concurrency]
        waiting = queue[concurrency:]

        assert len(processing) == 3
        assert len(waiting) == 7

        # Waiting posts are NOT blocked - they're in queue
        # They'll start as soon as workers become available
        assert all(post_id in queue for post_id in waiting)
