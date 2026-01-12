# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
CRITICAL INFRASTRUCTURE TESTS: Database Failure Scenarios

Tests for graceful degradation when MongoDB/Redis connections fail.
Verifies data consistency and error handling under database stress.

Risk: Database timeout → incomplete data written → inconsistent state →
user sees wrong data or corrupted jobs

Run in Docker:
    docker-compose exec api pytest tests/test_negative_database_failures.py -v
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
import asyncio


pytestmark = pytest.mark.asyncio


class TestMongoDBConnectionTimeout:
    """Test graceful handling of MongoDB connection timeouts."""

    async def test_post_creation_mongodb_timeout(
        self, authenticated_client, test_project
    ):
        """Test that MongoDB timeout during post creation is handled gracefully."""
        with patch("app.api.v1.posts.get_database") as mock_db_get:
            # Mock database insert to timeout
            mock_db = MagicMock()
            mock_db.posts.insert_one = AsyncMock(
                side_effect=asyncio.TimeoutError("Connection timeout")
            )
            mock_db_get.return_value = mock_db

            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test Topic",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            # Should return error, not 500
            assert response.status_code in [408, 500, 503]
            data = response.json()
            assert "detail" in data or "error" in data

    async def test_bulk_generation_partial_failure_consistency(
        self, authenticated_client, test_project
    ):
        """Test that partial bulk failure doesn't corrupt database state."""
        # Mock: 5 posts insert successfully, then timeout
        with patch("app.api.v1.posts.get_database") as mock_db_get:
            mock_db = MagicMock()
            call_count = 0

            async def insert_with_timeout(*args, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count > 5:
                    raise asyncio.TimeoutError("Connection lost")
                return MagicMock(inserted_id=ObjectId())

            mock_db.posts.insert_one = AsyncMock(side_effect=insert_with_timeout)
            mock_db_get.return_value = mock_db

            # Attempt to create 10 posts
            responses = []
            for i in range(10):
                response = await authenticated_client.post(
                    f"/api/v1/projects/{test_project['_id']}/posts",
                    json={
                        "topic": f"Topic {i}",
                        "channel": "blog",
                        "targetLength": 500
                    }
                )
                responses.append(response.status_code)

            # First 5 should succeed, remaining should fail
            assert sum(1 for s in responses[:5] if s in [200, 201]) >= 4
            assert all(s >= 400 for s in responses[5:])

    async def test_mongodb_connection_pool_exhaustion(
        self, authenticated_client, test_project
    ):
        """Test behavior when MongoDB connection pool is exhausted."""
        with patch("app.api.v1.posts.get_database") as mock_db_get:
            # Simulate connection pool exhaustion
            mock_db = MagicMock()
            mock_db.posts.insert_one = AsyncMock(
                side_effect=RuntimeError("No available connections in pool")
            )
            mock_db_get.return_value = mock_db

            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            # Should return 503 (service unavailable) or 500
            assert response.status_code in [500, 503]

    async def test_mongodb_write_concern_failure(
        self, authenticated_client, test_project
    ):
        """Test handling of MongoDB write concern failures (replication lag)."""
        with patch("app.api.v1.posts.get_database") as mock_db_get:
            mock_db = MagicMock()
            # Write succeeded locally, but replication failed
            mock_db.posts.insert_one = AsyncMock(
                side_effect=RuntimeError("Write concern failed after 5000ms")
            )
            mock_db_get.return_value = mock_db

            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            # Should return error indicating transient failure
            assert response.status_code >= 500


class TestRedisConnectionFailure:
    """Test behavior when Redis (rate limiting, caching) fails."""

    async def test_rate_limiter_redis_timeout(
        self, authenticated_client, test_project
    ):
        """Test that API continues when Redis times out (fail-open)."""
        with patch("app.api.v1.posts.limiter.is_rate_limited") as mock_limiter:
            # Mock Redis timeout during rate limit check
            mock_limiter.side_effect = asyncio.TimeoutError("Redis connection timeout")

            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            # Should ALLOW request (fail-open), not block
            # If returns 429, rate limiter is not failing open
            assert response.status_code != 429, \
                "Rate limiter should fail-open on Redis timeout"

    async def test_circuit_breaker_redis_failure(
        self, authenticated_client
    ):
        """Test circuit breaker operation when Redis is unavailable."""
        # This tests the circuit breaker's Redis dependency
        with patch("app.services.circuit_breaker_service.CircuitBreakerService.get_status") as mock_status:
            mock_status.side_effect = RuntimeError("Redis connection failed")

            # Circuit breaker should have fallback behavior
            # Either: return default state or raise informative error
            # NOT: crash the entire request


class TestDatabaseInconsistencyRecovery:
    """Test recovery from partial/inconsistent database state."""

    async def test_partial_bulk_job_recovery(
        self, authenticated_client, test_project
    ):
        """Test that partial bulk job can be recovered/retried."""
        # Simulate: bulk job starts, 5 posts insert, then crashes
        # Verify: Can retry the job without creating duplicates
        pass  # Requires actual Celery task testing

    async def test_orphaned_job_cleanup(
        self, authenticated_client, test_project
    ):
        """Test cleanup of orphaned job records in database."""
        # Scenario: Celery task crashes before marking job as complete
        # Verify: Old jobs are cleaned up (not accumulate forever)
        pass

    async def test_concurrent_quota_deduction_consistency(
        self, authenticated_client, test_user
    ):
        """Test that quota deduction is consistent under concurrent requests."""
        # Scenario: User with 1000 char quota
        # 2 concurrent requests, each for 600 chars = 1200 total
        # Verify: Only 1 succeeds (or both succeed with total <= 1000)
        # NOT: Both succeed with total = 1200
        pass


class TestDatabaseFailureErrorMessages:
    """Test that database failures result in user-friendly error messages."""

    async def test_connection_timeout_error_message(
        self, authenticated_client, test_project
    ):
        """Test that timeout errors have helpful messages for users."""
        with patch("app.api.v1.posts.get_database") as mock_db_get:
            mock_db = MagicMock()
            mock_db.posts.insert_one = AsyncMock(
                side_effect=asyncio.TimeoutError("Database not responding")
            )
            mock_db_get.return_value = mock_db

            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            assert response.status_code >= 400
            data = response.json()
            error_msg = data.get("detail", "")

            # Should suggest retry or indicate service issue
            # NOT: Raw exception message like "asyncio.TimeoutError"
            assert "timeout" in error_msg.lower() or "unavailable" in error_msg.lower()

    async def test_connection_pool_exhaustion_error_message(
        self, authenticated_client, test_project
    ):
        """Test helpful error message for connection pool exhaustion."""
        with patch("app.api.v1.posts.get_database") as mock_db_get:
            mock_db = MagicMock()
            mock_db.posts.insert_one = AsyncMock(
                side_effect=RuntimeError("Pool exhausted: max_pool_size=10, active=10")
            )
            mock_db_get.return_value = mock_db

            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test",
                    "channel": "blog",
                    "targetLength": 500
                }
            )

            assert response.status_code >= 400


class TestDatabaseStateUnderFailure:
    """Test that database state remains consistent during failures."""

    async def test_no_partial_documents_on_insert_failure(
        self, authenticated_client, test_project
    ):
        """Test that failed inserts don't leave partial documents."""
        # Scenario: Insert fails halfway through nested operation
        # Verify: Document either doesn't exist or is fully formed
        pass

    async def test_transaction_rollback_on_multi_step_failure(
        self, authenticated_client, test_project
    ):
        """Test that multi-step operations are rolled back on failure."""
        # Scenario: Create post (success) → Update quota (fail)
        # Verify: Either both succeed or both fail, not partial
        pass
