# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Pydantic validators for input sanitization.

Provides reusable field validators that can be applied to Pydantic models
to automatically sanitize user input.
"""
from typing import Any

from pydantic import field_validator

from app.core.input_sanitization import sanitize_text, sanitize_html, sanitize_user_input


def sanitize_string_field(allow_html: bool = False, max_length: int = None):
    """Create a Pydantic field validator for string sanitization.

    Args:
        allow_html: Whether to allow safe HTML tags
        max_length: Maximum length for the field

    Returns:
        Field validator function

    Example:
        class UserProfile(BaseModel):
            username: str
            bio: str

            _sanitize_username = field_validator('username')(
                sanitize_string_field(allow_html=False, max_length=50)
            )
            _sanitize_bio = field_validator('bio')(
                sanitize_string_field(allow_html=True, max_length=500)
            )
    """
    def validator(cls, v: Any) -> str:
        if v is None:
            return v
        if not isinstance(v, str):
            v = str(v)
        return sanitize_user_input(v, allow_html=allow_html, max_length=max_length)

    return validator


# Pre-configured validators for common use cases
validate_plain_text = sanitize_string_field(allow_html=False)
validate_rich_text = sanitize_string_field(allow_html=True)
validate_username = sanitize_string_field(allow_html=False, max_length=50)
validate_title = sanitize_string_field(allow_html=False, max_length=200)
validate_description = sanitize_string_field(allow_html=True, max_length=5000)
