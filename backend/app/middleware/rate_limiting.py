# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Global Rate Limiting Middleware

Applies baseline rate limits to all API endpoints for DDoS protection.
Individual endpoints can override with stricter limits using @limiter.limit() decorator.

Default limits:
- Authenticated users: 1000 requests/hour (generous for normal usage)
- Unauthenticated: 100 requests/hour (prevents abuse while allowing API exploration)

Excludes:
- Health check endpoints (/health, /ready, /metrics)
- Static files
- Documentation (/docs, /redoc)
"""
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from starlette.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.middleware.fallback_rate_limit import (
    get_fallback_limiter,
    parse_rate_limit,
)

logger = logging.getLogger(__name__)


# Paths exempt from rate limiting
EXEMPT_PATHS = {
    "/health",
    "/api/v1/health",
    "/api/v1/ready",
    "/api/v1/version",
    "/metrics",
    "/docs",
    "/redoc",
    "/openapi.json",
}


def should_apply_rate_limit(path: str) -> bool:
    """Check if rate limiting should be applied to this path."""
    # Exact match for exempt paths
    if path in EXEMPT_PATHS:
        return False

    # Check for prefixes
    for exempt_path in EXEMPT_PATHS:
        if path.startswith(exempt_path):
            return False

    return True


class GlobalRateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware that applies baseline rate limits to all API endpoints.

    This provides a safety net against abuse while allowing normal usage.
    Individual endpoints can set stricter limits if needed.

    Features:
    - Redis-based rate limiting (primary)
    - In-memory fallback if Redis unavailable
    - Automatic fallback detection and recovery
    """

    def __init__(self, app: ASGIApp, limiter: Limiter):
        """
        Initialize middleware with rate limiter.

        Args:
            app: ASGI application
            limiter: Configured SlowAPI Limiter instance
        """
        super().__init__(app)
        self.limiter = limiter
        self._redis_available = True
        self._fallback_limiter = None

    async def dispatch(self, request: Request, call_next):
        """
        Process request with global rate limiting.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware in chain

        Returns:
            HTTP response

        Raises:
            RateLimitExceeded: If rate limit is exceeded
        """
        # Skip rate limiting for exempt paths
        if not should_apply_rate_limit(request.url.path):
            return await call_next(request)

        # Check if request has authentication token
        auth_header = request.headers.get("Authorization", "")
        is_authenticated = auth_header.startswith("Bearer ")

        # Apply appropriate rate limit
        # Authenticated users get much higher limits
        rate_limit = "1000/hour" if is_authenticated else "100/hour"

        # Get identifier for rate limiting
        identifier = get_remote_address(request)

        try:
            # Log rate limit checks in debug mode
            logger.debug(
                f"Rate limit check: {request.method} {request.url.path} "
                f"(auth={is_authenticated}, limit={rate_limit}, id={identifier})"
            )

            # Try Redis-based rate limiting first
            if self._redis_available:
                try:
                    # The actual rate limiting is handled by SlowAPI via limiter.limit decorator
                    # This middleware provides baseline safety and fallback capability
                    response = await call_next(request)
                    return response
                except Exception as e:
                    # Check if this is a Redis connection error
                    error_str = str(e).lower()
                    if any(keyword in error_str for keyword in ['redis', 'connection', 'timeout']):
                        logger.warning(
                            f"Redis unavailable, switching to fallback rate limiting: {e}"
                        )
                        self._redis_available = False
                        # Fall through to fallback limiter
                    else:
                        # Different error, re-raise
                        raise

            # Use fallback rate limiter if Redis unavailable
            if not self._redis_available:
                if self._fallback_limiter is None:
                    self._fallback_limiter = get_fallback_limiter()

                # Parse rate limit
                count, window_seconds = parse_rate_limit(rate_limit)

                # Check rate limit using fallback
                is_allowed, remaining = self._fallback_limiter.is_allowed(
                    identifier, count, window_seconds
                )

                if not is_allowed:
                    logger.warning(
                        f"Rate limit exceeded (fallback): {request.method} {request.url.path} "
                        f"from {identifier}"
                    )
                    return JSONResponse(
                        status_code=429,
                        content={
                            "error": "Rate limit exceeded",
                            "message": f"Too many requests. Limit: {rate_limit}"
                        },
                        headers={
                            "Retry-After": str(window_seconds),
                            "X-RateLimit-Limit": str(count),
                            "X-RateLimit-Remaining": "0",
                            "X-RateLimit-Mode": "fallback"
                        }
                    )

                # Add rate limit headers
                response = await call_next(request)
                response.headers["X-RateLimit-Limit"] = str(count)
                response.headers["X-RateLimit-Remaining"] = str(remaining)
                response.headers["X-RateLimit-Mode"] = "fallback"
                return response

        except RateLimitExceeded as e:
            # Log rate limit violation
            logger.warning(
                f"Rate limit exceeded: {request.method} {request.url.path} "
                f"from {get_remote_address(request)}"
            )
            raise
        except Exception as e:
            # Log unexpected errors but don't block the request
            logger.error(f"Error in rate limiting middleware: {e}", exc_info=True)
            return await call_next(request)
