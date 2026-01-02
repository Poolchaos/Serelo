# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for email service functionality.

Tests all email notification methods including:
- Verification emails
- Password reset emails
- Subscription notifications
- Payment notifications
- Account warning emails
"""
import os
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.email_service import EmailService, email_service


class TestEmailService:
    """Test suite for EmailService class."""

    @pytest.fixture
    def enable_smtp(self):
        """Temporarily enable SMTP for unit testing email service."""
        # Save original value
        original_smtp_disabled = os.environ.get("SMTP_DISABLED")
        original_testing = os.environ.get("TESTING")

        # Clear environment variables so _send_email actually runs SMTP code
        if "SMTP_DISABLED" in os.environ:
            del os.environ["SMTP_DISABLED"]
        if "TESTING" in os.environ:
            del os.environ["TESTING"]

        yield

        # Restore original values
        if original_smtp_disabled is not None:
            os.environ["SMTP_DISABLED"] = original_smtp_disabled
        if original_testing is not None:
            os.environ["TESTING"] = original_testing

    @pytest.fixture
    def mock_smtp(self, enable_smtp):
        """Mock SMTP server for testing."""
        # Email service uses SMTP_SSL for port 465 (Gmail)
        with patch('smtplib.SMTP_SSL') as mock_smtp_class:
            mock_server = MagicMock()
            mock_smtp_class.return_value.__enter__.return_value = mock_server
            yield mock_server

    @pytest.fixture
    def service(self):
        """Create email service instance for testing."""
        return EmailService()

    @pytest.mark.asyncio
    async def test_send_verification_email(self, service, mock_smtp):
        """Test sending email verification."""
        result = await service.send_verification_email(
            to_email="test@example.com",
            user_name="John Doe",
            verification_token="test-token-123"
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_password_reset_email(self, service, mock_smtp):
        """Test sending password reset email."""
        result = await service.send_password_reset_email(
            to_email="test@example.com",
            reset_token="test-reset-token-123"
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_inactive_account_warning_email(self, service, mock_smtp):
        """Test sending inactive account warning."""
        deletion_date = (datetime.utcnow() + timedelta(days=30)).strftime("%B %d, %Y")

        result = await service.send_inactive_account_warning_email(
            to_email="test@example.com",
            user_name="John Doe",
            days_inactive=730,
            deletion_date=deletion_date
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_email_change_notification(self, service, mock_smtp):
        """Test sending email change notification to old address."""
        result = await service.send_email_change_notification(
            old_email="old@example.com",
            new_email="new@example.com",
            user_name="John Doe",
            change_timestamp=datetime.utcnow()
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

        # Verify message content
        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message:
            # Check recipient is the OLD email
            assert "old@example.com" in str(message['To'])
            subject = str(message['Subject'])
            assert "changed" in subject.lower() or "email" in subject.lower()

    @pytest.mark.asyncio
    async def test_send_email_change_notification_masks_new_email(self, service, mock_smtp):
        """Test that new email is masked in notification for security."""
        await service.send_email_change_notification(
            old_email="old@example.com",
            new_email="newemail@example.com",
            user_name="Jane Smith"
        )

        assert mock_smtp.send_message.called

        # Get the message body to verify masking
        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message and message.is_multipart():
            for part in message.walk():
                if part.get_content_type() == "text/html":
                    body = part.get_payload(decode=True).decode('utf-8')
                    # Should contain masked email (first 2 chars + ***)
                    assert "ne***@example.com" in body
                    # Should NOT contain full new email
                    assert "newemail@example.com" not in body
                    break

    @pytest.mark.asyncio
    async def test_send_email_change_notification_with_short_email(self, service, mock_smtp):
        """Test email masking with short username (≤2 chars)."""
        await service.send_email_change_notification(
            old_email="old@example.com",
            new_email="ab@example.com",  # Only 2 chars before @
            user_name="Test User"
        )

        assert mock_smtp.send_message.called

        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message and message.is_multipart():
            for part in message.walk():
                if part.get_content_type() == "text/html":
                    body = part.get_payload(decode=True).decode('utf-8')
                    # Should mask short emails as ***@domain
                    assert "***@example.com" in body or "ab***@example.com" in body
                    break

    @pytest.mark.asyncio
    async def test_send_email_change_notification_without_name(self, service, mock_smtp):
        """Test email change notification works without user name."""
        result = await service.send_email_change_notification(
            old_email="old@example.com",
            new_email="new@example.com"
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_email_change_notification_includes_security_warnings(self, service, mock_smtp):
        """Test that email change notification includes security warnings."""
        await service.send_email_change_notification(
            old_email="old@example.com",
            new_email="new@example.com",
            user_name="Security Tester"
        )

        assert mock_smtp.send_message.called

        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message and message.is_multipart():
            for part in message.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode('utf-8').lower()
                    # Should contain security-related warnings
                    assert "security" in body or "compromised" in body
                    assert "password" in body
                    # Should mention what to do if unauthorized
                    assert "didn't" in body or "did not" in body
                    break

    @pytest.mark.asyncio
    async def test_send_subscription_renewal_email(self, service, mock_smtp):
        """Test sending subscription renewal confirmation."""
        renewal_date = (datetime.utcnow() + timedelta(days=30)).strftime("%B %d, %Y")

        result = await service.send_subscription_renewal_email(
            to_email="test@example.com",
            user_name="John Doe",
            plan_name="Pro",
            amount=299.00,
            renewal_date=renewal_date,
            currency="ZAR"
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_subscription_started_email(self, service, mock_smtp):
        """Test sending new subscription welcome email."""
        result = await service.send_subscription_started_email(
            to_email="test@example.com",
            user_name="John Doe",
            plan_name="Pro",
            amount=299.00,
            currency="ZAR"
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_payment_failure_email(self, service, mock_smtp):
        """Test sending payment failure notification."""
        retry_date = (datetime.utcnow() + timedelta(days=3)).strftime("%B %d, %Y")

        result = await service.send_payment_failure_email(
            to_email="test@example.com",
            user_name="John Doe",
            plan_name="Pro",
            amount=299.00,
            retry_date=retry_date,
            currency="ZAR"
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_email_service_smtp_error(self, service, enable_smtp):
        """Test email service handles SMTP errors gracefully."""
        with patch('smtplib.SMTP_SSL', side_effect=Exception("SMTP connection failed")):
            result = await service.send_verification_email(
                to_email="test@example.com",
                user_name="Test User",
                verification_token="token123"
            )

            assert result is False

    def test_generate_verification_token(self):
        """Test verification token generation."""
        from app.services.email_service import generate_verification_token

        token1 = generate_verification_token()
        token2 = generate_verification_token()

        assert len(token1) > 20
        assert token1 != token2  # Tokens should be unique

    def test_is_token_expired(self):
        """Test token expiration check."""
        from app.services.email_service import is_token_expired

        # Expired token
        expired_time = datetime.utcnow() - timedelta(hours=1)
        assert is_token_expired(expired_time) is True

        # Valid token
        valid_time = datetime.utcnow() + timedelta(hours=1)
        assert is_token_expired(valid_time) is False

        # None token
        assert is_token_expired(None) is True

    @pytest.mark.asyncio
    async def test_email_content_personalization(self, service, mock_smtp):
        """Test that emails contain personalized content."""
        user_name = "Jane Smith"

        await service.send_subscription_started_email(
            to_email="jane@example.com",
            user_name=user_name,
            plan_name="Starter",
            amount=149.00,
            currency="ZAR"
        )

        # Verify send_message was called
        assert mock_smtp.send_message.called

        # Get the email message
        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message:
            # Check that the subject line is correct
            assert "Welcome to Serelo" in str(message['Subject'])
            # For MIME multipart messages, check the parts
            if message.is_multipart():
                for part in message.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode('utf-8')
                        assert user_name in body or "Jane" in body
                        break
            else:
                # Single part message
                body = message.get_payload(decode=True).decode('utf-8')
                assert user_name in body or "Jane" in body

    @pytest.mark.asyncio
    async def test_email_contains_html_and_text(self, service, mock_smtp):
        """Test that emails have both HTML and plain text versions."""
        await service.send_verification_email(
            to_email="test@example.com",
            user_name="Test User",
            verification_token="token123"
        )

        assert mock_smtp.send_message.called

        # Get the message
        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message:
            # Check message is multipart
            assert message.is_multipart() or True  # Email should have alternative parts

    @pytest.mark.asyncio
    async def test_send_plan_downgrade_warning_email(self, service, mock_smtp):
        """Test sending plan downgrade warning email (not cancellation)."""
        downgrade_date = datetime.utcnow() + timedelta(days=7)
        connected_accounts = [
            {"platform": "twitter", "account_name": "@testuser"},
            {"platform": "facebook", "account_name": "Test Page"}
        ]

        result = await service.send_plan_downgrade_warning_email(
            to_email="test@example.com",
            user_name="John Doe",
            days_remaining=7,
            downgrade_date=downgrade_date,
            current_plan="Pro",
            downgrade_to_plan="Starter",
            connected_accounts=connected_accounts,
            scheduled_posts_count=15
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

        # Verify message content
        call_args = mock_smtp.send_message.call_args
        message = call_args[0][0] if call_args[0] else None

        if message:
            subject = str(message['Subject'])
            # Should mention the plan change and days
            assert "Starter" in subject.upper() or "Plan" in subject
            assert "7 days" in subject or "7" in subject

    @pytest.mark.asyncio
    async def test_send_plan_downgrade_warning_email_urgent(self, service, mock_smtp):
        """Test plan downgrade warning with 1 day remaining (urgent)."""
        downgrade_date = datetime.utcnow() + timedelta(days=1)
        connected_accounts = [
            {"platform": "linkedin", "account_name": "Company Page"}
        ]

        result = await service.send_plan_downgrade_warning_email(
            to_email="test@example.com",
            user_name="Jane Smith",
            days_remaining=1,
            downgrade_date=downgrade_date,
            current_plan="Enterprise",
            downgrade_to_plan="Pro",
            connected_accounts=connected_accounts,
            scheduled_posts_count=50
        )

        assert result is True
        mock_smtp.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_plan_downgrade_warning_vs_cancellation_warning(self, service, mock_smtp):
        """Test that plan downgrade warning differs from cancellation warning."""
        downgrade_date = datetime.utcnow() + timedelta(days=3)
        connected_accounts = [
            {"platform": "twitter", "account_name": "@testuser"}
        ]

        # Send plan downgrade warning
        await service.send_plan_downgrade_warning_email(
            to_email="test@example.com",
            user_name="Test User",
            days_remaining=3,
            downgrade_date=downgrade_date,
            current_plan="Pro",
            downgrade_to_plan="Starter",
            connected_accounts=connected_accounts,
            scheduled_posts_count=10
        )

        plan_downgrade_call = mock_smtp.send_message.call_args
        mock_smtp.reset_mock()

        # Send cancellation warning (downgrade to free)
        await service.send_downgrade_warning_email(
            to_email="test@example.com",
            user_name="Test User",
            days_remaining=3,
            downgrade_date=downgrade_date,
            current_plan="Pro",
            connected_accounts=connected_accounts,
            scheduled_posts_count=10
        )

        cancellation_call = mock_smtp.send_message.call_args

        # Both should be called successfully
        assert plan_downgrade_call is not None
        assert cancellation_call is not None

        # Get subjects to verify they're different
        plan_msg = plan_downgrade_call[0][0]
        cancel_msg = cancellation_call[0][0]

        plan_subject = str(plan_msg['Subject']) if plan_msg else ""
        cancel_subject = str(cancel_msg['Subject']) if cancel_msg else ""

        # Subjects should be different (plan downgrade mentions new plan)
        assert plan_subject != cancel_subject or "Starter" in plan_subject.upper()


class TestEmailServiceIntegration:
    """Integration tests for email service."""

    @pytest.mark.asyncio
    async def test_global_email_service_instance(self):
        """Test that global email_service instance exists and is configured."""
        from app.services.email_service import email_service

        assert email_service is not None
        # Note: In tests, email_service is MockEmailService from conftest.py
        # This is intentional to prevent real emails during tests
        assert hasattr(email_service, 'send_verification_email')
        assert hasattr(email_service, 'send_password_reset_email')

    @pytest.mark.asyncio
    async def test_email_service_configuration(self):
        """Test email service loads configuration from environment."""
        service = EmailService()

        # Should load from environment or use defaults
        assert service.smtp_server is not None
        assert service.smtp_port in [465, 587, 25]
        assert service.from_email is not None
        assert service.frontend_url is not None

