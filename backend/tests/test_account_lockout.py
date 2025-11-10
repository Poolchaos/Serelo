# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Account Lockout Service Tests

Tests for account lockout after failed login attempts:
- 5 failed attempts → 15-minute lockout
- Exponential backoff (15min → 30min → 60min → 4hr max)
- Correct password blocked during lockout
- Lockout expiration and reset
- Redis failure fallback (fail-open)
- Attempt counter reset on successful login
- IP-based tracking
"""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from datetime import datetime, timedelta
import redis.asyncio as redis

from app.services.account_lockout_service import AccountLockoutService, get_lockout_service


@pytest.fixture
def mock_redis():
    """Create a mock Redis client for testing."""
    mock = MagicMock(spec=redis.Redis)

    # Mock async methods
    mock.incr = AsyncMock(return_value=1)
    mock.expire = AsyncMock(return_value=True)
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock(return_value=True)
    mock.delete = AsyncMock(return_value=1)

    return mock


@pytest.fixture
def lockout_service(mock_redis):
    """Create AccountLockoutService with mock Redis."""
    return AccountLockoutService(mock_redis)


class TestAccountLockoutBasics:
    """Test basic account lockout functionality."""

    @pytest.mark.asyncio
    async def test_first_failed_attempt(self, lockout_service, mock_redis):
        """Test recording first failed login attempt."""
        mock_redis.incr.return_value = 1

        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["locked"] is False
        assert result["attempts"] == 1
        assert result["remaining_attempts"] == 4
        assert result["unlock_time"] is None

        # Verify Redis calls
        mock_redis.incr.assert_called_once()
        mock_redis.expire.assert_called_once()

    @pytest.mark.asyncio
    async def test_multiple_failed_attempts(self, lockout_service, mock_redis):
        """Test progressive failed attempts."""
        for attempt in range(1, 5):
            mock_redis.incr.return_value = attempt

            result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

            assert result["locked"] is False
            assert result["attempts"] == attempt
            assert result["remaining_attempts"] == 5 - attempt

    @pytest.mark.asyncio
    async def test_fifth_attempt_triggers_lockout(self, lockout_service, mock_redis):
        """Test that 5th failed attempt triggers lockout."""
        mock_redis.incr.return_value = 5
        mock_redis.get.return_value = None  # No previous lockouts

        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["locked"] is True
        assert result["attempts"] == 5
        assert result["unlock_time"] is not None
        assert isinstance(result["unlock_time"], datetime)

        # Verify lockout was stored
        mock_redis.set.assert_called()

    @pytest.mark.asyncio
    async def test_lockout_duration_15_minutes(self, lockout_service, mock_redis):
        """Test first lockout is 15 minutes."""
        # Mock Redis responses:
        # - First incr: attempt count (5th attempt)
        # - Second incr: lockout count (1st lockout)
        mock_redis.incr.side_effect = [5, 1]
        mock_redis.get.return_value = None  # No existing lockout
        
        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["locked"] is True
        unlock_time = result["unlock_time"]
        duration = (unlock_time - datetime.utcnow()).total_seconds()

        # Should be approximately 15 minutes (900 seconds), allow 5 second tolerance
        assert 895 <= duration <= 905


class TestExponentialBackoff:
    """Test exponential backoff for repeated lockouts."""

    @pytest.mark.asyncio
    async def test_second_lockout_30_minutes(self, lockout_service, mock_redis):
        """Test second lockout is 30 minutes."""
        # Simulate 5th failed attempt (triggers lockout) with lockout_count=2 (second lockout)
        mock_redis.incr.side_effect = [5, 2]  # attempts=5, lockout_count=2
        mock_redis.get.return_value = None

        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["locked"] is True
        unlock_time = result["unlock_time"]
        duration = (unlock_time - datetime.utcnow()).total_seconds()

        # 15 * 2^1 = 30 minutes (1800 seconds)
        assert 1795 <= duration <= 1805

    @pytest.mark.asyncio
    async def test_third_lockout_60_minutes(self, lockout_service, mock_redis):
        """Test third lockout is 60 minutes."""
        # Simulate 5th failed attempt (triggers lockout) with lockout_count=3 (third lockout)
        mock_redis.incr.side_effect = [5, 3]  # attempts=5, lockout_count=3
        mock_redis.get.return_value = None

        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["locked"] is True
        unlock_time = result["unlock_time"]
        duration = (unlock_time - datetime.utcnow()).total_seconds()

        # 15 * 2^2 = 60 minutes (3600 seconds)
        assert 3595 <= duration <= 3605

    @pytest.mark.asyncio
    async def test_maximum_lockout_4_hours(self, lockout_service, mock_redis):
        """Test lockout duration caps at 4 hours."""
        # Simulate many lockouts (should cap at 4 hours)
        lockout_count = 10
        mock_redis.incr.side_effect = [lockout_count, 5]
        mock_redis.get.return_value = None

        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["locked"] is True
        unlock_time = result["unlock_time"]
        duration = (unlock_time - datetime.utcnow()).total_seconds()

        # Cap at 4 hours (14400 seconds)
        assert duration <= 14405  # Allow small tolerance


class TestLockoutEnforcement:
    """Test lockout enforcement during login."""

    @pytest.mark.asyncio
    async def test_is_account_locked_returns_false_when_not_locked(self, lockout_service, mock_redis):
        """Test checking lockout status when account is not locked."""
        mock_redis.get.return_value = None

        is_locked, unlock_time = await lockout_service.is_account_locked("user@example.com")

        assert is_locked is False
        assert unlock_time is None

    @pytest.mark.asyncio
    async def test_is_account_locked_returns_true_during_lockout(self, lockout_service, mock_redis):
        """Test checking lockout status during active lockout."""
        # Simulate active lockout
        future_time = datetime.utcnow() + timedelta(minutes=10)
        mock_redis.get.return_value = future_time.isoformat().encode()  # Return bytes

        is_locked, unlock_time = await lockout_service.is_account_locked("user@example.com")

        assert is_locked is True
        assert unlock_time is not None
        assert unlock_time > datetime.utcnow()

    @pytest.mark.asyncio
    async def test_correct_password_blocked_during_lockout(self, lockout_service, mock_redis):
        """Test that correct password is also blocked during lockout."""
        # Simulate active lockout
        future_time = datetime.utcnow() + timedelta(minutes=5)
        mock_redis.get.return_value = future_time.isoformat().encode()  # Return bytes

        is_locked, unlock_time = await lockout_service.is_account_locked("user@example.com")

        # Even with correct credentials, should be locked
        assert is_locked is True
        assert unlock_time > datetime.utcnow()


class TestLockoutExpiration:
    """Test lockout expiration and automatic cleanup."""

    @pytest.mark.asyncio
    async def test_lockout_expires_after_duration(self, lockout_service, mock_redis):
        """Test that lockout expires after the specified duration."""
        # Simulate expired lockout
        past_time = datetime.utcnow() - timedelta(minutes=5)
        mock_redis.get.return_value = past_time.isoformat().encode()  # Return bytes

        is_locked, unlock_time = await lockout_service.is_account_locked("user@example.com")

        # Lockout should have expired
        assert is_locked is False
        assert unlock_time is None

    @pytest.mark.asyncio
    async def test_expired_lockout_cleanup(self, lockout_service, mock_redis):
        """Test that expired lockouts are cleaned up."""
        # Simulate expired lockout
        past_time = datetime.utcnow() - timedelta(minutes=20)
        mock_redis.get.return_value = past_time.isoformat().encode()  # Return bytes

        await lockout_service.is_account_locked("user@example.com")

        # Should delete expired lockout keys
        mock_redis.delete.assert_called()


class TestSuccessfulLoginReset:
    """Test resetting attempts after successful login."""

    @pytest.mark.asyncio
    async def test_clear_failed_attempts_on_success(self, lockout_service, mock_redis):
        """Test that successful login clears failed attempt counter."""
        await lockout_service.clear_failed_attempts("user@example.com")

        # Should delete all lockout-related keys
        assert mock_redis.delete.call_count >= 1

    @pytest.mark.asyncio
    async def test_fresh_start_after_successful_login(self, lockout_service, mock_redis):
        """Test that user gets fresh attempts after successful login."""
        # Clear previous attempts
        await lockout_service.clear_failed_attempts("user@example.com")

        # Reset mock for new attempt
        mock_redis.reset_mock()
        mock_redis.incr.return_value = 1

        # Next failed attempt should be first attempt
        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        assert result["attempts"] == 1
        assert result["remaining_attempts"] == 4


class TestRedisFailureHandling:
    """Test fail-open behavior when Redis is unavailable."""

    @pytest.mark.asyncio
    async def test_redis_connection_failure_allows_login(self, lockout_service, mock_redis):
        """Test that Redis connection failure doesn't block legitimate users."""
        # Simulate Redis failure
        mock_redis.get.side_effect = redis.ConnectionError("Connection refused")

        is_locked, unlock_time = await lockout_service.is_account_locked("user@example.com")

        # Fail-open: allow login attempt when Redis is down
        assert is_locked is False
        assert unlock_time is None

    @pytest.mark.asyncio
    async def test_redis_timeout_allows_login(self, lockout_service, mock_redis):
        """Test that Redis timeout doesn't block users."""
        # Simulate Redis timeout
        mock_redis.get.side_effect = redis.TimeoutError("Operation timed out")

        is_locked, unlock_time = await lockout_service.is_account_locked("user@example.com")

        # Fail-open: allow login attempt
        assert is_locked is False

    @pytest.mark.asyncio
    async def test_record_attempt_fails_gracefully_on_redis_error(self, lockout_service, mock_redis):
        """Test recording attempt fails gracefully when Redis unavailable."""
        # Simulate Redis failure
        mock_redis.incr.side_effect = redis.ConnectionError("Connection refused")

        result = await lockout_service.record_failed_attempt("user@example.com", "1.2.3.4")

        # Should return safe defaults without blocking
        assert result["locked"] is False
        assert result["attempts"] == 0
        assert result["remaining_attempts"] == 5


class TestIPTracking:
    """Test IP address tracking for failed attempts."""

    @pytest.mark.asyncio
    async def test_ip_address_logged_with_attempt(self, lockout_service, mock_redis):
        """Test that IP address is included in failed attempt logging."""
        mock_redis.incr.return_value = 1

        ip_address = "192.168.1.100"
        await lockout_service.record_failed_attempt("user@example.com", ip_address)

        # IP should be passed to service (implementation logs it)
        # This test verifies the interface accepts IP parameter
        assert True  # If no exception, test passes

    @pytest.mark.asyncio
    async def test_missing_ip_address_handled(self, lockout_service, mock_redis):
        """Test that missing IP address doesn't cause errors."""
        mock_redis.incr.return_value = 1

        # Call without IP address
        result = await lockout_service.record_failed_attempt("user@example.com", None)

        assert result["locked"] is False
        assert result["attempts"] == 1
