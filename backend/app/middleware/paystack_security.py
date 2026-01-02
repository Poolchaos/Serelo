# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
FastAPI middleware for Paystack webhook security verification.

This middleware ensures that all webhook requests are authenticated
using HMAC SHA512 signature verification. Protects against:
1. Spoofed webhook requests from unauthorized sources
2. Man-in-the-middle attacks (tampered payloads)
3. Replay attacks (when combined with timestamp validation)

The middleware validates the X-Paystack-Signature header against
the request body using the Paystack secret key.

Usage in FastAPI app:
    from app.middleware.paystack_security import PaystackWebhookMiddleware

    app.add_middleware(
        PaystackWebhookMiddleware,
        webhook_path="/api/v1/billing/webhook",
        secret_key=settings.PAYSTACK_SECRET_KEY
    )
"""
import hmac
import hashlib
import logging
from typing import Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class PaystackWebhookMiddleware(BaseHTTPMiddleware):
    """
    Middleware to verify Paystack webhook signatures.

    Applies signature verification only to designated webhook endpoints,
    allowing other routes to pass through unchanged.

    Args:
        app: FastAPI application instance
        webhook_path: Path to webhook endpoint (e.g., "/api/v1/billing/webhook")
        secret_key: Paystack secret key for signature verification
        require_signature: If True, reject requests without signature (default: True)
    """

    def __init__(
        self,
        app,
        webhook_path: str = "/api/v1/billing/webhook",
        secret_key: str = None,
        require_signature: bool = True
    ):
        super().__init__(app)
        self.webhook_path = webhook_path
        self.secret_key = secret_key
        self.require_signature = require_signature

        if not secret_key:
            logger.warning(
                "PaystackWebhookMiddleware initialized without secret_key. "
                "Webhook signature verification will be disabled."
            )

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and verify webhook signature if applicable.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler

        Returns:
            HTTP response from downstream handlers or error response
        """
        # Only verify webhook endpoint
        if request.url.path != self.webhook_path:
            return await call_next(request)

        # Only verify POST requests (webhooks are always POST)
        if request.method != "POST":
            return await call_next(request)

        # Extract signature from header
        signature = request.headers.get("X-Paystack-Signature") or request.headers.get("x-paystack-signature")

        if not signature:
            if self.require_signature:
                logger.warning(
                    f"Webhook request rejected: Missing X-Paystack-Signature header. "
                    f"IP: {request.client.host if request.client else 'unknown'}"
                )
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"error": "Missing webhook signature"}
                )
            else:
                logger.info("Webhook received without signature (signature not required)")
                return await call_next(request)

        # Read request body for verification
        body_bytes = await request.body()
        body_str = body_bytes.decode('utf-8')

        # Verify signature
        if not self._verify_signature(body_str, signature):
            logger.error(
                f"Webhook request rejected: Invalid signature. "
                f"IP: {request.client.host if request.client else 'unknown'}, "
                f"Signature: {signature[:20]}..."
            )
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"error": "Invalid webhook signature"}
            )

        logger.info(f"Webhook signature verified successfully. IP: {request.client.host if request.client else 'unknown'}")

        # Signature valid - proceed to endpoint
        # Note: We need to reconstruct the request with the body since we consumed it
        async def receive():
            return {"type": "http.request", "body": body_bytes}

        request._receive = receive

        return await call_next(request)

    def _verify_signature(self, payload: str, signature: str) -> bool:
        """
        Verify Paystack webhook signature using HMAC SHA512.

        Paystack signs webhook payloads with your secret key using HMAC SHA512.
        This ensures the webhook came from Paystack and wasn't tampered with.

        Args:
            payload: Raw request body as string
            signature: X-Paystack-Signature header value

        Returns:
            True if signature is valid, False otherwise
        """
        if not self.secret_key:
            logger.warning("Cannot verify signature: secret_key not configured")
            return False

        try:
            # Generate expected signature
            expected_signature = hmac.new(
                self.secret_key.encode('utf-8'),
                payload.encode('utf-8'),
                hashlib.sha512
            ).hexdigest()

            # Use timing-safe comparison to prevent timing attacks
            is_valid = hmac.compare_digest(expected_signature, signature)

            if not is_valid:
                logger.debug(
                    f"Signature mismatch. Expected: {expected_signature[:20]}..., "
                    f"Got: {signature[:20]}..."
                )

            return is_valid

        except Exception as e:
            logger.error(f"Error verifying webhook signature: {e}")
            return False


class PaystackWebhookValidator:
    """
    Standalone validator for Paystack webhook signatures.

    Use this when you want to verify signatures without middleware
    (e.g., in unit tests, or manual validation in endpoints).

    Example:
        validator = PaystackWebhookValidator(settings.PAYSTACK_SECRET_KEY)
        if validator.verify(payload, signature):
            # Process webhook
            pass
        else:
            # Reject webhook
            raise HTTPException(status_code=401, detail="Invalid signature")
    """

    def __init__(self, secret_key: str):
        """
        Initialize validator with Paystack secret key.

        Args:
            secret_key: Paystack secret key for HMAC verification
        """
        self.secret_key = secret_key

    def verify(self, payload: str, signature: str) -> bool:
        """
        Verify webhook signature.

        Args:
            payload: Raw request body as string
            signature: X-Paystack-Signature header value

        Returns:
            True if signature is valid, False otherwise
        """
        if not self.secret_key:
            return False

        try:
            expected_signature = hmac.new(
                self.secret_key.encode('utf-8'),
                payload.encode('utf-8'),
                hashlib.sha512
            ).hexdigest()

            return hmac.compare_digest(expected_signature, signature)

        except Exception as e:
            logger.error(f"Error verifying webhook signature: {e}")
            return False

    def generate_signature(self, payload: str) -> str:
        """
        Generate HMAC signature for a payload.

        Useful for testing webhook handlers.

        Args:
            payload: Request body as string

        Returns:
            HMAC SHA512 signature (hex string)

        Example:
            validator = PaystackWebhookValidator(secret_key)
            test_payload = '{"event":"charge.success","data":{}}'
            signature = validator.generate_signature(test_payload)

            # Now send test webhook with signature header
            response = client.post(
                "/webhook",
                headers={"X-Paystack-Signature": signature},
                content=test_payload
            )
        """
        if not self.secret_key:
            raise ValueError("Cannot generate signature without secret_key")

        return hmac.new(
            self.secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()
