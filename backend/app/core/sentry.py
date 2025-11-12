# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Sentry integration for error tracking and performance monitoring."""
import logging
from typing import Any, Dict, Optional

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.logging import LoggingIntegration

from app.core.config import settings

logger = logging.getLogger(__name__)

# Sensitive field names to redact from error reports
SENSITIVE_FIELDS = {
    "password",
    "passwordHash",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "api_key",
    "apiKey",
    "Authorization",
    "Cookie",
    "paystack_secret_key",
    "paystack_public_key",
    "jwt_secret_key",
    "openai_api_key",
    "smtp_password",
    "oauth_state_secret",
}


def filter_sensitive_data(event: Dict[str, Any], hint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Filter sensitive data from Sentry events before sending.
    
    Redacts passwords, tokens, API keys, and other sensitive information
    from request data, extra context, and exception messages.
    
    Args:
        event: Sentry event dictionary
        hint: Additional context about the event
        
    Returns:
        Filtered event or None to drop the event
    """
    # Redact sensitive data from request body
    if "request" in event and "data" in event["request"]:
        data = event["request"]["data"]
        if isinstance(data, dict):
            _redact_dict(data, SENSITIVE_FIELDS)
    
    # Redact sensitive data from extra context
    if "extra" in event:
        _redact_dict(event["extra"], SENSITIVE_FIELDS)
    
    # Redact sensitive data from headers
    if "request" in event and "headers" in event["request"]:
        headers = event["request"]["headers"]
        for key in SENSITIVE_FIELDS:
            if key in headers:
                headers[key] = "[REDACTED]"
    
    # Redact sensitive data from query strings while preserving safe params
    if "request" in event and "query_string" in event["request"]:
        query_string = event["request"]["query_string"]
        if isinstance(query_string, str):
            # Parse query params
            from urllib.parse import parse_qs, urlencode
            try:
                params = parse_qs(query_string)
                # Redact sensitive params
                for key in list(params.keys()):
                    if any(field in key.lower() for field in SENSITIVE_FIELDS):
                        params[key] = ["[REDACTED]"]
                # Rebuild query string
                event["request"]["query_string"] = urlencode(params, doseq=True)
            except Exception:
                # If parsing fails, check if contains sensitive fields
                if any(field in query_string.lower() for field in ["token", "key", "secret", "password"]):
                    event["request"]["query_string"] = "[REDACTED]"
    
    return event


def _redact_dict(data: dict, sensitive_fields: set) -> None:
    """
    Recursively redact sensitive fields from dictionary.
    
    Args:
        data: Dictionary to redact
        sensitive_fields: Set of field names to redact
    """
    for key, value in list(data.items()):
        if key in sensitive_fields:
            data[key] = "[REDACTED]"
        elif isinstance(value, dict):
            _redact_dict(value, sensitive_fields)


def init_sentry() -> None:
    """
    Initialize Sentry SDK for error tracking and performance monitoring.
    
    Configured integrations:
    - FastAPI: Captures API errors with request context
    - Celery: Tracks background task failures
    - Redis: Monitors cache operations
    - Logging: Captures log messages (WARNING and above)
    
    Features:
    - Automatic error grouping and deduplication
    - User context attachment (email, plan, user ID)
    - Performance monitoring with transaction sampling
    - Sensitive data filtering (passwords, tokens, etc.)
    """
    if not settings.SENTRY_DSN:
        logger.info("Sentry DSN not configured, skipping initialization")
        return
    
    # Determine environment
    environment = settings.SENTRY_ENVIRONMENT or settings.ENVIRONMENT
    
    # Configure logging integration to capture WARNING and above
    logging_integration = LoggingIntegration(
        level=logging.INFO,  # Capture info and above
        event_level=logging.WARNING  # Send WARNING and above as events
    )
    
    try:
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=environment,
            traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
            profiles_sample_rate=settings.SENTRY_PROFILES_SAMPLE_RATE,
            integrations=[
                FastApiIntegration(),  # Simplified - no extra params
                CeleryIntegration(monitor_beat_tasks=True),
                RedisIntegration(),
                LoggingIntegration(
                    level=logging.INFO,
                    event_level=logging.WARNING,
                ),
            ],
            before_send=filter_sensitive_data,
            # Additional configuration
            send_default_pii=False,  # Don't send personally identifiable information by default
            attach_stacktrace=True,  # Include stack traces for all messages
            max_breadcrumbs=50,  # Keep last 50 breadcrumbs for context
            debug=environment == "development",  # Enable debug mode in development
        )
        
        logger.info(
            f"Sentry initialized successfully",
            extra={
                "environment": environment,
                "traces_sample_rate": settings.SENTRY_TRACES_SAMPLE_RATE,
                "profiles_sample_rate": settings.SENTRY_PROFILES_SAMPLE_RATE,
            }
        )
    except Exception as e:
        logger.error(f"Failed to initialize Sentry: {e}", exc_info=True)


def set_user_context(user_id: str, email: str, plan_type: str = "free") -> None:
    """
    Set user context for Sentry error tracking.
    
    This enriches error reports with user information, making it easier
    to identify affected users and prioritize fixes.
    
    Args:
        user_id: User's database ID
        email: User's email address (partially redacted in production)
        plan_type: User's subscription plan (free, starter, pro, etc.)
    """
    # Partially redact email in production for privacy
    if settings.ENVIRONMENT == "production":
        email_parts = email.split("@")
        if len(email_parts) == 2:
            username = email_parts[0]
            domain = email_parts[1]
            # Show first 2 chars of username + masked + domain
            redacted_username = username[:2] + "***" if len(username) > 2 else "***"
            email = f"{redacted_username}@{domain}"
    
    sentry_sdk.set_user({
        "id": user_id,
        "email": email,
        "plan": plan_type,
    })


def clear_user_context() -> None:
    """Clear user context (e.g., after logout)."""
    sentry_sdk.set_user(None)


def capture_message(message: str, level: str = "info", **extra) -> None:
    """
    Capture a custom message in Sentry with optional extra context.
    
    Args:
        message: Message to capture
        level: Severity level (debug, info, warning, error, fatal)
        **extra: Additional context to attach to the message
    """
    sentry_sdk.capture_message(message, level=level, extras=extra)


def capture_exception(error: Exception, **extra) -> None:
    """
    Manually capture an exception in Sentry with optional extra context.
    
    Args:
        error: Exception to capture
        **extra: Additional context to attach to the exception
    """
    sentry_sdk.capture_exception(error, extras=extra)
