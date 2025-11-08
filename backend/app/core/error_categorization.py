# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Error categorization for retry logic."""
import logging
from typing import Literal, Optional

logger = logging.getLogger(__name__)

# Retriable errors - transient issues that may succeed on retry
RETRIABLE_PATTERNS = [
    # HTTP status codes
    "429",
    "503",
    "504",

    # Timeout/connection errors
    "timeout",
    "timed out",
    "connection reset",
    "connection refused",
    "network error",
    "connection error",

    # Overload/capacity
    "overloaded",
    "too many requests",
    "rate limit",
    "service unavailable",
    "temporarily unavailable",
]

# Whitelist of permanent error patterns
PERMANENT_PATTERNS = [
    # Resource errors
    "not found",
    "does not exist",
    "missing",
    "deleted",

    # Authorization
    "unauthorized",
    "forbidden",
    "access denied",
    "invalid api key",
    "authentication failed",

    # Validation
    "invalid voice",
    "invalid template",
    "plan limit exceeded",
    "quota exceeded",
    "insufficient quota",

    # Content moderation
    "content flagged",
    "content policy violation",
    "inappropriate content",
    "violates",
]


def categorize_error(
    error_message: str,
    error_code: Optional[str] = None,
    error_type: Optional[str] = None
) -> Literal['retriable', 'permanent']:
    """
    Categorize an error as retriable or permanent.

    Uses a conservative whitelist approach:
    - Explicitly known retriable errors are marked as 'retriable'
    - All other errors default to 'permanent'

    Args:
        error_message: The error message text
        error_code: Optional HTTP status code or error code
        error_type: Optional error type from exception

    Returns:
        'retriable' if the error might succeed on retry
        'permanent' if retry won't help (default for unknown errors)
    """
    if not error_message:
        logger.warning("Empty error message, defaulting to PERMANENT")
        return 'permanent'

    error_lower = error_message.lower()

    # Check code first (most reliable) - convert to string for comparison
    if error_code is not None:
        code_str = str(error_code)
        if code_str in ["429", "503", "504"]:
            logger.info(f"Categorized as RETRIABLE: code={code_str}, message='{error_message[:100]}'")
            return 'retriable'
        elif code_str in ["400", "401", "403", "404"]:
            logger.info(f"Categorized as PERMANENT: code={code_str}, message='{error_message[:100]}'")
            return 'permanent'

    # Check against retriable patterns
    for pattern in RETRIABLE_PATTERNS:
        if pattern in error_lower:
            logger.info(f"Categorized as RETRIABLE: pattern='{pattern}', message='{error_message[:100]}'")
            return 'retriable'

    # Check against permanent patterns
    for pattern in PERMANENT_PATTERNS:
        if pattern in error_lower:
            logger.info(f"Categorized as PERMANENT: pattern='{pattern}', message='{error_message[:100]}'")
            return 'permanent'

    # Default to permanent (conservative approach)
    logger.warning(f"Unknown error pattern, defaulting to PERMANENT: message='{error_message[:100]}'")
    return 'permanent'
