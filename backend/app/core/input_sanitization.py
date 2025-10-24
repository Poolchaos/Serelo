# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Input sanitization utilities for security.

Provides HTML sanitization, NoSQL injection protection, and input validation
to prevent XSS attacks, HTML injection, and database query manipulation.
"""
import html
import logging
import re
from typing import Any, Dict, List, Optional, Union

import bleach

logger = logging.getLogger(__name__)

# ============================================================================
# HTML Sanitization Configuration
# ============================================================================

# Allowed HTML tags for rich text content (posts, descriptions)
ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'ul', 'ol', 'li', 'blockquote', 'code', 'pre'
]

# Allowed attributes per tag
ALLOWED_ATTRIBUTES = {
    'a': ['href', 'title', 'rel'],
    'img': ['src', 'alt', 'title'],
}

# Allowed protocols for links
ALLOWED_PROTOCOLS = ['http', 'https', 'mailto']


def sanitize_html(
    content: str,
    allowed_tags: Optional[List[str]] = None,
    allowed_attributes: Optional[Dict[str, List[str]]] = None,
    strip: bool = True
) -> str:
    """Sanitize HTML content to prevent XSS attacks.

    Removes dangerous tags and attributes while preserving safe formatting.

    Args:
        content: HTML content to sanitize
        allowed_tags: List of allowed HTML tags (default: ALLOWED_TAGS)
        allowed_attributes: Dict of allowed attributes per tag
        strip: Whether to strip disallowed tags (vs. escape them)

    Returns:
        Sanitized HTML string safe for display

    Examples:
        >>> sanitize_html('<script>alert("XSS")</script><p>Safe content</p>')
        '<p>Safe content</p>'

        >>> sanitize_html('<a href="javascript:alert()">Click</a>')
        '<a>Click</a>'
    """
    if not content:
        return ""

    # Use defaults if not specified
    if allowed_tags is None:
        allowed_tags = ALLOWED_TAGS
    if allowed_attributes is None:
        allowed_attributes = ALLOWED_ATTRIBUTES

    try:
        # Bleach will remove dangerous tags and attributes
        sanitized = bleach.clean(
            content,
            tags=allowed_tags,
            attributes=allowed_attributes,
            protocols=ALLOWED_PROTOCOLS,
            strip=strip
        )

        # Also ensure no JavaScript protocols
        sanitized = re.sub(
            r'href\s*=\s*["\']?\s*javascript:',
            'href="',
            sanitized,
            flags=re.IGNORECASE
        )

        return sanitized

    except Exception as e:
        logger.error(f"Error sanitizing HTML: {e}")
        # Fall back to escaping all HTML
        return html.escape(content)


def sanitize_text(content: str, max_length: Optional[int] = None) -> str:
    """Sanitize plain text by escaping HTML entities.

    Use this for fields that should never contain HTML (usernames, titles, etc.)

    Args:
        content: Text content to sanitize
        max_length: Optional maximum length to truncate to

    Returns:
        HTML-escaped text string

    Example:
        >>> sanitize_text('<script>alert("XSS")</script>')
        '&lt;script&gt;alert("XSS")&lt;/script&gt;'
    """
    if not content:
        return ""

    # Remove control characters except newlines/tabs
    content = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', content)

    # Escape HTML entities
    sanitized = html.escape(content.strip())

    # Truncate if needed
    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]

    return sanitized


def strip_html(content: str) -> str:
    """Remove all HTML tags from content, keeping only text.

    Use this when you need pure text with no formatting.

    Args:
        content: HTML content to strip

    Returns:
        Plain text with all HTML removed

    Example:
        >>> strip_html('<p>Hello <strong>world</strong></p>')
        'Hello world'
    """
    if not content:
        return ""

    # Use bleach with no allowed tags to strip all HTML
    return bleach.clean(content, tags=[], strip=True)


# ============================================================================
# NoSQL Injection Protection
# ============================================================================

def sanitize_mongodb_query(query: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize MongoDB query to prevent NoSQL injection attacks.

    Removes MongoDB operators from user-provided query parameters.

    Args:
        query: MongoDB query dictionary

    Returns:
        Sanitized query dictionary

    Example:
        >>> sanitize_mongodb_query({"username": {"$ne": None}})
        {"username": ""}

        >>> sanitize_mongodb_query({"email": "user@example.com"})
        {"email": "user@example.com"}
    """
    sanitized = {}

    for key, value in query.items():
        # Remove keys starting with $ (MongoDB operators)
        if isinstance(key, str) and key.startswith('$'):
            logger.warning(f"Blocked MongoDB operator in query: {key}")
            continue

        # Recursively sanitize nested dictionaries
        if isinstance(value, dict):
            # Check if this is a MongoDB operator dict
            has_operators = any(k.startswith('$') for k in value.keys() if isinstance(k, str))
            if has_operators:
                logger.warning(f"Blocked MongoDB operator dict for key: {key}")
                sanitized[key] = ""  # Replace with empty string
            else:
                sanitized[key] = sanitize_mongodb_query(value)

        # Recursively sanitize lists
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_mongodb_query(item) if isinstance(item, dict) else item
                for item in value
            ]

        else:
            sanitized[key] = value

    return sanitized


def validate_object_id(object_id: str) -> bool:
    """Validate that a string is a valid MongoDB ObjectId format.

    Args:
        object_id: String to validate

    Returns:
        True if valid ObjectId format, False otherwise

    Example:
        >>> validate_object_id("507f1f77bcf86cd799439011")
        True

        >>> validate_object_id("invalid")
        False
    """
    # MongoDB ObjectId is 24 hex characters
    return bool(re.match(r'^[0-9a-fA-F]{24}$', object_id))


# ============================================================================
# URL/Path Sanitization
# ============================================================================

def sanitize_url(url: str, allowed_schemes: Optional[List[str]] = None) -> Optional[str]:
    """Sanitize and validate URL.

    Args:
        url: URL to sanitize
        allowed_schemes: Allowed URL schemes (default: ['http', 'https'])

    Returns:
        Sanitized URL or None if invalid

    Example:
        >>> sanitize_url("https://example.com/path")
        "https://example.com/path"

        >>> sanitize_url("javascript:alert('XSS')")
        None
    """
    if not url:
        return None

    if allowed_schemes is None:
        allowed_schemes = ['http', 'https']

    # Remove whitespace
    url = url.strip()

    # Check scheme
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url)
        if parsed.scheme not in allowed_schemes:
            logger.warning(f"Blocked URL with disallowed scheme: {parsed.scheme}")
            return None
        return url
    except Exception as e:
        logger.error(f"Error parsing URL: {e}")
        return None


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal attacks.

    This is re-exported from export.formatters for consistency.

    Args:
        filename: Filename to sanitize

    Returns:
        Safe filename with only alphanumeric, hyphens, underscores, and dots
    """
    from app.core.export.formatters import sanitize_filename as _sanitize_filename
    return _sanitize_filename(filename)


# ============================================================================
# Combined Sanitization
# ============================================================================

def sanitize_user_input(
    content: str,
    allow_html: bool = False,
    max_length: Optional[int] = None
) -> str:
    """Sanitize user input with appropriate method based on content type.

    This is the main entry point for sanitizing user-provided content.

    Args:
        content: User input to sanitize
        allow_html: Whether to allow safe HTML tags (True) or escape all HTML (False)
        max_length: Optional maximum length

    Returns:
        Sanitized content

    Example:
        >>> sanitize_user_input("Plain text", allow_html=False)
        "Plain text"

        >>> sanitize_user_input("<p>Rich text</p>", allow_html=True)
        "<p>Rich text</p>"

        >>> sanitize_user_input("<script>alert('XSS')</script>", allow_html=True)
        ""
    """
    if not content:
        return ""

    if allow_html:
        result = sanitize_html(content)
    else:
        result = sanitize_text(content, max_length)

    return result
