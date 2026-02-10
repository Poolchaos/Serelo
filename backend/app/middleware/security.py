# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Security headers middleware for FastAPI.

This middleware adds essential security headers to all HTTP responses to enable
browser-level security protections against common web vulnerabilities.
"""
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware that adds security headers to all responses.

    Headers added:
    - Content-Security-Policy: Restricts sources for scripts, styles, and other resources
    - X-Content-Type-Options: Prevents MIME type sniffing
    - X-Frame-Options: Prevents clickjacking attacks
    - Referrer-Policy: Controls referrer information sent with requests
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and add security headers to response.

        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler in the chain

        Returns:
            Response with security headers added
        """
        # Call the next middleware/route handler
        response = await call_next(request)

        # Content Security Policy - Restricts resource loading to same origin
        # This prevents XSS attacks by blocking inline scripts and external resources
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self' https://*.ingest.sentry.io https://*.sentry.io https://*.posthog.com https://us.i.posthog.com; "
            "frame-ancestors 'none'"
        )

        # X-Content-Type-Options - Prevents MIME type sniffing
        # Browsers will not try to guess the MIME type, reducing exposure to drive-by downloads
        response.headers["X-Content-Type-Options"] = "nosniff"

        # X-Frame-Options - Prevents clickjacking
        # Prevents the page from being displayed in frames/iframes
        response.headers["X-Frame-Options"] = "DENY"

        # Referrer-Policy - Controls referrer information
        # Sends referrer for same-origin requests, only origin for cross-origin HTTPS requests
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # X-XSS-Protection - Legacy XSS filter (for older browsers)
        # Modern browsers use CSP instead, but this provides defense-in-depth
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Strict-Transport-Security (HSTS) - Forces HTTPS for 1 year + subdomains
        # preload allows inclusion in browser HSTS preload lists
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )

        # Permissions-Policy - Restricts browser features
        # Disables camera, microphone, geolocation, and payment APIs
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )

        return response
