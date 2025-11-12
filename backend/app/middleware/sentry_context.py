# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Middleware to attach user context to Sentry error reports."""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.sentry import set_user_context, clear_user_context
from app.core.security import decode_token


class SentryContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware to extract user information from JWT tokens and attach to Sentry.
    
    This enriches error reports with user context (ID, email, plan) automatically
    for all authenticated requests, without requiring manual context setting
    in each endpoint.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request and attach user context to Sentry if authenticated.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler
            
        Returns:
            HTTP response from downstream handlers
        """
        # Extract JWT token from Authorization header
        auth_header = request.headers.get("Authorization", "")
        
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]  # Remove "Bearer " prefix
            
            # Decode token to get user information
            payload = decode_token(token)
            
            if payload:
                user_id = payload.get("sub")  # Subject = user ID
                email = payload.get("email")
                plan_type = payload.get("plan", "free")
                
                if user_id and email:
                    # Attach user context to Sentry for this request
                    set_user_context(
                        user_id=user_id,
                        email=email,
                        plan_type=plan_type
                    )
        
        # Process request
        try:
            response = await call_next(request)
            return response
        finally:
            # Clear user context after request to avoid leaking to next request
            # (Important for async environments)
            clear_user_context()
