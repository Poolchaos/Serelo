# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Rate limiting configuration for the API."""
import os
import logging
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from typing import Optional

logger = logging.getLogger(__name__)


def get_identifier_for_rate_limit(request: Request) -> str:
    """
    Get rate limit identifier from request.

    Uses IP address as the primary identifier.
    In future, could combine with user_id for authenticated requests.

    Args:
        request: FastAPI request object

    Returns:
        String identifier for rate limiting (IP address)
    """
    return get_remote_address(request)


# Initialize rate limiter (disabled in test mode)
# Check for TESTING env var - if "1", disable rate limiting (enabled=False)
_is_testing = os.getenv("TESTING", "0") == "1"

# Use Redis for distributed rate limiting
_redis_url = os.getenv("REDIS_URL", "redis://redis:6379/1")

limiter = Limiter(
    key_func=get_identifier_for_rate_limit,
    enabled=not _is_testing,  # Disable rate limiting when TESTING=1
    storage_uri=_redis_url if not _is_testing else None,
    strategy="fixed-window"  # Fixed window strategy for simplicity
)


# Rate limit definitions for different endpoint categories
# Based on OWASP API Security best practices
RATE_LIMITS = {
    # Authentication endpoints (strictest) - prevent brute force
    "auth_register": "3/hour",         # 3 registrations per hour per IP (anti-abuse)
    "auth_login": "10/minute",         # 10 login attempts per minute per IP
    "auth_refresh": "10/minute",       # 10 token refreshes per minute
    "auth_verify": "10/minute",        # 10 email verification attempts per minute
    "auth_resend": "3/minute",         # 3 resend verification per minute
    "auth_password_reset": "5/minute", # 5 password reset requests per minute
    "auth_password_confirm": "5/minute", # 5 password reset confirmations per minute
    "auth_oauth": "10/minute",         # 10 OAuth attempts per minute

    # Content generation (cost-sensitive)
    "generation_create": "10/hour",    # 10 generation jobs per hour (existing)
    "generation_bulk": "3/hour",       # 3 bulk operations per hour (existing)

    # General API (moderate)
    "api_read": "100/minute",          # Read operations (existing)
    "api_write": "30/minute",          # Write operations

    # Admin endpoints (if needed)
    "admin": "60/minute",
}


def get_rate_limit(endpoint_type: str) -> str:
    """
    Get rate limit string for endpoint type.

    Args:
        endpoint_type: Type of endpoint (e.g., "auth_login")

    Returns:
        Rate limit string (e.g., "10/minute")
    """
    return RATE_LIMITS.get(endpoint_type, "100/minute")  # Default fallback


# Log rate limiter configuration on startup
if not _is_testing:
    logger.info(f"Rate limiter initialized with Redis storage: {_redis_url}")
    logger.info(f"Rate limit strategy: fixed-window")
else:
    logger.info("Rate limiter DISABLED (test mode)")

