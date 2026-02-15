# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Request size limit middleware for FastAPI.

Protects against DoS attacks from oversized request bodies.
"""
import logging
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

# Size limits by endpoint type
MAX_JSON_BODY_SIZE = 1 * 1024 * 1024  # 1 MB for JSON API requests
MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50 MB for file uploads (checked separately in upload handlers)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Middleware that enforces request body size limits.

    Prevents memory exhaustion from oversized requests by checking
    Content-Length header before reading the body.

    Note: File uploads have separate limits in their specific endpoints
    (e.g., 20MB for documents in sources.py).
    """

    def __init__(self, app, max_body_size: int = MAX_JSON_BODY_SIZE):
        """Initialize middleware with size limit.

        Args:
            app: FastAPI application
            max_body_size: Maximum allowed body size in bytes (default 1MB)
        """
        super().__init__(app)
        self.max_body_size = max_body_size

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Check request size before processing.

        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler

        Returns:
            Response or error if size exceeded
        """
        # Skip size check for file upload endpoints (they have their own validation)
        # S1-03 Fix: Updated paths to match actual routes with dynamic segments
        # - /api/v1/sources/projects/{project_id}/sources -> source file uploads (20MB limit in handler)
        # - /api/v1/projects/{project_id}/links/import-csv -> links CSV import
        # - /api/v1/posts/projects/{project_id}/generate-bulk -> bulk CSV upload
        upload_path_prefixes = [
            "/api/v1/sources/projects/",  # Source file uploads
            "/api/v1/posts/projects/",    # Bulk generation CSV uploads
        ]
        upload_path_suffixes = [
            "/links/import-csv",          # Links CSV import (under /api/v1/projects/{id}/links/)
        ]

        path = request.url.path

        # Check prefix matches (for paths starting with upload routes)
        if any(path.startswith(prefix) for prefix in upload_path_prefixes):
            return await call_next(request)

        # Check suffix matches (for paths ending with upload routes)
        if any(path.endswith(suffix) for suffix in upload_path_suffixes):
            return await call_next(request)

        # Check Content-Length header
        content_length = request.headers.get("content-length")

        if content_length:
            content_length = int(content_length)

            if content_length > self.max_body_size:
                logger.warning(
                    f"Request rejected: body size {content_length} bytes exceeds limit "
                    f"{self.max_body_size} bytes. Path: {request.url.path}, "
                    f"Method: {request.method}, Client: {request.client.host if request.client else 'unknown'}"
                )

                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": (
                            f"Request body too large. Maximum size is "
                            f"{self.max_body_size // 1024 // 1024} MB. "
                            f"Your request is {content_length // 1024 // 1024} MB."
                        )
                    },
                )

        return await call_next(request)
