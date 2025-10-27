# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Cancellation Enforcement Service

Tests the complete subscription cancellation workflow including:
- Scheduled post cancellation
- Social account disconnection
- Warning emails
- Webhook integration
- Scheduled task processing
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from bson import ObjectId

from app.services.cancellation_enforcement_service import CancellationEnforcementService
from app.models.scheduled_post import PublishStatus
from app.schemas.billing import SubscriptionStatus, PlanType


@pytest.fixture
def mock_db():
    """Create mock database."""
    db = Mock()

    # Mock collections
    db.subscriptions = AsyncMock()
    db.users = AsyncMock()
    db.scheduled_posts = AsyncMock()
    db.connected_accounts = AsyncMock()
    db.quota = AsyncMock()

    return db


@pytest.fixture
def mock_email_service():
    """Create mock email service."""
    email_service = AsyncMock()
    email_service.send_cancellation_confirmation_email = AsyncMock(return_value=True)
    email_service.send_downgrade_warning_email = AsyncMock(return_value=True)
    return email_service


@pytest.fixture
def enforcement_service(mock_db, mock_email_service):
    """Create enforcement service with mocked dependencies."""
    return CancellationEnforcementService(mock_db, mock_email_service)


class TestCancelFutureScheduledPosts:
    """Test cancellation of future scheduled posts."""

    @pytest.mark.asyncio
    async def test_cancel_posts_after_cutoff_date(self, enforcement_service, mock_db):
        """Test that posts scheduled after cutoff are cancelled."""
        user_id = "user123"
        cutoff_date = datetime.utcnow()

        # Mock update result
        mock_result = Mock()
        mock_result.modified_count = 5
        mock_db.scheduled_posts.update_many = AsyncMock(return_value=mock_result)

        # Execute
        cancelled_count = await enforcement_service.cancel_future_scheduled_posts(
            user_id=user_id,
            cutoff_date=cutoff_date
        )

        # Verify
        assert cancelled_count == 5
        mock_db.scheduled_posts.update_many.assert_called_once()

        # Verify correct query
        call_args = mock_db.scheduled_posts.update_many.call_args
        query = call_args[0][0]
        assert query["user_id"] == user_id
        assert query["status"] == PublishStatus.SCHEDULED
        assert query["scheduled_for"]["$gt"] == cutoff_date

    @pytest.mark.asyncio
    async def test_cancel_posts_sets_correct_status(self, enforcement_service, mock_db):
        """Test that cancelled posts get CANCELLED_BY_DOWNGRADE status."""
        user_id = "user123"
        cutoff_date = datetime.utcnow()

        mock_result = Mock()
        mock_result.modified_count = 3
        mock_db.scheduled_posts.update_many = AsyncMock(return_value=mock_result)

        await enforcement_service.cancel_future_scheduled_posts(user_id, cutoff_date)

        # Verify update includes correct status
        call_args = mock_db.scheduled_posts.update_many.call_args
        update = call_args[0][1]
        assert update["$set"]["status"] == PublishStatus.CANCELLED_BY_DOWNGRADE
        assert "cancellation_reason" in update["$set"]
        assert "cancelled_at" in update["$set"]

    @pytest.mark.asyncio
    async def test_no_posts_to_cancel(self, enforcement_service, mock_db):
        """Test handling when no posts need cancellation."""
        mock_result = Mock()
        mock_result.modified_count = 0
        mock_db.scheduled_posts.update_many = AsyncMock(return_value=mock_result)

        cancelled_count = await enforcement_service.cancel_future_scheduled_posts(
            "user123",
            datetime.utcnow()
        )

        assert cancelled_count == 0


class TestDisconnectSocialAccounts:
    """Test disconnection of social media accounts."""

    @pytest.mark.asyncio
    async def test_disconnect_all_active_accounts(self, enforcement_service, mock_db):
        """Test that all active accounts are disconnected."""
        user_id = "user123"

        # Mock connected accounts
        accounts = [
            {"_id": ObjectId(), "platform": "twitter", "account_name": "test1"},
            {"_id": ObjectId(), "platform": "linkedin", "account_name": "test2"},
            {"_id": ObjectId(), "platform": "facebook", "account_name": "test3"}
        ]

        async def mock_cursor():
            for account in accounts:
                yield account

        mock_db.connected_accounts.find = Mock(return_value=mock_cursor())

        mock_result = Mock()
        mock_result.modified_count = 1
        mock_db.connected_accounts.update_one = AsyncMock(return_value=mock_result)

        # Execute
        disconnected_count = await enforcement_service.disconnect_social_accounts(user_id)

        # Verify
        assert disconnected_count == 3
        assert mock_db.connected_accounts.update_one.call_count == 3

    @pytest.mark.asyncio
    async def test_disconnect_removes_tokens(self, enforcement_service, mock_db):
        """Test that disconnection removes OAuth tokens."""
        user_id = "user123"

        accounts = [{"_id": ObjectId(), "platform": "twitter", "account_name": "test"}]

        async def mock_cursor():
            for account in accounts:
                yield account

        mock_db.connected_accounts.find = Mock(return_value=mock_cursor())
        mock_result = Mock()
        mock_result.modified_count = 1
        mock_db.connected_accounts.update_one = AsyncMock(return_value=mock_result)

        await enforcement_service.disconnect_social_accounts(user_id)

        # Verify tokens are unset
        call_args = mock_db.connected_accounts.update_one.call_args
        update = call_args[0][1]
        assert "$unset" in update
        assert "access_token" in update["$unset"]
        assert "refresh_token" in update["$unset"]

    @pytest.mark.asyncio
    async def test_disconnect_sets_disconnection_reason(self, enforcement_service, mock_db):
        """Test that disconnection includes reason."""
        user_id = "user123"

        accounts = [{"_id": ObjectId(), "platform": "twitter", "account_name": "test"}]

        async def mock_cursor():
            for account in accounts:
                yield account

        mock_db.connected_accounts.find = Mock(return_value=mock_cursor())
        mock_result = Mock()
        mock_result.modified_count = 1
        mock_db.connected_accounts.update_one = AsyncMock(return_value=mock_result)

        await enforcement_service.disconnect_social_accounts(user_id)

        # Verify disconnection reason
        call_args = mock_db.connected_accounts.update_one.call_args
        update = call_args[0][1]
        assert update["$set"]["disconnection_reason"] == "subscription_cancelled"
        assert update["$set"]["is_active"] is False


class TestEnforceCancellation:
    """Test complete cancellation enforcement."""

    @pytest.mark.asyncio
    async def test_enforce_cancellation_full_workflow(self, enforcement_service, mock_db, mock_email_service):
        """Test complete enforcement workflow."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        subscription_id = str(ObjectId())
        cutoff_date = datetime.utcnow()

        # Mock user
        mock_db.users.find_one = AsyncMock(return_value={
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User"
        })

        # Mock connected accounts
        accounts = [{"platform": "twitter", "account_name": "test"}]
        enforcement_service._get_connected_accounts_list = AsyncMock(return_value=accounts)

        # Mock methods
        enforcement_service.cancel_future_scheduled_posts = AsyncMock(return_value=5)
        enforcement_service.disconnect_social_accounts = AsyncMock(return_value=1)
        enforcement_service._downgrade_to_free_plan = AsyncMock()
        enforcement_service._reset_quota_to_free_plan = AsyncMock()

        mock_db.subscriptions.update_one = AsyncMock(return_value=Mock(modified_count=1))

        # Execute
        result = await enforcement_service.enforce_cancellation(
            user_id=user_id,
            subscription_id=subscription_id,
            cutoff_date=cutoff_date
        )

        # Verify all steps executed
        assert result["cancelled_posts_count"] == 5
        assert result["disconnected_accounts_count"] == 1
        assert result["new_plan"] == PlanType.FREE
        assert result["email_sent"] is True

        # Verify methods called
        enforcement_service.cancel_future_scheduled_posts.assert_called_once()
        enforcement_service.disconnect_social_accounts.assert_called_once()
        enforcement_service._downgrade_to_free_plan.assert_called_once()
        enforcement_service._reset_quota_to_free_plan.assert_called_once()
        mock_email_service.send_cancellation_confirmation_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_enforce_cancellation_updates_subscription_status(self, enforcement_service, mock_db, mock_email_service):
        """Test that subscription status is updated to EXPIRED."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        subscription_id = str(ObjectId())

        mock_db.users.find_one = AsyncMock(return_value={
            "_id": user_oid,
            "email": "test@example.com"
        })

        enforcement_service._get_connected_accounts_list = AsyncMock(return_value=[])
        enforcement_service.cancel_future_scheduled_posts = AsyncMock(return_value=0)
        enforcement_service.disconnect_social_accounts = AsyncMock(return_value=0)
        enforcement_service._downgrade_to_free_plan = AsyncMock()
        enforcement_service._reset_quota_to_free_plan = AsyncMock()

        mock_db.subscriptions.update_one = AsyncMock(return_value=Mock(modified_count=1))

        await enforcement_service.enforce_cancellation(user_id, subscription_id)

        # Verify subscription updated
        mock_db.subscriptions.update_one.assert_called_once()
        call_args = mock_db.subscriptions.update_one.call_args
        query = call_args[0][0]
        update = call_args[0][1]

        assert str(query["_id"]) == subscription_id
        assert update["$set"]["status"] == SubscriptionStatus.EXPIRED


class TestWarnUpcomingDowngrade:
    """Test warning emails for upcoming downgrades."""

    @pytest.mark.asyncio
    async def test_send_7_day_warning(self, enforcement_service, mock_db, mock_email_service):
        """Test 7-day warning email."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        subscription_id = str(ObjectId())
        sub_oid = ObjectId(subscription_id)

        mock_db.users.find_one = AsyncMock(return_value={
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User"
        })

        mock_db.subscriptions.find_one = AsyncMock(return_value={
            "_id": sub_oid,
            "billing_cycle_end": datetime.utcnow() + timedelta(days=7),
            "plan_type": PlanType.PRO
        })

        enforcement_service._get_connected_accounts_list = AsyncMock(return_value=[])
        mock_db.scheduled_posts.count_documents = AsyncMock(return_value=5)

        # Execute
        result = await enforcement_service.warn_upcoming_downgrade(
            user_id=user_id,
            subscription_id=subscription_id,
            days_remaining=7
        )

        # Verify
        assert result is True
        mock_email_service.send_downgrade_warning_email.assert_called_once()

        # Verify email parameters
        call_args = mock_email_service.send_downgrade_warning_email.call_args
        assert call_args[1]["days_remaining"] == 7
        assert call_args[1]["scheduled_posts_count"] == 5

    @pytest.mark.asyncio
    async def test_warning_for_each_interval(self, enforcement_service, mock_db, mock_email_service):
        """Test warnings sent for 7, 3, 1 day intervals."""
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        subscription_id = str(ObjectId())
        sub_oid = ObjectId(subscription_id)

        mock_db.users.find_one = AsyncMock(return_value={
            "_id": user_oid,
            "email": "test@example.com",
            "name": "Test User"
        })

        for days in [7, 3, 1]:
            mock_db.subscriptions.find_one = AsyncMock(return_value={
                "_id": sub_oid,
                "billing_cycle_end": datetime.utcnow() + timedelta(days=days),
                "plan_type": PlanType.STARTER
            })

            enforcement_service._get_connected_accounts_list = AsyncMock(return_value=[])
            mock_db.scheduled_posts.count_documents = AsyncMock(return_value=0)
            mock_email_service.reset_mock()

            result = await enforcement_service.warn_upcoming_downgrade(
                user_id=user_id,
                subscription_id=subscription_id,
                days_remaining=days
            )

            assert result is True
            mock_email_service.send_downgrade_warning_email.assert_called_once()


class TestGetCancellationImpact:
    """Test getting cancellation impact information."""

    @pytest.mark.asyncio
    async def test_get_impact_returns_all_info(self, enforcement_service, mock_db):
        """Test that impact includes all required information."""
        user_id = "user123"
        cutoff_date = datetime.utcnow()

        # Mock connected accounts
        enforcement_service._get_connected_accounts_list = AsyncMock(return_value=[
            {"platform": "twitter", "account_name": "test1"},
            {"platform": "linkedin", "account_name": "test2"}
        ])

        # Mock scheduled posts with proper async iterator
        posts = [
            {
                "_id": ObjectId(),
                "content": "Test post 1",
                "scheduled_for": datetime.utcnow() + timedelta(days=5),
                "accounts": [{"platform": "twitter"}]
            }
        ]

        # Create a proper mock for find().sort()
        mock_cursor = AsyncMock()
        mock_cursor.__aiter__.return_value = iter(posts)

        mock_sort = Mock(return_value=mock_cursor)
        mock_find = Mock(return_value=Mock(sort=mock_sort))
        mock_db.scheduled_posts.find = mock_find

        # Mock subscription
        mock_db.subscriptions.find_one = AsyncMock(return_value={
            "plan_type": PlanType.PRO,
            "status": SubscriptionStatus.CANCELLED
        })

        # Execute
        impact = await enforcement_service.get_cancellation_impact(user_id, cutoff_date)

        # Verify
        assert len(impact["connected_accounts"]) == 2
        assert impact["scheduled_posts_count"] == 1
        assert len(impact["scheduled_posts"]) == 1
        assert len(impact["features_lost"]) > 0
        assert "downgrade_date" in impact


class TestProcessScheduledDowngrades:
    """Test scheduled task for processing downgrades."""

    @pytest.mark.asyncio
    async def test_process_finds_expired_subscriptions(self, enforcement_service, mock_db, mock_email_service):
        """Test that expired subscriptions are found and processed."""
        # Mock expired subscriptions
        subscriptions = [
            {
                "_id": ObjectId(),
                "user_id": ObjectId(),
                "billing_cycle_end": datetime.utcnow() - timedelta(days=1),
                "status": SubscriptionStatus.CANCELLED
            }
        ]

        async def mock_cursor():
            for sub in subscriptions:
                yield sub

        mock_db.subscriptions.find = Mock(return_value=mock_cursor())

        # Mock enforcement
        enforcement_service.enforce_cancellation = AsyncMock(return_value={
            "cancelled_posts_count": 5,
            "disconnected_accounts_count": 2,
            "errors": []
        })

        # Execute
        results = await enforcement_service.process_scheduled_downgrades()

        # Verify
        assert results["enforced_count"] == 1
        enforcement_service.enforce_cancellation.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_sends_warnings(self, enforcement_service, mock_db, mock_email_service):
        """Test that warning emails are sent for upcoming downgrades."""
        # Mock subscriptions expiring in 7 days
        subscriptions = [
            {
                "_id": ObjectId(),
                "user_id": str(ObjectId()),
                "billing_cycle_end": datetime.utcnow() + timedelta(days=7),
                "status": SubscriptionStatus.CANCELLED
            }
        ]

        # Create proper async iterator mock
        async def async_iterator():
            for sub in subscriptions:
                yield sub

        mock_cursor = MagicMock()
        mock_cursor.__aiter__ = lambda self: async_iterator()
        mock_db.subscriptions.find = Mock(return_value=mock_cursor)

        # Mock warning
        enforcement_service.warn_upcoming_downgrade = AsyncMock(return_value=True)

        # Execute
        results = await enforcement_service.process_scheduled_downgrades()

        # Verify warning was sent
        assert results["warnings_sent"] >= 1
        enforcement_service.warn_upcoming_downgrade.assert_called()


class TestBillingIntegration:
    """Test integration with billing endpoints."""

    @pytest.mark.asyncio
    async def test_webhook_handler_marks_subscription_cancelled(self):
        """Test that webhook handler updates subscription status."""
        # This would test the actual billing.py integration
        # Showing structure for integration test
        pass

    @pytest.mark.asyncio
    async def test_manual_cancellation_returns_impact(self):
        """Test that manual cancellation endpoint returns impact info."""
        # This would test the /cancel-subscription endpoint
        # Showing structure for integration test
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

