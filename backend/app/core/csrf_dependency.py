# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""CSRF validation dependency for FastAPI endpoints.

This module provides a FastAPI dependency that validates CSRF tokens on
state-changing operations (POST, PUT, PATCH, DELETE).
"""
from fastapi import Depends, Request
from fastapi_csrf_protect import CsrfProtect


async def validate_csrf(
    request: Request,
    csrf_protect: CsrfProtect = Depends()
):
    """Validate CSRF token for state-changing operations.

    This dependency should be added to POST, PUT, PATCH, and DELETE endpoints
    to enforce CSRF protection. GET, HEAD, and OPTIONS methods are safe and
    don't require CSRF validation.

    Args:
        request: The incoming HTTP request
        csrf_protect: CSRF protection instance

    Raises:
        CsrfProtectError: If CSRF token is missing or invalid

    Example:
        @router.post("/projects", dependencies=[Depends(validate_csrf)])
        async def create_project(...):
            ...
    """
    # Only validate CSRF for state-changing methods
    if request.method in ["POST", "PUT", "PATCH", "DELETE"]:
        await csrf_protect.validate_csrf(request)
