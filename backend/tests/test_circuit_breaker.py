# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Unit tests for circuit breaker service."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from app.services.circuit_breaker_service import CircuitBreakerService


@pytest.mark.asyncio
class TestCircuitBreaker:
    """Test circuit breaker logic."""

    @pytest.fixture
    def mock_redis(self):
        """Mock Redis client."""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock(return_value=True)
        redis.incr = AsyncMock(return_value=1)
        redis.expire = AsyncMock(return_value=True)
        redis.delete = AsyncMock(return_value=True)
        return redis

    @pytest.fixture
    def breaker(self, mock_redis):
        """Create circuit breaker with mocked Redis."""
        return CircuitBreakerService(mock_redis)

    async def test_default_status_is_open(self, breaker, mock_redis):
        """Test circuit breaker defaults to OPEN state."""
        mock_redis.get.return_value = None
        status = await breaker.get_status()
        assert status == "OPEN"

    async def test_get_tripped_status(self, breaker, mock_redis):
        """Test getting TRIPPED status from Redis."""
        mock_redis.get.return_value = "TRIPPED"
        status = await breaker.get_status()
        assert status == "TRIPPED"

    async def test_is_tripped_returns_false_when_open(self, breaker, mock_redis):
        """Test is_tripped returns False when status is OPEN."""
        mock_redis.get.return_value = "OPEN"
        result = await breaker.is_tripped()
        assert result is False

    async def test_is_tripped_returns_true_when_tripped(self, breaker, mock_redis):
        """Test is_tripped returns True when status is TRIPPED."""
        mock_redis.get.return_value = "TRIPPED"
        result = await breaker.is_tripped()
        assert result is True

    async def test_trip_sets_status_to_tripped(self, breaker, mock_redis):
        """Test tripping circuit breaker sets status."""
        await breaker.trip("Test reason")

        # Verify Redis calls
        mock_redis.set.assert_any_call(breaker.status_key, "TRIPPED")
        assert mock_redis.set.call_count >= 2  # status + tripped_at

    async def test_trip_sets_timestamp(self, breaker, mock_redis):
        """Test tripping circuit breaker records timestamp."""
        await breaker.trip("Test reason")

        # Verify timestamp was set
        calls = [call for call in mock_redis.set.call_args_list if breaker.tripped_at_key in str(call)]
        assert len(calls) == 1

    async def test_reset_clears_failures(self, breaker, mock_redis):
        """Test resetting circuit breaker clears failure count."""
        await breaker.reset()

        # Verify all keys set correctly
        mock_redis.set.assert_any_call(breaker.status_key, "OPEN")
        mock_redis.set.assert_any_call(breaker.failure_count_key, 0)
        mock_redis.delete.assert_called_once()

    async def test_reset_sets_last_success(self, breaker, mock_redis):
        """Test reset records last success timestamp."""
        await breaker.reset()

        # Verify last_success was set with a timestamp
        calls = [call for call in mock_redis.set.call_args_list if breaker.last_success_key in str(call)]
        assert len(calls) == 1

    async def test_record_failure_increments_count(self, breaker, mock_redis):
        """Test recording a failure increments counter."""
        mock_redis.incr.return_value = 1
        await breaker.record_failure()

        mock_redis.incr.assert_called_once_with(breaker.failure_count_key)
        mock_redis.expire.assert_called_once()

    async def test_trips_after_threshold_failures(self, breaker, mock_redis):
        """Test automatic tripping after threshold is reached."""
        # Simulate 3rd failure
        mock_redis.incr.return_value = 3
        await breaker.record_failure()

        # Should have called set to TRIP status
        mock_redis.set.assert_any_call(breaker.status_key, "TRIPPED")

    async def test_does_not_trip_before_threshold(self, breaker, mock_redis):
        """Test breaker doesn't trip before threshold."""
        # Simulate 2nd failure (below threshold of 3)
        mock_redis.incr.return_value = 2
        await breaker.record_failure()

        # Should NOT have set status to TRIPPED
        tripped_calls = [call for call in mock_redis.set.call_args_list
                        if call[0][0] == breaker.status_key and call[0][1] == "TRIPPED"]
        assert len(tripped_calls) == 0

    async def test_record_success_resets_count(self, breaker, mock_redis):
        """Test successful call resets failure count."""
        await breaker.record_success()

        mock_redis.set.assert_any_call(breaker.failure_count_key, 0)

    async def test_record_success_sets_timestamp(self, breaker, mock_redis):
        """Test record_success sets last_success timestamp."""
        await breaker.record_success()

        # Verify last_success was set
        calls = [call for call in mock_redis.set.call_args_list if breaker.last_success_key in str(call)]
        assert len(calls) == 1

    async def test_fail_open_on_redis_error(self, breaker, mock_redis):
        """Test circuit breaker fails open if Redis is down."""
        mock_redis.get.side_effect = Exception("Redis connection failed")

        # Should return OPEN instead of raising
        status = await breaker.get_status()
        assert status == "OPEN"

    async def test_get_metrics_returns_all_fields(self, breaker, mock_redis):
        """Test get_metrics returns complete metrics dictionary."""
        # Set up return values for different keys
        async def get_side_effect(key):
            if key == breaker.status_key:
                return "OPEN"
            elif key == breaker.failure_count_key:
                return "0"  # Redis returns strings
            else:
                return None

        mock_redis.get.side_effect = get_side_effect

        metrics = await breaker.get_metrics()

        assert "status" in metrics
        assert "failure_count" in metrics
        assert "last_check" in metrics
        assert "last_success" in metrics
        assert "tripped_at" in metrics

    async def test_get_metrics_handles_missing_values(self, breaker, mock_redis):
        """Test get_metrics handles None values gracefully."""
        mock_redis.get.return_value = None

        metrics = await breaker.get_metrics()

        assert metrics["status"] == "OPEN"  # Default
        assert metrics["failure_count"] == 0  # Default

    async def test_get_metrics_on_error_returns_safe_default(self, breaker, mock_redis):
        """Test get_metrics returns safe default on Redis error."""
        mock_redis.get.side_effect = Exception("Redis error")

        metrics = await breaker.get_metrics()

        assert metrics["status"] == "OPEN"
        assert "error" in metrics
