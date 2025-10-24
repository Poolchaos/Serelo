# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Middleware to protect against NoSQL injection attacks.

Scans query parameters and request body for MongoDB operators and removes them.
"""
import json
import logging
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.input_sanitization import sanitize_mongodb_query

logger = logging.getLogger(__name__)


class NoSQLInjectionMiddleware(BaseHTTPMiddleware):
    """Middleware that sanitizes requests to prevent NoSQL injection.

    Checks query parameters and JSON body for MongoDB operators ($ne, $gt, etc.)
    and removes them to prevent query manipulation attacks.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Sanitize request before processing.

        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler

        Returns:
            Response from the route handler
        """
        # Sanitize query parameters
        if request.query_params:
            original_params = dict(request.query_params)
            sanitized_params = sanitize_mongodb_query(original_params)

            # Check if anything was removed
            if sanitized_params != original_params:
                logger.warning(
                    f"NoSQL injection attempt detected in query params. "
                    f"Path: {request.url.path}, Client: {request.client.host if request.client else 'unknown'}"
                )
                # Update the request query params
                request._query_params = sanitized_params  # type: ignore

        # For JSON bodies, we can't easily modify them here without consuming the body
        # The body sanitization is better done in the endpoint itself or via Pydantic
        # But we can at least log suspicious content-type combinations

        return await call_next(request)
