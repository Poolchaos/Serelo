# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Mock email service for testing.

Prevents actual email sending during tests and provides tracking
of email calls for verification in tests.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime


class MockEmailService:
    """Mock email service that records email calls instead of sending."""

    def __init__(self):
        """Initialize mock email service with empty call history."""
        self.sent_emails: List[Dict[str, Any]] = []
        self.smtp_server = "mock.smtp.server"
        self.smtp_port = 587
        self.smtp_username = "mock@test.com"
        self.smtp_password = "mock_password"
        self.smtp_use_ssl = False
        self.from_email = "noreply@test.com"
        self.from_name = "Test Serelo"
        self.frontend_url = "http://test.localhost:3000"

    def reset(self):
        """Clear all sent email history."""
        self.sent_emails = []

    async def send_verification_email(
        self, to_email: str, verification_token: str, user_name: str = None
    ) -> bool:
        """Mock send verification email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "verification",
            "to": to_email,
            "verification_token": verification_token,
            "user_name": user_name,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_password_reset_email(
        self, to_email: str, reset_token: str, user_name: str = None
    ) -> bool:
        """Mock send password reset email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "password_reset",
            "to": to_email,
            "reset_token": reset_token,
            "user_name": user_name,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_account_deletion_scheduled_email(
        self,
        to_email: str,
        user_name: str,
        deletion_date: str,
        grace_period_days: int,
    ) -> bool:
        """Mock send account deletion scheduled email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "deletion_scheduled",
            "to": to_email,
            "user_name": user_name,
            "deletion_date": deletion_date,
            "grace_period_days": grace_period_days,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_account_deletion_confirmed_email(
        self, to_email: str, user_name: str = None
    ) -> bool:
        """Mock send account deletion confirmed email."""
        print(f"[MOCK EMAIL] send_account_deletion_confirmed_email called for {to_email}")
        self.sent_emails.append({
            "type": "deletion_confirmed",
            "to": to_email,
            "user_name": user_name,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_account_deletion_cancelled_email(
        self, to_email: str, user_name: str
    ) -> bool:
        """Mock send account deletion cancelled email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "deletion_cancelled",
            "to": to_email,
            "user_name": user_name,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_welcome_email(
        self, to_email: str, user_name: str = None
    ) -> bool:
        """Mock send welcome email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "welcome",
            "to": to_email,
            "user_name": user_name,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_subscription_confirmation_email(
        self,
        to_email: str,
        user_name: str,
        plan_name: str,
        plan_price: str,
        billing_cycle: str,
    ) -> bool:
        """Mock send subscription confirmation email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "subscription_confirmation",
            "to": to_email,
            "user_name": user_name,
            "plan_name": plan_name,
            "plan_price": plan_price,
            "billing_cycle": billing_cycle,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_subscription_cancelled_email(
        self, to_email: str, user_name: str, plan_name: str, end_date: str
    ) -> bool:
        """Mock send subscription cancelled email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "subscription_cancelled",
            "to": to_email,
            "user_name": user_name,
            "plan_name": plan_name,
            "end_date": end_date,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_payment_failed_email(
        self, to_email: str, user_name: str, amount: str, retry_date: str = None
    ) -> bool:
        """Mock send payment failed email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "payment_failed",
            "to": to_email,
            "user_name": user_name,
            "amount": amount,
            "retry_date": retry_date,
            "timestamp": datetime.utcnow(),
        })
        return True

    async def send_quota_warning_email(
        self,
        to_email: str,
        user_name: str,
        quota_type: str,
        usage_percentage: int,
        limit: int,
    ) -> bool:
        """Mock send quota warning email - async but doesn't do actual I/O."""
        self.sent_emails.append({
            "type": "quota_warning",
            "to": to_email,
            "user_name": user_name,
            "quota_type": quota_type,
            "usage_percentage": usage_percentage,
            "limit": limit,
            "timestamp": datetime.utcnow(),
        })
        return True

    def get_emails_sent_to(self, email: str) -> List[Dict[str, Any]]:
        """Get all emails sent to a specific address."""
        return [e for e in self.sent_emails if e["to"] == email]

    def get_emails_of_type(self, email_type: str) -> List[Dict[str, Any]]:
        """Get all emails of a specific type."""
        return [e for e in self.sent_emails if e["type"] == email_type]

    def get_last_email(self) -> Optional[Dict[str, Any]]:
        """Get the most recently sent email."""
        return self.sent_emails[-1] if self.sent_emails else None


# Create a singleton instance for tests
mock_email_service = MockEmailService()
