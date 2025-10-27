# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for concurrency management and system safeguards."""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.concurrency import ConcurrencyManager
from app.core.safeguards import SystemSafeguards
from app.core.config import settings


class TestConcurrencyManager:
    """Test the Redis-based concurrency management system."""

    @pytest.fixture
    async def mock_redis(self):
        """Create a mock Redis client."""
        # Create pipeline mock
        pipeline_mock = MagicMock()
        pipeline_mock.zrem = MagicMock(return_value=None)
        pipeline_mock.delete = MagicMock(return_value=None)
        pipeline_mock.zadd = MagicMock(return_value=None)
        pipeline_mock.execute = AsyncMock(return_value=[1, 1])

        redis_mock = AsyncMock()
        redis_mock.set = AsyncMock(return_value=True)
        redis_mock.get = AsyncMock(return_value=None)
        redis_mock.delete = AsyncMock(return_value=1)
        redis_mock.decr = AsyncMock(return_value=2)
        redis_mock.zcard = AsyncMock(return_value=0)
        redis_mock.zadd = AsyncMock(return_value=1)
        redis_mock.zrem = AsyncMock(return_value=1)
        redis_mock.zremrangebyscore = AsyncMock(return_value=0)
        redis_mock.pipeline = MagicMock(return_value=pipeline_mock)
        return redis_mock

    @pytest.fixture
    async def concurrency_manager(self, mock_redis):
        """Create a ConcurrencyManager with mocked Redis."""
        manager = ConcurrencyManager()
        manager._redis_client = mock_redis
        return manager

    async def test_get_user_plan_limits(self, concurrency_manager):
        """Test plan-based concurrency limits."""
        # Test Free plan
        limit = await concurrency_manager.get_user_concurrency_limit("free")
        assert limit == 1

        # Test Starter plan
        limit = await concurrency_manager.get_user_concurrency_limit("starter")
        assert limit == 3

        # Test Pro plan
        limit = await concurrency_manager.get_user_concurrency_limit("pro")
        assert limit == 10

        # Test unknown plan defaults to Free
        limit = await concurrency_manager.get_user_concurrency_limit("unknown")
        assert limit == 1

    async def test_acquire_job_slot_success(self, concurrency_manager, mock_redis):
        """Test successful job slot acquisition."""
        user_id = "test_user_123"
        user_plan = "free"
        job_id = "job_123"

        # Mock Redis to return successful acquisition
        mock_redis.set.return_value = True
        mock_redis.zcard = AsyncMock(return_value=0)  # Current slot count
        mock_redis.zadd = AsyncMock(return_value=1)
        mock_redis.pipeline = MagicMock(return_value=MagicMock())

        result = await concurrency_manager.acquire_job_slot(user_id, user_plan, job_id)

        assert result is True

    async def test_acquire_job_slot_at_limit(self, concurrency_manager, mock_redis):
        """Test job slot acquisition when at limit."""
        user_id = "test_user_123"
        user_plan = "free"  # Limit is 1
        job_id = "job_456"

        # Mock Redis to return limit reached
        mock_redis.zcard = AsyncMock(return_value=1)  # At free plan limit (1)

        result = await concurrency_manager.acquire_job_slot(user_id, user_plan, job_id)

        assert result is False

    async def test_release_job_slot(self, concurrency_manager, mock_redis):
        """Test job slot release."""
        user_id = "test_user_123"
        job_id = "job_123"

        # Mock Redis to return successful release
        mock_redis.zrem = AsyncMock(return_value=1)

        result = await concurrency_manager.release_job_slot(user_id, job_id)

        assert result is True

    async def test_get_user_current_jobs(self, concurrency_manager, mock_redis):
        """Test getting current job count for user."""
        user_id = "test_user_123"

        # Mock Redis to return job count
        mock_redis.zcard = AsyncMock(return_value=2)
        mock_redis.zremrangebyscore = AsyncMock(return_value=0)

        usage = await concurrency_manager.get_current_usage(user_id)

        assert usage["current_jobs"] == 2

    async def test_redis_error_handling(self, mock_redis):
        """Test error handling when Redis operations fail."""
        # Mock Redis to raise exception
        mock_redis.zcard = AsyncMock(side_effect=Exception("Redis connection failed"))

        manager = ConcurrencyManager()
        manager._redis_client = mock_redis

        # Should return False on error (fail-safe)
        result = await manager.acquire_job_slot("test_user", "free", "test_job_id")
        assert result is False


class TestSystemSafeguards:
    """Test the system safeguards functionality."""

    @pytest.fixture
    async def mock_db(self):
        """Create a mock database."""
        db_mock = MagicMock()

        # Mock collections
        db_mock.jobs = MagicMock()
        db_mock.jobs.count_documents = AsyncMock()
        db_mock.jobs.find = MagicMock()
        db_mock.jobs.update_many = AsyncMock()

        return db_mock

    @pytest.fixture
    async def safeguards(self, mock_db):
        """Create SystemSafeguards with mocked database."""
        return SystemSafeguards(mock_db)

    async def test_check_pending_job_limit_under_limit(self, safeguards, mock_db):
        """Test pending job limit check when under limit."""
        # Mock 100 pending jobs (under 2000 limit)
        mock_db.jobs.count_documents.return_value = 100

        result = await safeguards.check_pending_job_limit()

        assert result is True
        mock_db.jobs.count_documents.assert_called_once()

    async def test_check_pending_job_limit_at_limit(self, safeguards, mock_db):
        """Test pending job limit check when at limit."""
        # Mock 2000 pending jobs (at limit)
        mock_db.jobs.count_documents.return_value = 2000

        result = await safeguards.check_pending_job_limit()

        assert result is False

    async def test_validate_bulk_request_size_valid(self, safeguards):
        """Test bulk request size validation for valid size."""
        result = await safeguards.validate_bulk_request_size(100)
        assert result is True

    async def test_validate_bulk_request_size_too_large(self, safeguards):
        """Test bulk request size validation for oversized request."""
        result = await safeguards.validate_bulk_request_size(600)  # Over 500 limit
        assert result is False

    async def test_cleanup_stale_jobs(self, safeguards, mock_db):
        """Test cleanup of stale running jobs."""
        # Mock stale jobs
        stale_job = {
            "_id": "job_123",
            "userId": "user_456",
            "status": "running"
        }

        mock_db.jobs.find.return_value.to_list = AsyncMock(return_value=[stale_job])
        mock_db.jobs.update_many.return_value.modified_count = 1

        result = await safeguards.cleanup_stale_jobs()

        assert result == 1
        mock_db.jobs.find.assert_called_once()
        mock_db.jobs.update_many.assert_called_once()

    async def test_get_system_health_status(self, safeguards, mock_db):
        """Test system health status retrieval."""
        # Mock job counts
        mock_db.jobs.count_documents.side_effect = [50, 25, 10, 5]  # pending, running, recent completions, recent failures

        health = await safeguards.get_system_health_status()

        assert health["pending_jobs"] == 50
        assert health["running_jobs"] == 25
        assert health["total_active_jobs"] == 75
        assert health["capacity_used_percent"] == 3.75  # 75/2000 * 100
        assert health["recent_completions_hour"] == 10
        assert health["recent_failures_hour"] == 5

    async def test_error_handling_in_health_check(self, safeguards, mock_db):
        """Test error handling in system health check."""
        # Mock database error
        mock_db.jobs.count_documents.side_effect = Exception("Database error")

        health = await safeguards.get_system_health_status()

        assert "error" in health
        assert health["error"] == "Unable to retrieve system health status"


class TestConcurrencyIntegration:
    """Integration tests for concurrency management."""

    @pytest.fixture
    async def redis_manager(self):
        """Create a concurrency manager with real Redis-like behavior using sorted sets."""
        # Mock Redis with in-memory dict for testing sorted sets
        redis_state = {}  # semaphore_key -> set of job_ids

        async def mock_zcard(key):
            """Return the number of elements in the sorted set."""
            return len(redis_state.get(key, set()))

        async def mock_zadd(key, mapping, nx=False):
            """Add members to a sorted set. Returns number of NEW elements added."""
            if key not in redis_state:
                redis_state[key] = set()
            new_count = 0
            for member in mapping:
                if member not in redis_state[key]:
                    redis_state[key].add(member)
                    new_count += 1
                elif not nx:
                    # Element exists, update allowed (but doesn't count as new)
                    pass
            return new_count

        async def mock_zrem(key, *members):
            """Remove members from a sorted set."""
            if key not in redis_state:
                return 0
            count = 0
            for member in members:
                if member in redis_state[key]:
                    redis_state[key].remove(member)
                    count += 1
            return count

        async def mock_zremrangebyscore(key, min_score, max_score):
            """Remove all members in a sorted set within the given scores (for cleanup)."""
            # For testing, we'll just return 0 (no expired jobs)
            return 0

        async def mock_setex(key, time, value):
            """Set key with expiration."""
            return True

        async def mock_expire(key, time):
            """Set expiration on key."""
            return True

        # Create pipeline mock that actually executes operations
        class PipelineMock:
            def __init__(self):
                self.operations = []

            def zadd(self, key, mapping, nx=False):
                self.operations.append(('zadd', key, mapping, nx))
                return self

            def zrem(self, key, *members):
                self.operations.append(('zrem', key, members))
                return self

            def delete(self, key):
                self.operations.append(('delete', key))
                return self

            async def execute(self):
                results = []
                for op in self.operations:
                    if op[0] == 'zadd':
                        result = await mock_zadd(op[1], op[2], op[3])
                        results.append(result)
                    elif op[0] == 'zrem':
                        result = await mock_zrem(op[1], *op[2])
                        results.append(result)
                    elif op[0] == 'delete':
                        results.append(1)  # delete always succeeds
                self.operations = []  # Clear for next pipeline
                return results

        # Function to create new pipeline instances
        def create_pipeline():
            return PipelineMock()

        mock_redis = MagicMock()
        mock_redis.zcard = mock_zcard
        mock_redis.zadd = mock_zadd
        mock_redis.zrem = mock_zrem
        mock_redis.zremrangebyscore = mock_zremrangebyscore
        mock_redis.setex = mock_setex
        mock_redis.expire = mock_expire
        mock_redis.pipeline = create_pipeline

        manager = ConcurrencyManager()
        manager._redis_client = mock_redis
        return manager

    async def test_multiple_user_concurrency(self, redis_manager):
        """Test concurrency limits work correctly for multiple users."""
        user1 = "user_123"
        user2 = "user_456"
        plan = "free"  # Limit is 1

        # Both users should be able to acquire their first slot
        assert await redis_manager.acquire_job_slot(user1, plan, "job1") is True
        assert await redis_manager.acquire_job_slot(user2, plan, "job2") is True

        # Free plan users should not be able to acquire second slot
        assert await redis_manager.acquire_job_slot(user1, plan, "job3") is False
        assert await redis_manager.acquire_job_slot(user2, plan, "job4") is False

        # After release, should be able to acquire again
        assert await redis_manager.release_job_slot(user1, "job1") is True
        assert await redis_manager.acquire_job_slot(user1, plan, "job5") is True

    async def test_slot_acquisition_release_cycle(self, redis_manager):
        """Test full acquisition and release cycle."""
        user_id = "test_user"
        plan = "free"

        # Initial state - should be able to acquire
        usage = await redis_manager.get_current_usage(user_id)
        assert usage["current_jobs"] == 0
        assert await redis_manager.acquire_job_slot(user_id, plan, "job1") is True
        usage = await redis_manager.get_current_usage(user_id)
        assert usage["current_jobs"] == 1

        # At limit - should not be able to acquire another
        assert await redis_manager.acquire_job_slot(user_id, plan, "job2") is False
        usage = await redis_manager.get_current_usage(user_id)
        assert usage["current_jobs"] == 1

        # After release - should be back to 0
        assert await redis_manager.release_job_slot(user_id, "job1") is True
        usage = await redis_manager.get_current_usage(user_id)
        assert usage["current_jobs"] == 0


@pytest.mark.asyncio
class TestConcurrencyPerformance:
    """Performance tests for concurrency management."""

    async def test_concurrent_slot_acquisition(self):
        """Test performance under concurrent slot acquisition."""
        # Mock Redis with thread-safe operations using sorted sets
        import threading
        redis_state = {}  # key -> set of members
        lock = threading.Lock()

        async def mock_zcard(key):
            """Return the number of elements in the sorted set."""
            with lock:
                return len(redis_state.get(key, set()))

        async def mock_zadd(key, mapping, nx=False):
            """Add members to a sorted set."""
            with lock:
                if key not in redis_state:
                    redis_state[key] = set()
                for member in mapping:
                    redis_state[key].add(member)
                return len(mapping)

        async def mock_zremrangebyscore(key, min_score, max_score):
            """Remove all members in a sorted set within the given scores."""
            return 0

        async def mock_setex(key, time, value):
            """Set key with expiration."""
            return True

        async def mock_expire(key, time):
            """Set expiration on key."""
            return True

        # Create pipeline mock
        pipeline_mock = MagicMock()
        pipeline_mock.zadd = MagicMock(return_value=None)
        pipeline_mock.zrem = MagicMock(return_value=None)
        pipeline_mock.delete = MagicMock(return_value=None)
        pipeline_mock.execute = AsyncMock(return_value=[1, 1])

        mock_redis = MagicMock()
        mock_redis.zcard = mock_zcard
        mock_redis.zadd = mock_zadd
        mock_redis.zremrangebyscore = mock_zremrangebyscore
        mock_redis.setex = mock_setex
        mock_redis.expire = mock_expire
        mock_redis.pipeline = MagicMock(return_value=pipeline_mock)

        manager = ConcurrencyManager()
        manager._redis_client = mock_redis

        # Simulate concurrent requests
        tasks = []
        for i in range(10):
            task = asyncio.create_task(manager.acquire_job_slot(f"user_{i}", "free", f"job_{i}"))
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # All should succeed (different users)
        assert all(result is True for result in results if not isinstance(result, Exception))
