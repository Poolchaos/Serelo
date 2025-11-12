# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""
Comprehensive tests for billing email notifications.

Tests cover:
1. Cancel downgrade confirmation email
2. Reactivate subscription confirmation email
3. Payment failure email
4. Email content validation
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta
from bson import ObjectId

from app.schemas.billing import PlanType, SubscriptionStatus
from app.services.email_service import EmailService


class TestCancelDowngradeEmail:
    """Test email sent when user cancels a scheduled downgrade."""

    @pytest.mark.asyncio
    async def test_cancel_downgrade_sends_email(self, authenticated_client, test_user_with_id, db):
        """Test that cancelling downgrade sends confirmation email."""
        user_id = test_user_with_id["_id"]

        # Create subscription with scheduled downgrade
        billing_cycle_end = datetime.utcnow() + timedelta(days=20)
        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": PlanType.BUSINESS,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.PRO,
            "billing_cycle_end": billing_cycle_end,
            "words_used": 15000,
            "words_limit": 750000
        })

        # Mock email service at the instance level
        with patch('app.services.email_service.EmailService.send_downgrade_cancellation_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            # Cancel downgrade
            response = await authenticated_client.post("/api/v1/billing/cancel-downgrade")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["current_plan"] == PlanType.BUSINESS
            assert data["cancelled_downgrade_to"] == PlanType.PRO

            # Verify email was sent
            mock_send.assert_called_once()
            call_args = mock_send.call_args
            assert call_args.kwargs["to_email"] == test_user_with_id["email"]
            assert call_args.kwargs["current_plan"] == PlanType.BUSINESS
            assert call_args.kwargs["cancelled_downgrade_to"] == PlanType.PRO

    @pytest.mark.asyncio
    async def test_cancel_downgrade_continues_on_email_failure(self, authenticated_client, test_user_with_id, db):
        """Test that endpoint succeeds even if email fails."""
        user_id = test_user_with_id["_id"]

        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": PlanType.BUSINESS,
            "status": SubscriptionStatus.ACTIVE,
            "downgrade_to": PlanType.PRO,
            "billing_cycle_end": datetime.utcnow() + timedelta(days=20),
            "words_used": 15000,
            "words_limit": 750000
        })

        # Mock email service to raise exception
        with patch('app.api.v1.billing.EmailService') as MockEmailService:
            mock_email_instance = MockEmailService.return_value
            mock_email_instance.send_downgrade_cancellation_email = AsyncMock(
                side_effect=Exception("SMTP error")
            )

            # Should still succeed despite email failure
            response = await authenticated_client.post("/api/v1/billing/cancel-downgrade")
            assert response.status_code == 200

        # Verify downgrade was cancelled in database
        subscription = await db.subscriptions.find_one({"user_id": user_id})
        assert "downgrade_to" not in subscription or subscription["downgrade_to"] is None

    @pytest.mark.asyncio
    async def test_cancel_downgrade_email_content(self):
        """Test that email contains correct information."""
        email_service = EmailService()

        with patch.object(email_service, '_send_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            result = await email_service.send_downgrade_cancellation_email(
                to_email="test@example.com",
                user_name="John Doe",
                current_plan="business",
                cancelled_downgrade_to="pro",
                billing_cycle_end=datetime(2025, 12, 4)
            )

            assert result is True
            mock_send.assert_called_once()

            # Check email content
            call_args = mock_send.call_args
            subject = call_args[0][1]
            text_body = call_args[0][2]
            html_body = call_args[0][3]

            assert "Downgrade Cancelled" in subject
            assert "BUSINESS" in text_body
            assert "PRO" in text_body
            assert "December 04, 2025" in text_body
            assert "John Doe" in html_body


class TestReactivateSubscriptionEmail:
    """Test email sent when user reactivates cancelled subscription."""

    @pytest.mark.asyncio
    async def test_reactivate_subscription_sends_email(self, authenticated_client, test_user_with_id, db):
        """Test that reactivating subscription sends confirmation email."""
        user_id = test_user_with_id["_id"]

        # Create subscription marked for cancellation
        billing_cycle_end = datetime.utcnow() + timedelta(days=15)
        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "cancel_at_period_end": True,
            "cancelled_at": datetime.utcnow() - timedelta(days=2),
            "cancellation_reason": "Too expensive",
            "billing_cycle_end": billing_cycle_end,
            "words_used": 7500,
            "words_limit": 225000
        })

        # Mock email service at the instance level
        with patch('app.services.email_service.EmailService.send_subscription_reactivation_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            # Reactivate subscription
            response = await authenticated_client.post("/api/v1/billing/reactivate-subscription")

            assert response.status_code == 200
            data = response.json()
            assert data["message"] == "Subscription reactivated successfully"
            assert data["cancel_at_period_end"] is False

            # Verify email was sent
            mock_send.assert_called_once()
            call_args = mock_send.call_args
            assert call_args.kwargs["to_email"] == test_user_with_id["email"]
            assert call_args.kwargs["plan_type"] == PlanType.PRO
            assert call_args.kwargs["words_limit"] == 225000  # 150 posts * 1500 words/post

    @pytest.mark.asyncio
    async def test_reactivate_email_content(self):
        """Test that reactivation email contains correct information."""
        email_service = EmailService()

        with patch.object(email_service, '_send_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            result = await email_service.send_subscription_reactivation_email(
                to_email="test@example.com",
                user_name="Jane Smith",
                plan_type="pro",
                billing_cycle_end=datetime(2025, 11, 20),
                words_limit=225000
            )

            assert result is True
            mock_send.assert_called_once()

            # Check email content
            call_args = mock_send.call_args
            subject = call_args[0][1]
            text_body = call_args[0][2]
            html_body = call_args[0][3]

            assert "Welcome Back" in subject
            assert "PRO" in text_body
            assert "225,000 words" in text_body  # Updated for word-based quotas
            assert "November 20, 2025" in text_body
            assert "Jane Smith" in html_body
            assert "Welcome Back! 🎉" in html_body


class TestPaymentFailureEmail:
    """Test email sent when payment fails."""

    @pytest.mark.asyncio
    async def test_payment_failure_email_content(self):
        """Test that payment failure email contains correct information."""
        email_service = EmailService()

        with patch.object(email_service, '_send_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            result = await email_service.send_payment_failure_email(
                to_email="test@example.com",
                user_name="John Doe",
                plan_name="Pro",
                amount=1499.00,
                retry_date="November 7, 2025",
                currency="ZAR"
            )

            assert result is True
            mock_send.assert_called_once()

            # Check email content
            call_args = mock_send.call_args
            subject = call_args[0][1]
            text_body = call_args[0][2]
            html_body = call_args[0][3]

            assert "Payment Failed" in subject
            assert "Pro" in text_body
            assert "1499.00" in text_body  # Just check the amount, not format
            assert "November 7, 2025" in text_body
            assert "John Doe" in html_body


class TestEmailEdgeCases:
    """Test edge cases and error handling for emails."""

    @pytest.mark.asyncio
    async def test_no_downgrade_to_cancel_returns_404(self, authenticated_client, test_user_with_id, db):
        """Test that cancelling downgrade without scheduled downgrade returns 404."""
        user_id = test_user_with_id["_id"]

        # Create subscription without downgrade_to
        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "words_limit": 225000
        })

        response = await authenticated_client.post("/api/v1/billing/cancel-downgrade")
        assert response.status_code == 404
        assert "No scheduled downgrade found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_no_cancelled_subscription_to_reactivate_returns_404(self, authenticated_client, test_user_with_id, db):
        """Test that reactivating without cancelled subscription returns 404."""
        user_id = test_user_with_id["_id"]

        # Create active subscription not marked for cancellation
        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "cancel_at_period_end": False,
            "words_limit": 225000
        })

        response = await authenticated_client.post("/api/v1/billing/reactivate-subscription")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_reactivate_after_period_end_returns_400(self, authenticated_client, test_user_with_id, db):
        """Test that reactivating after billing period ended returns 400."""
        user_id = test_user_with_id["_id"]

        # Create subscription with period already ended
        await db.subscriptions.insert_one({
            "user_id": user_id,
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.ACTIVE,
            "cancel_at_period_end": True,
            "billing_cycle_end": datetime.utcnow() - timedelta(days=1),  # Ended yesterday
            "words_limit": 225000
        })

        response = await authenticated_client.post("/api/v1/billing/reactivate-subscription")
        assert response.status_code == 400
        assert "billing period has ended" in response.json()["detail"]
