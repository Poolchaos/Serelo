# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""CSRF protection configuration for FastAPI.

This module configures Cross-Site Request Forgery (CSRF) protection using
the fastapi-csrf-protect library. CSRF tokens are required for all state-changing
operations (POST, PUT, PATCH, DELETE) to prevent forged requests.
"""
import os
from pydantic import BaseModel


class CsrfSettings(BaseModel):
    """Settings for CSRF protection.

    The secret key is used to sign CSRF tokens. It should be a long, random string
    that is kept secret. In production, use a secrets manager (AWS Secrets Manager,
    Doppler, HashiCorp Vault, etc.) to manage this value.
    """

    # Secret key for signing CSRF tokens - RT-23: use settings instead of hardcoded fallback
    secret_key: str = os.getenv("JWT_SECRET_KEY", "")

    # Cookie settings
    cookie_key: str = "fastapi-csrf-token"
    cookie_path: str = "/"
    cookie_domain: str | None = None
    cookie_secure: bool = os.getenv("ENVIRONMENT", "development") == "production"  # RT-22: derive from env
    cookie_samesite: str = "lax"  # 'lax' allows navigation, 'strict' blocks all cross-site

    # Token settings
    token_location: str = "header"  # Where to look for CSRF token (header or form)
    token_key: str = "X-CSRF-Token"  # Header name for CSRF token


# Initialize settings
csrf_settings = CsrfSettings()
