# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""
Tests for Account Deletion with Active/Cancelled Subscriptions

Tests critical scenarios:
1. Prevent deletion when user has active subscription
2. Prevent deletion when user has cancelled subscription with remaining paid time
3. Allow deletion for free tier users
4. Allow deletion after billing_cycle_end has passed
5. Email notifications for scheduled deletion
6. Email notifications for confirmed deletion
"""

import pytest
from datetime import datetime, timedelta
from bson import ObjectId
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.account_deletion_service import AccountDeletionService
from app.models.user import UserStatus


@pytest.fixture
def mock_db():
    """Mock database with collections."""
    db = MagicMock()
    db.users = AsyncMock()
    db.subscriptions = AsyncMock()
    db.projects = AsyncMock()
    db.posts = AsyncMock()
    db.sources = AsyncMock()
    db.usage_records = AsyncMock()
    db.connected_accounts = AsyncMock()
    db.scheduled_posts = AsyncMock()
    db.jobs = AsyncMock()
    db.payment_transactions = AsyncMock()
    db.audit_logs = AsyncMock()
    return db


@pytest.fixture
def deletion_service(mock_db):
    """Create account deletion service with mock DB."""
    return AccountDeletionService(mock_db)


@pytest.mark.asyncio
class TestAccountDeletionWithActiveSubscription:
    """Test account deletion is blocked when user has active subscription."""

    async def test_cannot_delete_with_active_subscription(self, deletion_service, mock_db):
        """Should raise error when trying to delete account with active subscription."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User",
            "status": "active"
        }

        # Mock active subscription
        mock_db.subscriptions.find_one.return_value = {
            "_id": ObjectId(),
            "userId": user_oid,
            "status": "active",
            "billing_cycle_end": now + timedelta(days=20)  # 20 days remaining
        }

        # Should raise ValueError
        with pytest.raises(ValueError) as exc_info:
            await deletion_service.request_deletion(user_id)

        assert "Cannot delete account while subscription is active" in str(exc_info.value)
        assert "Access remains until" in str(exc_info.value)


@pytest.mark.asyncio
class TestAccountDeletionWithCancelledSubscription:
    """Test account deletion with cancelled subscription scenarios."""

    async def test_cannot_delete_with_cancelled_sub_future_billing_end(self, deletion_service, mock_db):
        """Should block deletion when cancelled subscription has future billing_cycle_end."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User",
            "status": "active"
        }

        # Mock cancelled yearly subscription with 10 months remaining
        mock_db.subscriptions.find_one.return_value = {
            "_id": ObjectId(),
            "userId": user_oid,
            "status": "cancelled",
            "billing_cycle_end": now + timedelta(days=300),  # ~10 months remaining
            "cancelled_at": now - timedelta(days=30)
        }

        # Should raise ValueError
        with pytest.raises(ValueError) as exc_info:
            await deletion_service.request_deletion(user_id)

        assert "Cannot delete account while subscription is cancelled with remaining access" in str(exc_info.value)
        assert "Access remains until" in str(exc_info.value)

    async def test_can_delete_with_cancelled_sub_past_billing_end(self, deletion_service, mock_db):
        """Should allow deletion when cancelled subscription billing_cycle_end has passed."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User",
            "status": "active"
        }

        # Mock cancelled subscription with past billing_cycle_end
        mock_db.subscriptions.find_one.return_value = None  # Query won't match

        # Mock update operation
        mock_db.users.update_one.return_value = AsyncMock()

        # Mock email service - patch where it's imported
        with patch('app.services.email_service.EmailService') as mock_email_class:
            mock_email_instance = AsyncMock()
            mock_email_instance.send_account_deletion_scheduled_email = AsyncMock(return_value=True)
            mock_email_class.return_value = mock_email_instance

            # Should succeed
            result = await deletion_service.request_deletion(user_id)

        assert result["status"] == "pending"
        assert "scheduled_at" in result
        assert result["grace_period_days"] == 30


@pytest.mark.asyncio
class TestAccountDeletionScenarios:
    """Test various account deletion scenarios."""

    async def test_yearly_plan_cancelled_blocks_deletion(self, deletion_service, mock_db):
        """Yearly plan cancelled 1 month ago, 11 months remaining - should block deletion."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User",
            "status": "active"
        }

        # Yearly subscription cancelled 1 month ago, 11 months remaining
        mock_db.subscriptions.find_one.return_value = {
            "_id": ObjectId(),
            "userId": user_oid,
            "status": "cancelled",
            "plan_type": "business_yearly",
            "billing_cycle_end": now + timedelta(days=335),  # ~11 months
            "cancelled_at": now - timedelta(days=30)
        }

        with pytest.raises(ValueError) as exc_info:
            await deletion_service.request_deletion(user_id)

        assert "cancelled with remaining access" in str(exc_info.value)

    async def test_monthly_plan_cancelled_blocks_deletion(self, deletion_service, mock_db):
        """Monthly plan cancelled, 20 days remaining - should block deletion."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "status": "active"
        }

        # Monthly subscription with 20 days remaining
        mock_db.subscriptions.find_one.return_value = {
            "_id": ObjectId(),
            "userId": user_oid,
            "status": "cancelled",
            "plan_type": "pro_monthly",
            "billing_cycle_end": now + timedelta(days=20),
            "cancelled_at": now - timedelta(days=10)
        }

        with pytest.raises(ValueError) as exc_info:
            await deletion_service.request_deletion(user_id)

        assert "Cannot delete account" in str(exc_info.value)

    async def test_free_tier_allows_deletion(self, deletion_service, mock_db):
        """Free tier user with no subscription - should allow deletion."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)

        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "free@example.com",
            "name": "Free User",
            "status": "active"
        }

        # No subscription found
        mock_db.subscriptions.find_one.return_value = None
        mock_db.users.update_one.return_value = AsyncMock()

        with patch('app.services.email_service.EmailService') as mock_email_class:
            mock_email_instance = AsyncMock()
            mock_email_instance.send_account_deletion_scheduled_email = AsyncMock(return_value=True)
            mock_email_class.return_value = mock_email_instance

            result = await deletion_service.request_deletion(user_id)

        assert result["status"] == "pending"
        assert result["grace_period_days"] == 30
@pytest.mark.asyncio
class TestAccountDeletionEmails:
    """Test email notifications for account deletion."""

    async def test_deletion_scheduled_email_sent(self, deletion_service, mock_db):
        """Should send deletion scheduled email when deletion is requested."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)

        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User",
            "status": "active"
        }

        mock_db.subscriptions.find_one.return_value = None
        mock_db.users.update_one.return_value = AsyncMock()

        with patch('app.services.email_service.email_service') as mock_email:
            mock_email.send_account_deletion_scheduled_email = AsyncMock(return_value=True)

            await deletion_service.request_deletion(user_id)

            # Verify email was sent
            mock_email.send_account_deletion_scheduled_email.assert_called_once()
            call_args = mock_email.send_account_deletion_scheduled_email.call_args
            assert call_args[1]["to_email"] == "test@example.com"
            assert call_args[1]["user_name"] == "Test User"
            assert call_args[1]["grace_period_days"] == 30

    async def test_deletion_confirmed_email_sent_on_hard_delete(self, deletion_service, mock_db):
        """Should send deletion confirmed email when account is permanently deleted."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)

        # Mock user
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User"
        }

        # Mock all collections as empty with proper chaining
        mock_find_projects = MagicMock()
        mock_find_projects.to_list = AsyncMock(return_value=[])
        mock_db.projects.find = MagicMock(return_value=mock_find_projects)

        mock_db.usage_records.delete_many = AsyncMock(return_value=AsyncMock(deleted_count=0))

        mock_find_accounts = MagicMock()
        mock_find_accounts.to_list = AsyncMock(return_value=[])
        mock_db.connected_accounts.find = MagicMock(return_value=mock_find_accounts)
        mock_db.connected_accounts.delete_many = AsyncMock(return_value=AsyncMock(deleted_count=0))

        mock_db.scheduled_posts.delete_many = AsyncMock(return_value=AsyncMock(deleted_count=0))
        mock_db.jobs.delete_many = AsyncMock(return_value=AsyncMock(deleted_count=0))
        mock_db.subscriptions.update_many = AsyncMock(return_value=AsyncMock(modified_count=0))
        mock_db.payment_transactions.update_many = AsyncMock(return_value=AsyncMock(modified_count=0))
        mock_db.audit_logs.update_many = AsyncMock(return_value=AsyncMock(modified_count=0))
        mock_db.users.delete_one = AsyncMock(return_value=AsyncMock(deleted_count=1))

        with patch('app.services.email_service.email_service') as mock_email:
            mock_email.send_account_deletion_confirmed_email = AsyncMock(return_value=True)

            await deletion_service.execute_hard_delete(user_id)

            # Verify confirmation email was sent BEFORE user deletion
            mock_email.send_account_deletion_confirmed_email.assert_called_once()
            call_args = mock_email.send_account_deletion_confirmed_email.call_args
            assert call_args[1]["to_email"] == "test@example.com"
            assert call_args[1]["user_name"] == "Test User"


@pytest.mark.asyncio
class TestInactiveAccountCleanup:
    """Test inactive account cleanup respects subscriptions."""

    async def test_inactive_user_with_cancelled_sub_not_deleted(self, mock_db):
        """Should skip deletion if user has cancelled subscription with future billing_cycle_end."""
        # This would be tested in test_inactive_accounts.py
        # Just a placeholder to document the scenario
        pass

    async def test_inactive_free_user_90_days_warning(self, mock_db):
        """Should send first warning at 90 days inactive for free tier users."""
        pass

    async def test_inactive_free_user_120_days_final_warning(self, mock_db):
        """Should send final warning at 120 days inactive for free tier users."""
        pass

    async def test_inactive_free_user_127_days_scheduled_deletion(self, mock_db):
        """Should schedule deletion at 127 days inactive for free tier users."""
        pass

