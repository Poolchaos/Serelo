# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for fallback rate limiting functionality."""
import pytest
import time
from app.middleware.fallback_rate_limit import (
    InMemoryRateLimiter,
    get_fallback_limiter,
    parse_rate_limit,
)


class TestInMemoryRateLimiter:
    """Test in-memory rate limiter."""

    def test_allows_requests_under_limit(self):
        """Test that requests under limit are allowed."""
        limiter = InMemoryRateLimiter()

        # Allow 5 requests in 10 seconds
        for i in range(5):
            is_allowed, remaining = limiter.is_allowed("test_id", 5, 10)
            assert is_allowed is True
            assert remaining == 4 - i

    def test_blocks_requests_over_limit(self):
        """Test that requests over limit are blocked."""
        limiter = InMemoryRateLimiter()

        # Fill up the limit (3 requests)
        for _ in range(3):
            is_allowed, _ = limiter.is_allowed("test_id", 3, 10)
            assert is_allowed is True

        # Next request should be blocked
        is_allowed, remaining = limiter.is_allowed("test_id", 3, 10)
        assert is_allowed is False
        assert remaining == 0

    def test_sliding_window_allows_requests_after_window(self):
        """Test that requests are allowed after sliding window expires."""
        limiter = InMemoryRateLimiter()

        # Make 2 requests (limit: 2/second)
        limiter.is_allowed("test_id", 2, 1)
        limiter.is_allowed("test_id", 2, 1)

        # Should be blocked immediately
        is_allowed, _ = limiter.is_allowed("test_id", 2, 1)
        assert is_allowed is False

        # Wait for window to expire
        time.sleep(1.1)

        # Should be allowed now
        is_allowed, remaining = limiter.is_allowed("test_id", 2, 1)
        assert is_allowed is True
        assert remaining >= 0

    def test_different_identifiers_independent(self):
        """Test that different identifiers have independent limits."""
        limiter = InMemoryRateLimiter()

        # Fill limit for id1
        for _ in range(3):
            limiter.is_allowed("id1", 3, 10)

        # id1 should be blocked
        is_allowed, _ = limiter.is_allowed("id1", 3, 10)
        assert is_allowed is False

        # id2 should still be allowed
        is_allowed, _ = limiter.is_allowed("id2", 3, 10)
        assert is_allowed is True

    def test_cleanup_removes_old_entries(self):
        """Test that cleanup removes old entries."""
        limiter = InMemoryRateLimiter()

        # Add some requests
        limiter.is_allowed("id1", 10, 60)
        limiter.is_allowed("id2", 10, 60)

        stats_before = limiter.get_stats()
        assert stats_before["active_identifiers"] == 2

        # Cleanup with very short max_age (should remove all)
        time.sleep(0.1)
        limiter.cleanup_old_entries(max_age_seconds=0.05)

        stats_after = limiter.get_stats()
        assert stats_after["active_identifiers"] == 0

    def test_get_stats_returns_correct_info(self):
        """Test that stats method returns correct information."""
        limiter = InMemoryRateLimiter()

        # Add some requests
        limiter.is_allowed("id1", 10, 60)
        limiter.is_allowed("id1", 10, 60)
        limiter.is_allowed("id2", 10, 60)

        stats = limiter.get_stats()

        assert stats["active_identifiers"] == 2
        assert stats["tracked_requests"] == 3
        assert stats["mode"] == "in-memory-fallback"
        assert stats["uptime_seconds"] is not None
        assert stats["uptime_seconds"] > 0

    def test_thread_safety(self):
        """Test that limiter is thread-safe."""
        import threading

        limiter = InMemoryRateLimiter()
        results = []

        def make_requests():
            for _ in range(10):
                is_allowed, _ = limiter.is_allowed("test_id", 100, 60)
                results.append(is_allowed)

        # Create multiple threads
        threads = [threading.Thread(target=make_requests) for _ in range(5)]

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        # All requests should be allowed (under limit of 100)
        assert all(results)
        assert len(results) == 50


class TestGetFallbackLimiter:
    """Test fallback limiter singleton."""

    def test_returns_same_instance(self):
        """Test that get_fallback_limiter returns same instance."""
        limiter1 = get_fallback_limiter()
        limiter2 = get_fallback_limiter()

        assert limiter1 is limiter2


class TestParseRateLimit:
    """Test rate limit parsing."""

    def test_parse_per_second(self):
        """Test parsing per-second limits."""
        count, window = parse_rate_limit("10/second")
        assert count == 10
        assert window == 1

    def test_parse_per_minute(self):
        """Test parsing per-minute limits."""
        count, window = parse_rate_limit("100/minute")
        assert count == 100
        assert window == 60

    def test_parse_per_hour(self):
        """Test parsing per-hour limits."""
        count, window = parse_rate_limit("1000/hour")
        assert count == 1000
        assert window == 3600

    def test_parse_per_day(self):
        """Test parsing per-day limits."""
        count, window = parse_rate_limit("10000/day")
        assert count == 10000
        assert window == 86400

    def test_parse_case_insensitive(self):
        """Test that parsing is case-insensitive."""
        count1, window1 = parse_rate_limit("100/MINUTE")
        count2, window2 = parse_rate_limit("100/minute")

        assert count1 == count2
        assert window1 == window2

    def test_parse_invalid_format_raises_error(self):
        """Test that invalid format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid rate limit format"):
            parse_rate_limit("invalid")
        
        with pytest.raises(ValueError, match="Invalid rate limit format"):
            parse_rate_limit("100")
        
        with pytest.raises(ValueError, match="Invalid rate limit format"):
            parse_rate_limit("100/week")
class TestRateLimiterAccuracy:
    """Test rate limiter accuracy and edge cases."""

    def test_exact_limit_boundary(self):
        """Test behavior at exact limit boundary."""
        limiter = InMemoryRateLimiter()

        # Set limit to exactly 3
        for i in range(3):
            is_allowed, remaining = limiter.is_allowed("test_id", 3, 10)
            assert is_allowed is True
            assert remaining == 2 - i

        # 4th request should fail
        is_allowed, remaining = limiter.is_allowed("test_id", 3, 10)
        assert is_allowed is False
        assert remaining == 0

    def test_rapid_requests(self):
        """Test handling of rapid consecutive requests."""
        limiter = InMemoryRateLimiter()

        # Make many rapid requests
        allowed_count = 0
        for _ in range(20):
            is_allowed, _ = limiter.is_allowed("test_id", 10, 1)
            if is_allowed:
                allowed_count += 1

        # Should allow exactly 10 (the limit)
        assert allowed_count == 10

    def test_zero_limit(self):
        """Test behavior with zero limit (edge case)."""
        limiter = InMemoryRateLimiter()

        # With 0 limit, all requests should be blocked
        is_allowed, remaining = limiter.is_allowed("test_id", 0, 10)
        assert is_allowed is False
        assert remaining == 0

    def test_very_short_window(self):
        """Test behavior with very short time window."""
        limiter = InMemoryRateLimiter()

        # 1 request per 0.1 seconds
        is_allowed, _ = limiter.is_allowed("test_id", 1, 0.1)
        assert is_allowed is True

        # Immediate second request should fail
        is_allowed, _ = limiter.is_allowed("test_id", 1, 0.1)
        assert is_allowed is False

        # Wait for window to expire
        time.sleep(0.15)

        # Should be allowed again
        is_allowed, _ = limiter.is_allowed("test_id", 1, 0.1)
        assert is_allowed is True
