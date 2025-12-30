# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Paystack integration service for South African billing."""
import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

import httpx
from fastapi import HTTPException, status

from app.core.config import settings
from app.models.billing import PLAN_DEFINITIONS, get_post_limit_for_plan
from app.schemas.billing import PlanType, PaymentStatus

logger = logging.getLogger(__name__)


class PaystackService:
    """Service for Paystack payment processing."""

    def __init__(self):
        """Initialize Paystack service."""
        self.base_url = "https://api.paystack.co"
        self.secret_key = settings.PAYSTACK_SECRET_KEY
        self.public_key = settings.PAYSTACK_PUBLIC_KEY

        # Allow service to be created even without keys (for testing/development)
        self._initialized = bool(self.secret_key)

        if not self._initialized:
            logger.warning("PAYSTACK_SECRET_KEY not configured - Paystack functionality will be disabled")

    def _check_initialized(self):
        """Check if service is properly initialized."""
        if not self._initialized:
            raise ValueError("Paystack service not configured. Please set PAYSTACK_SECRET_KEY environment variable.")

    def _get_headers(self) -> Dict[str, str]:
        """Get headers for Paystack API requests."""
        self._check_initialized()
        return {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make HTTP request to Paystack API."""
        url = f"{self.base_url}/{endpoint}"
        headers = self._get_headers()

        async with httpx.AsyncClient() as client:
            try:
                if method.upper() == "GET":
                    response = await client.get(url, headers=headers, params=data)
                else:
                    response = await client.request(
                        method, url, headers=headers, json=data
                    )

                response.raise_for_status()
                return response.json()

            except httpx.HTTPStatusError as e:
                error_detail = f"Paystack API error: {e.response.status_code}"
                try:
                    error_data = e.response.json()
                    if error_data.get("message"):
                        error_detail = error_data["message"]
                except:
                    pass

                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=error_detail
                )
            except httpx.RequestError as e:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Payment service temporarily unavailable"
                )

    async def create_customer(self, email: str, first_name: str, last_name: str) -> str:
        """Create a Paystack customer and return customer code."""
        data = {
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
        }

        response = await self._make_request("POST", "customer", data)

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create customer profile"
            )

        return response["data"]["customer_code"]

    async def initialize_transaction(
        self,
        email: str,
        amount: float,
        plan_type: PlanType,
        callback_url: Optional[str] = None,
        customer_code: Optional[str] = None,
        currency: str = "ZAR",
    ) -> Dict[str, Any]:
        """Initialize a Paystack transaction."""
        # Convert to kobo (ZAR cents)
        amount_kobo = int(float(amount) * 100)

        data = {
            "email": email,
            "amount": amount_kobo,
            "currency": currency,
            "metadata": {
                "plan_type": plan_type.value,
                "cancel_action": f"{settings.FRONTEND_URL}/billing/cancelled"
            }
        }

        if callback_url:
            data["callback_url"] = callback_url

        if customer_code:
            data["customer"] = customer_code

        response = await self._make_request("POST", "transaction/initialize", data)

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to initialize payment"
            )

        return {
            "authorization_url": response["data"]["authorization_url"],
            "access_code": response["data"]["access_code"],
            "reference": response["data"]["reference"]
        }

    async def verify_transaction(self, reference: str) -> Dict[str, Any]:
        """Verify a Paystack transaction."""
        response = await self._make_request("GET", f"transaction/verify/{reference}")

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to verify transaction"
            )

        return response["data"]

    async def create_plan(self, plan_type: PlanType, currency: str = "ZAR") -> str:
        """Create a Paystack plan and return plan code."""
        plan_info = PLAN_DEFINITIONS[plan_type]

        if plan_type == PlanType.FREE:
            raise ValueError("Cannot create billing plan for free tier")

        # Convert to kobo (ZAR cents)
        amount_kobo = int(plan_info["price"] * 100)

        # Handle unlimited posts
        post_limit = get_post_limit_for_plan(plan_type)
        post_limit_text = "unlimited posts" if post_limit == -1 else f"{post_limit} posts"

        data = {
            "name": f"Serelo {plan_info['name']} Plan",
            "interval": "monthly",
            "amount": amount_kobo,
            "currency": currency,
            "description": f"Monthly subscription for {post_limit_text}",
        }

        response = await self._make_request("POST", "plan", data)

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create subscription plan"
            )

        return response["data"]["plan_code"]

    async def create_subscription(
        self,
        customer_code: str,
        plan_code: str,
        authorization_code: str,
    ) -> Dict[str, Any]:
        """Create a Paystack subscription."""
        data = {
            "customer": customer_code,
            "plan": plan_code,
            "authorization": authorization_code,
        }

        response = await self._make_request("POST", "subscription", data)

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create subscription"
            )

        return response["data"]

    async def cancel_subscription(self, subscription_code: str, token: str) -> bool:
        """Cancel a Paystack subscription."""
        data = {"token": token}

        response = await self._make_request(
            "POST", f"subscription/disable", data
        )

        return response.get("status", False)

    def verify_webhook_signature(self, payload: str, signature: str) -> bool:
        """
        Verify Paystack webhook signature.
        Paystack signs webhook payloads with your secret key using HMAC SHA512.
        """
        if not self.secret_key:
            logger.warning("Cannot verify webhook signature - PAYSTACK_SECRET_KEY not configured")
            return False

        expected_signature = hmac.new(
            self.secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()

        return hmac.compare_digest(expected_signature, signature)

    def parse_webhook_event(self, payload: str) -> Dict[str, Any]:
        """Parse Paystack webhook event."""
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid webhook payload"
            )

    async def get_customer(self, customer_code: str) -> Dict[str, Any]:
        """Get customer details from Paystack."""
        response = await self._make_request("GET", f"customer/{customer_code}")

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Customer not found"
            )

        return response["data"]

    async def get_subscription(self, subscription_code: str) -> Dict[str, Any]:
        """Get subscription details from Paystack."""
        response = await self._make_request("GET", f"subscription/{subscription_code}")

        if not response.get("status"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription not found"
            )

        return response["data"]


# Global service instance
paystack_service = PaystackService()