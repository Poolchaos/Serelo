# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Middleware for tracking session activity.

This middleware updates the last activity timestamp for authenticated sessions,
ensuring that active sessions don't expire due to inactivity timeout.
"""

import logging
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.security import decode_token
from app.db.redis import get_redis
from app.services.session_manager import get_session_manager

logger = logging.getLogger(__name__)


class SessionActivityMiddleware(BaseHTTPMiddleware):
    """Middleware that updates session activity on each authenticated request.

    This middleware:
    1. Extracts the JWT token from the Authorization header
    2. Decodes the token to get the session ID (jti)
    3. Updates the session's last_activity timestamp in Redis
    4. Prevents active sessions from expiring due to inactivity

    Only authenticated requests with valid JWTs will have their activity tracked.
    Failed token decoding or missing tokens are silently ignored.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process the request and update session activity if authenticated.

        Args:
            request: The incoming HTTP request
            call_next: The next middleware or endpoint handler

        Returns:
            Response: The HTTP response from the next handler
        """
        # Process the request first
        response = await call_next(request)

        # Only track activity for authenticated requests
        authorization = request.headers.get("authorization")
        if not authorization:
            return response

        # Extract token from "Bearer <token>" format
        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return response

        token = parts[1]

        # Try to update session activity (non-blocking)
        try:
            # Decode token to get session ID
            payload = decode_token(token)
            if not payload:
                return response

            session_id = payload.get("jti")
            if not session_id:
                return response

            # Update session activity
            redis_client = await get_redis()
            session_manager = get_session_manager(redis_client)

            # Only update if session exists (silently ignore if session was destroyed)
            session = await session_manager.get_session(session_id)
            if session:
                # Session manager already updated last_activity via get_session
                # but we can also explicitly update to ensure it's tracked
                logger.debug(f"Session {session_id} activity tracked")

        except Exception as e:
            # Never fail the request due to session tracking errors
            logger.error(f"Failed to update session activity: {e}")

        return response
