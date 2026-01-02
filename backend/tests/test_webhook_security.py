# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for Paystack webhook security middleware and signature verification.

Tests cover:
1. Valid signature verification (200 OK)
2. Invalid/tampered signature rejection (401 Unauthorized)
3. Missing signature rejection (401 Unauthorized)
4. Timing-safe comparison (prevents timing attacks)
5. Middleware integration with FastAPI

These tests validate that webhook endpoints are protected against:
- Spoofed requests from unauthorized sources
- Man-in-the-middle attacks (payload tampering)
- Timing attacks on signature comparison

Run in Docker:
    docker-compose exec api pytest tests/test_webhook_security.py -v
"""
import pytest
import hmac
import hashlib
import json
from unittest.mock import Mock, AsyncMock, patch
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient

from app.middleware.paystack_security import (
    PaystackWebhookMiddleware,
    PaystackWebhookValidator
)


class TestPaystackWebhookValidator:
    """Test suite for PaystackWebhookValidator standalone class."""

    def test_valid_signature_returns_true(self):
        """
        Test: Valid HMAC signature verification returns True.

        Case A: Valid Signature (Expect 200 OK)
        """
        secret_key = "sk_test_secret123"
        payload = '{"event":"charge.success","data":{"reference":"ref123","amount":500000}}'

        # Generate valid signature
        expected_signature = hmac.new(
            secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        validator = PaystackWebhookValidator(secret_key)
        assert validator.verify(payload, expected_signature) is True

    def test_invalid_signature_returns_false(self):
        """
        Test: Invalid signature verification returns False.

        Case B: Invalid/Tampered Signature (Expect 401 Unauthorized)
        """
        secret_key = "sk_test_secret123"
        payload = '{"event":"charge.success","data":{"reference":"ref123"}}'
        invalid_signature = "invalid_signature_12345abcdef"

        validator = PaystackWebhookValidator(secret_key)
        assert validator.verify(payload, invalid_signature) is False

    def test_tampered_payload_fails_verification(self):
        """
        Test: Signature fails if payload is modified after signing.

        This proves that signature verification detects payload tampering.
        """
        secret_key = "sk_test_secret123"
        original_payload = '{"event":"charge.success","data":{"amount":50000}}'
        tampered_payload = '{"event":"charge.success","data":{"amount":99999}}'  # Changed amount

        # Generate signature for original payload
        signature = hmac.new(
            secret_key.encode('utf-8'),
            original_payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        validator = PaystackWebhookValidator(secret_key)

        # Verification should fail with tampered payload
        assert validator.verify(tampered_payload, signature) is False

    def test_timing_safe_comparison_used(self):
        """
        Test: Signature comparison uses hmac.compare_digest (timing-safe).

        This prevents timing attacks where attacker measures comparison time
        to guess signature byte-by-byte.
        """
        secret_key = "sk_test_secret123"
        payload = '{"event":"test"}'

        correct_signature = hmac.new(
            secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        # Create signature differing by last character
        wrong_signature = correct_signature[:-1] + ('0' if correct_signature[-1] != '0' else '1')

        validator = PaystackWebhookValidator(secret_key)

        # Both should complete in similar time (no early exit)
        # We can't measure timing in unit test, but we verify correct signature works
        assert validator.verify(payload, correct_signature) is True
        assert validator.verify(payload, wrong_signature) is False

    def test_generate_signature_helper(self):
        """
        Test: generate_signature() helper creates valid signatures.

        This is useful for testing webhook handlers.
        """
        secret_key = "sk_test_secret123"
        payload = '{"event":"charge.success"}'

        validator = PaystackWebhookValidator(secret_key)

        # Generate signature
        signature = validator.generate_signature(payload)

        # Should be valid
        assert validator.verify(payload, signature) is True

        # Should be hex string (SHA512 = 128 hex chars)
        assert len(signature) == 128
        assert all(c in '0123456789abcdef' for c in signature)

    def test_empty_secret_key_returns_false(self):
        """
        Test: Validator returns False when secret_key not configured.
        """
        validator = PaystackWebhookValidator(secret_key=None)

        payload = '{"event":"test"}'
        signature = "any_signature"

        assert validator.verify(payload, signature) is False

    def test_empty_secret_key_cannot_generate_signature(self):
        """
        Test: Cannot generate signature without secret_key.
        """
        validator = PaystackWebhookValidator(secret_key=None)

        with pytest.raises(ValueError, match="Cannot generate signature without secret_key"):
            validator.generate_signature('{"event":"test"}')


class TestPaystackWebhookMiddleware:
    """Test suite for PaystackWebhookMiddleware integration."""

    def setup_method(self):
        """Create test FastAPI app with middleware."""
        self.secret_key = "sk_test_secret123"
        self.app = FastAPI()

        # Add middleware
        self.app.add_middleware(
            PaystackWebhookMiddleware,
            webhook_path="/api/v1/billing/webhook",
            secret_key=self.secret_key,
            require_signature=True
        )

        # Add webhook endpoint
        @self.app.post("/api/v1/billing/webhook")
        async def webhook_handler(request: Request):
            return {"status": "success"}

        # Add non-webhook endpoint (should not be affected by middleware)
        @self.app.get("/api/v1/health")
        async def health_check():
            return {"status": "ok"}

        self.client = TestClient(self.app)

    def test_valid_signature_allows_request(self):
        """
        Test: Valid webhook signature allows request through (200 OK).

        Case A: Valid Signature (Expect 200 OK)
        """
        payload = '{"event":"charge.success","data":{"reference":"ref123"}}'

        # Generate valid signature
        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        response = self.client.post(
            "/api/v1/billing/webhook",
            headers={"X-Paystack-Signature": signature},
            content=payload
        )

        assert response.status_code == 200
        assert response.json() == {"status": "success"}

    def test_invalid_signature_rejects_request(self):
        """
        Test: Invalid webhook signature rejects request (401 Unauthorized).

        Case B: Invalid/Tampered Signature (Expect 401 Unauthorized)
        """
        payload = '{"event":"charge.success","data":{"reference":"ref123"}}'
        invalid_signature = "invalid_signature_12345abcdef"

        response = self.client.post(
            "/api/v1/billing/webhook",
            headers={"X-Paystack-Signature": invalid_signature},
            content=payload
        )

        assert response.status_code == 401
        assert response.json() == {"error": "Invalid webhook signature"}

    def test_missing_signature_rejects_request(self):
        """
        Test: Missing signature header rejects request (401 Unauthorized).
        """
        payload = '{"event":"charge.success","data":{}}'

        response = self.client.post(
            "/api/v1/billing/webhook",
            content=payload
            # No X-Paystack-Signature header
        )

        assert response.status_code == 401
        assert response.json() == {"error": "Missing webhook signature"}

    def test_tampered_payload_rejected(self):
        """
        Test: Request with tampered payload is rejected.

        Attacker intercepts request and changes payload, but signature
        becomes invalid, so request is rejected.
        """
        original_payload = '{"event":"charge.success","data":{"amount":50000}}'
        tampered_payload = '{"event":"charge.success","data":{"amount":99999}}'

        # Generate signature for original payload
        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            original_payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        # Send tampered payload with original signature
        response = self.client.post(
            "/api/v1/billing/webhook",
            headers={"X-Paystack-Signature": signature},
            content=tampered_payload
        )

        assert response.status_code == 401
        assert response.json() == {"error": "Invalid webhook signature"}

    def test_non_webhook_endpoints_not_affected(self):
        """
        Test: Non-webhook endpoints are not affected by middleware.

        Middleware should only apply to webhook path.
        """
        response = self.client.get("/api/v1/health")

        # Should work without signature
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_get_request_to_webhook_path_not_verified(self):
        """
        Test: GET requests to webhook path bypass verification.

        Webhooks are always POST. GET requests should pass through
        (will be handled by endpoint - likely 405 Method Not Allowed).
        """
        response = self.client.get("/api/v1/billing/webhook")

        # Should not be blocked by middleware
        # (Will get 405 from FastAPI since endpoint is POST only)
        assert response.status_code == 405  # Method Not Allowed

    def test_case_insensitive_signature_header(self):
        """
        Test: Middleware accepts both 'X-Paystack-Signature' and 'x-paystack-signature'.

        HTTP headers are case-insensitive.
        """
        payload = '{"event":"test"}'

        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        # Try lowercase header
        response = self.client.post(
            "/api/v1/billing/webhook",
            headers={"x-paystack-signature": signature},
            content=payload
        )

        assert response.status_code == 200


class TestPaystackWebhookMiddlewareOptional:
    """Test middleware behavior with optional signature verification."""

    def test_missing_signature_allowed_when_not_required(self):
        """
        Test: Missing signature is allowed when require_signature=False.

        Useful for development/testing environments.
        """
        app = FastAPI()

        # Middleware with optional signature
        app.add_middleware(
            PaystackWebhookMiddleware,
            webhook_path="/webhook",
            secret_key="sk_test_secret",
            require_signature=False  # Optional mode
        )

        @app.post("/webhook")
        async def webhook():
            return {"status": "success"}

        client = TestClient(app)

        # Request without signature should succeed
        response = client.post(
            "/webhook",
            content='{"event":"test"}'
        )

        assert response.status_code == 200

    def test_invalid_signature_still_rejected_when_provided(self):
        """
        Test: Invalid signature is still rejected even in optional mode.

        If signature is provided, it must be valid.
        """
        app = FastAPI()

        app.add_middleware(
            PaystackWebhookMiddleware,
            webhook_path="/webhook",
            secret_key="sk_test_secret",
            require_signature=False
        )

        @app.post("/webhook")
        async def webhook():
            return {"status": "success"}

        client = TestClient(app)

        # Request with invalid signature should fail
        response = client.post(
            "/webhook",
            headers={"X-Paystack-Signature": "invalid_signature"},
            content='{"event":"test"}'
        )

        assert response.status_code == 401


class TestWebhookSecurityIntegration:
    """Integration tests for complete webhook security flow."""

    def test_complete_webhook_flow_with_valid_signature(self):
        """
        Integration test: Complete webhook processing with signature verification.

        Simulates realistic Paystack webhook delivery.
        """
        secret_key = "sk_test_secret123"
        app = FastAPI()

        app.add_middleware(
            PaystackWebhookMiddleware,
            webhook_path="/api/v1/billing/webhook",
            secret_key=secret_key
        )

        # Track if handler was called
        handler_called = False
        received_data = None

        @app.post("/api/v1/billing/webhook")
        async def webhook_handler(request: Request):
            nonlocal handler_called, received_data
            handler_called = True
            body = await request.body()
            received_data = json.loads(body.decode('utf-8'))
            return {"status": "success"}

        client = TestClient(app)

        # Simulate Paystack webhook
        webhook_payload = {
            "event": "charge.success",
            "data": {
                "reference": "ref_12345",
                "amount": 500000,
                "currency": "ZAR",
                "status": "success"
            }
        }

        payload_str = json.dumps(webhook_payload)

        # Generate signature (as Paystack would)
        signature = hmac.new(
            secret_key.encode('utf-8'),
            payload_str.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        # Send webhook
        response = client.post(
            "/api/v1/billing/webhook",
            headers={"X-Paystack-Signature": signature},
            content=payload_str
        )

        # Verify success
        assert response.status_code == 200
        assert handler_called is True
        assert received_data == webhook_payload

    def test_attack_scenario_replay_with_modified_amount(self):
        """
        Security test: Attacker tries to replay webhook with modified amount.

        Scenario:
        1. Legitimate webhook for $50 payment captured by attacker
        2. Attacker modifies amount to $500 and replays
        3. Signature becomes invalid → Request rejected
        """
        secret_key = "sk_test_secret123"
        app = FastAPI()

        app.add_middleware(
            PaystackWebhookMiddleware,
            webhook_path="/api/v1/billing/webhook",
            secret_key=secret_key
        )

        @app.post("/api/v1/billing/webhook")
        async def webhook_handler():
            return {"status": "success"}

        client = TestClient(app)

        # Original legitimate webhook
        original_payload = {
            "event": "charge.success",
            "data": {"amount": 5000, "reference": "ref123"}
        }
        original_str = json.dumps(original_payload)

        # Attacker modifies amount
        modified_payload = {
            "event": "charge.success",
            "data": {"amount": 50000, "reference": "ref123"}  # 10x increase
        }
        modified_str = json.dumps(modified_payload)

        # Original signature (valid for original payload)
        original_signature = hmac.new(
            secret_key.encode('utf-8'),
            original_str.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        # Attacker sends modified payload with original signature
        response = client.post(
            "/api/v1/billing/webhook",
            headers={"X-Paystack-Signature": original_signature},
            content=modified_str
        )

        # Attack should be rejected
        assert response.status_code == 401
        assert "Invalid webhook signature" in response.json()["error"]
