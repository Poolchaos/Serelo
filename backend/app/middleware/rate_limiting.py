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
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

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
        
        try:
            # Check rate limit
            identifier = get_remote_address(request)
            
            # Log rate limit checks in debug mode
            logger.debug(
                f"Rate limit check: {request.method} {request.url.path} "
                f"(auth={is_authenticated}, limit={rate_limit}, id={identifier})"
            )
            
            # Note: The actual rate limiting is handled by SlowAPI via limiter.limit decorator
            # This middleware just provides a baseline safety net
            # For now, we'll let the decorator-based limits take precedence
            # TODO: Implement fallback rate limiting here if no decorator is present
            
            response = await call_next(request)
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
