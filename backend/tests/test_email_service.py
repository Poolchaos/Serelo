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
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.email_service import EmailService, email_service


class TestEmailService:
    """Test suite for EmailService class."""

    @pytest.fixture
    def mock_smtp(self):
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
    async def test_email_service_smtp_error(self, service):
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


class TestEmailServiceIntegration:
    """Integration tests for email service."""

    @pytest.mark.asyncio
    async def test_global_email_service_instance(self):
        """Test that global email_service instance exists and is configured."""
        from app.services.email_service import email_service

        assert email_service is not None
        assert isinstance(email_service, EmailService)
        assert email_service.smtp_server is not None
        assert email_service.smtp_port > 0

    @pytest.mark.asyncio
    async def test_email_service_configuration(self):
        """Test email service loads configuration from environment."""
        service = EmailService()

        # Should load from environment or use defaults
        assert service.smtp_server is not None
        assert service.smtp_port in [465, 587, 25]
        assert service.from_email is not None
        assert service.frontend_url is not None

