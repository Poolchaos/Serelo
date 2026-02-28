# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
PII Redaction Utilities

Provides utilities to redact Personally Identifiable Information (PII) from logs,
ensuring GDPR compliance and adherence to security best practices.

Rule R-007: Never log secrets or PII; validate untrusted input
GDPR Art. 5(1)(f): Data minimization and security
"""

import re
from typing import Any, Dict, Optional
from email.utils import parseaddr


def redact_email(email: str) -> str:
    """
    Redact email address for logging while preserving domain info for debugging.

    Examples:
        user@example.com -> u***@e***le.com
        test.user+tag@subdomain.example.org -> t***@s***.example.org

    Args:
        email: Email address to redact

    Returns:
        Redacted email string safe for logging
    """
    if not email or '@' not in email:
        return '[INVALID_EMAIL]'

    try:
        # Use email.utils to properly parse email (handles edge cases)
        _, parsed_email = parseaddr(email)
        if not parsed_email or '@' not in parsed_email:
            return '[INVALID_EMAIL]'

        local, domain = parsed_email.split('@', 1)

        # Redact local part: show first char + ***
        redacted_local = f"{local[0]}***" if local else "***"

        # Redact domain: show first char of each part + *** except TLD
        domain_parts = domain.split('.')
        if len(domain_parts) >= 2:
            # Keep TLD visible, redact everything else
            tld = domain_parts[-1]
            redacted_domain_parts = [f"{part[0]}***" if part else "***" for part in domain_parts[:-1]]
            redacted_domain = '.'.join(redacted_domain_parts + [tld])
        else:
            redacted_domain = f"{domain[0]}***" if domain else "***"

        return f"{redacted_local}@{redacted_domain}"
    except Exception:
        return '[REDACTED_EMAIL]'


def redact_token(token: str, visible_chars: int = 8) -> str:
    """
    Redact authentication tokens while preserving prefix for debugging.

    Examples:
        sk-proj-abc123xyz -> sk-proj-***
        eyJhbGciOiJIUzI1... -> eyJhbGci***

    Args:
        token: Token to redact
        visible_chars: Number of characters to keep visible at start

    Returns:
        Redacted token string safe for logging
    """
    if not token:
        return '[NO_TOKEN]'

    if len(token) <= visible_chars:
        return '***'

    return f"{token[:visible_chars]}***"


def redact_user_id(user_id: Any) -> str:
    """
    Redact user ID for logging. Shows first 8 chars only.

    Args:
        user_id: User ID (string or ObjectId)

    Returns:
        Redacted user ID string
    """
    if not user_id:
        return '[NO_USER_ID]'

    user_id_str = str(user_id)
    if len(user_id_str) <= 8:
        return user_id_str

    return f"{user_id_str[:8]}***"


def redact_ip_address(ip: str) -> str:
    """
    Redact IP address for logging (GDPR considers IP addresses as PII).

    Examples:
        192.168.1.100 -> 192.168.x.x
        2001:0db8:85a3::8a2e:0370:7334 -> 2001:0db8:x:x:x:x:x:x

    Args:
        ip: IP address to redact

    Returns:
        Redacted IP address string
    """
    if not ip:
        return '[NO_IP]'

    # IPv4
    if '.' in ip and ':' not in ip:
        parts = ip.split('.')
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.x.x"

    # IPv6
    if ':' in ip:
        parts = ip.split(':')
        if len(parts) >= 2:
            return f"{parts[0]}:{parts[1]}:x:x:x:x:x:x"

    return '[REDACTED_IP]'


def redact_phone_number(phone: str) -> str:
    """
    Redact phone number for logging.

    Examples:
        +1-555-123-4567 -> +1-***-***-4567
        0821234567 -> ***4567

    Args:
        phone: Phone number to redact

    Returns:
        Redacted phone number string
    """
    if not phone:
        return '[NO_PHONE]'

    # Keep last 4 digits, redact rest
    digits = re.sub(r'\D', '', phone)
    if len(digits) >= 4:
        return f"***{digits[-4:]}"
    else:
        return "***"


def redact_dict(data: Dict[str, Any], sensitive_keys: Optional[set] = None) -> Dict[str, Any]:
    """
    Redact sensitive fields in a dictionary for logging.

    Args:
        data: Dictionary to redact
        sensitive_keys: Set of key names to redact (case-insensitive)
                       Defaults to common PII fields

    Returns:
        New dictionary with sensitive values redacted
    """
    if sensitive_keys is None:
        sensitive_keys = {
            'email', 'password', 'token', 'access_token', 'refresh_token',
            'secret', 'api_key', 'private_key', 'hashed_password',
            'phone', 'phone_number', 'ssn', 'social_security',
            'credit_card', 'card_number', 'cvv', 'ip_address',
            'address', 'street', 'postal_code', 'zip_code'
        }

    redacted = {}
    for key, value in data.items():
        key_lower = key.lower()

        # Check if key is sensitive
        if any(sensitive in key_lower for sensitive in sensitive_keys):
            if 'email' in key_lower and isinstance(value, str):
                redacted[key] = redact_email(value)
            elif 'token' in key_lower and isinstance(value, str):
                redacted[key] = redact_token(value)
            elif 'phone' in key_lower and isinstance(value, str):
                redacted[key] = redact_phone_number(value)
            elif 'ip' in key_lower and isinstance(value, str):
                redacted[key] = redact_ip_address(value)
            else:
                redacted[key] = '[REDACTED]'
        elif isinstance(value, dict):
            redacted[key] = redact_dict(value, sensitive_keys)
        elif isinstance(value, list):
            redacted[key] = [
                redact_dict(item, sensitive_keys) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            redacted[key] = value

    return redacted


def sanitize_for_logging(obj: Any, context: str = "") -> str:
    """
    General-purpose sanitizer for logging any object safely.

    Examples:
        user = User(email="test@example.com", id="123")
        logger.info(f"User data: {sanitize_for_logging(user)}")
        # Logs: User data: User(id=123, email=t***@e***.com)

    Args:
        obj: Object to sanitize
        context: Optional context string to prepend

    Returns:
        String representation safe for logging
    """
    if isinstance(obj, dict):
        sanitized = redact_dict(obj)
        return f"{context}{sanitized}" if context else str(sanitized)
    elif isinstance(obj, str):
        # Check if it looks like an email
        if '@' in obj and '.' in obj:
            return redact_email(obj)
        # Check if it looks like a token
        elif len(obj) > 20 and re.match(r'^[A-Za-z0-9\-_\.]+$', obj):
            return redact_token(obj)
        else:
            return obj
    elif hasattr(obj, '__dict__'):
        # Object with attributes
        sanitized = redact_dict(obj.__dict__)
        class_name = obj.__class__.__name__
        return f"{context}{class_name}({sanitized})" if context else f"{class_name}({sanitized})"
    else:
        return str(obj)


# Convenience aliases
redact_pii = sanitize_for_logging
safe_log = sanitize_for_logging


# ── PII scrubbing for LLM inputs (RT-13) ──

# Patterns for common PII types found in user documents
_EMAIL_RE = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b'
)
_PHONE_RE = re.compile(
    r'(?:\+?\d{1,3}[\s\-]?)?\(?\d{2,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4}\b'
)
_SA_ID_RE = re.compile(r'\b\d{13}\b')  # South African ID numbers (13 digits)


def scrub_pii_for_llm(text: str) -> str:
    """Replace common PII patterns in text before sending to external LLM providers.

    This is a defense-in-depth measure to reduce the risk of leaking
    personal data to third-party AI services.  It replaces emails,
    phone numbers, and SA ID numbers with placeholder tokens.

    Args:
        text: Raw text that may contain PII.

    Returns:
        Text with PII patterns replaced by safe placeholders.
    """
    if not text:
        return text
    text = _EMAIL_RE.sub('[EMAIL_REDACTED]', text)
    # SA ID before phone - 13-digit numbers are more specific
    text = _SA_ID_RE.sub('[ID_REDACTED]', text)
    text = _PHONE_RE.sub('[PHONE_REDACTED]', text)
    return text
