# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Fallback Rate Limiting

Provides in-memory rate limiting when Redis is unavailable.
Uses process-local state with sliding window algorithm.
"""
import time
import logging
from typing import Dict, Tuple
from collections import defaultdict, deque
from threading import Lock

logger = logging.getLogger(__name__)


class InMemoryRateLimiter:
    """
    In-memory rate limiter using sliding window algorithm.

    This is a fallback when Redis is unavailable. Note that this is
    process-local and won't work correctly in multi-process deployments,
    but it's better than no rate limiting at all.

    Thread-safe implementation using locks.
    """

    def __init__(self):
        """Initialize in-memory rate limiter."""
        # Store request timestamps per identifier
        # Format: {identifier: deque([timestamp1, timestamp2, ...])}
        self._requests: Dict[str, deque] = defaultdict(deque)

        # Lock for thread-safe access
        self._lock = Lock()

        # Track when we started using fallback
        self._fallback_start = None

        logger.warning(
            "Using in-memory fallback rate limiting. "
            "This is NOT distributed and only works within a single process."
        )

    def is_allowed(self, identifier: str, limit: int, window_seconds: int) -> Tuple[bool, int]:
        """
        Check if request is allowed under rate limit.

        Args:
            identifier: Unique identifier (IP address, user ID, etc.)
            limit: Maximum number of requests allowed
            window_seconds: Time window in seconds

        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        with self._lock:
            current_time = time.time()

            # Mark fallback start time
            if self._fallback_start is None:
                self._fallback_start = current_time

            # Get request history for this identifier
            requests = self._requests[identifier]

            # Remove requests outside the time window (sliding window)
            cutoff_time = current_time - window_seconds
            while requests and requests[0] < cutoff_time:
                requests.popleft()

            # Check if under limit
            request_count = len(requests)
            remaining = max(0, limit - request_count)

            if request_count < limit:
                # Add current request timestamp
                requests.append(current_time)
                return True, remaining - 1
            else:
                # Rate limit exceeded
                return False, 0

    def cleanup_old_entries(self, max_age_seconds: int = 3600):
        """
        Clean up old entries to prevent memory bloat.

        Should be called periodically.

        Args:
            max_age_seconds: Remove entries older than this
        """
        with self._lock:
            current_time = time.time()
            cutoff_time = current_time - max_age_seconds

            # Find identifiers to remove
            to_remove = []
            for identifier, requests in self._requests.items():
                # Remove old requests
                while requests and requests[0] < cutoff_time:
                    requests.popleft()

                # If no recent requests, mark for removal
                if not requests:
                    to_remove.append(identifier)

            # Remove empty entries
            for identifier in to_remove:
                del self._requests[identifier]

            if to_remove:
                logger.debug(f"Cleaned up {len(to_remove)} old rate limit entries")

    def get_stats(self) -> Dict:
        """
        Get statistics about fallback rate limiter.

        Returns:
            Dictionary with stats
        """
        with self._lock:
            total_identifiers = len(self._requests)
            total_requests = sum(len(requests) for requests in self._requests.values())

            uptime = None
            if self._fallback_start:
                uptime = time.time() - self._fallback_start

            return {
                "active_identifiers": total_identifiers,
                "tracked_requests": total_requests,
                "uptime_seconds": uptime,
                "mode": "in-memory-fallback"
            }


# Global fallback limiter instance
_fallback_limiter = None


def get_fallback_limiter() -> InMemoryRateLimiter:
    """
    Get or create the global fallback limiter.

    Returns:
        InMemoryRateLimiter instance
    """
    global _fallback_limiter

    if _fallback_limiter is None:
        _fallback_limiter = InMemoryRateLimiter()

    return _fallback_limiter


def parse_rate_limit(limit_string: str) -> Tuple[int, int]:
    """
    Parse rate limit string into count and window.

    Examples:
        "100/minute" -> (100, 60)
        "1000/hour" -> (1000, 3600)
        "10/second" -> (10, 1)

    Args:
        limit_string: Rate limit string (e.g., "100/minute")

    Returns:
        Tuple of (count, window_seconds)

    Raises:
        ValueError: If format is invalid
    """
    try:
        count_str, period = limit_string.split("/")
        count = int(count_str)

        # Convert period to seconds
        period_map = {
            "second": 1,
            "minute": 60,
            "hour": 3600,
            "day": 86400,
        }

        window_seconds = period_map.get(period.lower())
        if window_seconds is None:
            raise ValueError(f"Unknown period: {period}")

        return count, window_seconds

    except (ValueError, AttributeError) as e:
        raise ValueError(f"Invalid rate limit format: {limit_string}") from e
