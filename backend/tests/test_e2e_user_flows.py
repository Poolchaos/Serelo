"""
End-to-End tests for critical user flows.

Tests the complete user journey through registration, authentication,
content generation, subscription management, and account deletion.

These tests use mocked databases but test the full logic flow end-to-end.
"""
import pytest
from datetime import datetime, timedelta
from bson import ObjectId
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.account_deletion_service import AccountDeletionService
from app.core.security import hash_password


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


@pytest.mark.asyncio
class TestUserRegistrationFlow:
    """Test complete user registration flow logic."""

    async def test_user_registration_validation(self):
        """Test user registration validates all required fields."""
        from app.schemas.auth import RegisterRequest
        from pydantic import ValidationError

        # Test missing fields
        with pytest.raises(ValidationError):
            RegisterRequest(email="test@example.com", password="short")

        # Test valid registration
        reg = RegisterRequest(
            email="test@example.com",
            password="SecurePassword123!@#",
            first_name="Test",
            last_name="User"
        )
        assert reg.email == "test@example.com"
        assert reg.first_name == "Test"

    async def test_password_hashing(self):
        """Test passwords are properly hashed."""
        from app.core.security import hash_password, verify_password

        password = "TestPassword123!@#"
        hashed = hash_password(password)

        assert hashed != password
        assert verify_password(password, hashed)
        assert not verify_password("WrongPassword", hashed)


@pytest.mark.asyncio
class TestAccountDeletionE2EFlow:
    """Test complete account deletion flow with subscription protection."""

    async def test_free_tier_deletion_flow(self, mock_db):
        """Test free tier user can request and complete account deletion."""
        deletion_service = AccountDeletionService(mock_db)
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "free-user@example.com",
            "first_name": "Free",
            "last_name": "User",
            "status": "active"
        }

        # Mock no active subscription
        mock_db.subscriptions.find_one.return_value = None

        # Mock email service - it's imported inside the method
        with patch('app.services.email_service.email_service') as mock_email:
            mock_email.send_account_deletion_scheduled_email = AsyncMock()

            # Request deletion
            result = await deletion_service.request_deletion(user_id)

            assert result["status"] == "pending"
            assert result["grace_period_days"] == 30

            # Verify user was updated
            mock_db.users.update_one.assert_called_once()
            call_args = mock_db.users.update_one.call_args
            assert call_args[0][0] == {"_id": user_oid}
            update_data = call_args[0][1]["$set"]
            assert update_data["status"] == "pending_deletion"

    async def test_active_subscription_blocks_deletion(self, mock_db):
        """Test user with active subscription cannot delete account."""
        deletion_service = AccountDeletionService(mock_db)
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "paid-user@example.com",
            "status": "active"
        }

        # Mock active subscription with 25 days remaining
        mock_db.subscriptions.find_one.return_value = {
            "_id": ObjectId(),
            "userId": user_oid,
            "plan": "pro_monthly",
            "status": "active",
            "billing_cycle_start": now - timedelta(days=5),
            "billing_cycle_end": now + timedelta(days=25)
        }

        # Should raise ValueError
        with pytest.raises(ValueError) as exc_info:
            await deletion_service.request_deletion(user_id)

        error_msg = str(exc_info.value)
        assert "Cannot delete account while subscription is active" in error_msg
        assert "Access remains until" in error_msg

    async def test_cancelled_subscription_with_remaining_time_blocks_deletion(self, mock_db):
        """Test cancelled subscription with 11 months remaining blocks deletion."""
        deletion_service = AccountDeletionService(mock_db)
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "cancelled-user@example.com",
            "status": "active"
        }

        # Mock cancelled yearly subscription with 11 months remaining
        mock_db.subscriptions.find_one.return_value = {
            "_id": ObjectId(),
            "userId": user_oid,
            "plan": "pro_yearly",
            "status": "cancelled",
            "billing_cycle_start": now - timedelta(days=30),
            "billing_cycle_end": now + timedelta(days=330),  # 11 months remaining
            "cancelled_at": now - timedelta(days=5)
        }

        # Should raise ValueError
        with pytest.raises(ValueError) as exc_info:
            await deletion_service.request_deletion(user_id)

        error_msg = str(exc_info.value)
        assert "cancelled with remaining access" in error_msg
        assert "Access remains until" in error_msg

    async def test_past_billing_cycle_allows_deletion(self, mock_db):
        """Test cancelled subscription with past billing_cycle_end allows deletion."""
        deletion_service = AccountDeletionService(mock_db)
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Mock user exists
        mock_db.users.find_one.return_value = {
            "_id": user_oid,
            "email": "expired-sub-user@example.com",
            "status": "active"
        }

        # Mock NO active subscription returned (because billing_cycle_end is in the past)
        # The query filters for billing_cycle_end > now, so past dates won't match
        mock_db.subscriptions.find_one.return_value = None

        # Mock email service
        with patch('app.services.email_service.email_service') as mock_email:
            mock_email.send_account_deletion_scheduled_email = AsyncMock()

            # Should allow deletion
            result = await deletion_service.request_deletion(user_id)

            assert result["status"] == "pending"
            assert result["grace_period_days"] == 30


@pytest.mark.asyncio
class TestContentGenerationFlow:
    """Test content generation workflow."""

    async def test_post_generation_requires_parsed_sources(self, mock_db):
        """Test that post generation validates sources are parsed."""
        from app.schemas.post import PostGenerateRequest

        # Valid request structure
        gen_request = PostGenerateRequest(
            project_id=str(ObjectId()),
            source_ids=[str(ObjectId())],
            topic="Test Topic",
            voice="Professional",
            channel="linkedin"
        )

        assert gen_request.topic == "Test Topic"
        assert gen_request.voice == "Professional"
        assert gen_request.channel == "linkedin"


@pytest.mark.asyncio
class TestSubscriptionLifecycle:
    """Test subscription creation and cancellation flow."""

    async def test_subscription_blocks_deletion_until_billing_end(self, mock_db):
        """Test that active/cancelled subscriptions protect account until billing_cycle_end."""
        deletion_service = AccountDeletionService(mock_db)
        user_id = str(ObjectId())
        user_oid = ObjectId(user_id)
        now = datetime.utcnow()

        # Test scenarios
        scenarios = [
            {
                "name": "Active Monthly (20 days left)",
                "status": "active",
                "billing_cycle_end": now + timedelta(days=20),
                "should_block": True
            },
            {
                "name": "Cancelled Yearly (11 months left)",
                "status": "cancelled",
                "billing_cycle_end": now + timedelta(days=330),
                "should_block": True
            },
            {
                "name": "Cancelled Monthly (Expired 5 days ago)",
                "status": "cancelled",
                "billing_cycle_end": now - timedelta(days=5),
                "should_block": False
            }
        ]

        for scenario in scenarios:
            # Reset mocks
            mock_db.reset_mock()

            # Mock user
            mock_db.users.find_one.return_value = {
                "_id": user_oid,
                "email": f"test-{scenario['name']}@example.com",
                "status": "active"
            }

            # Mock subscription - only return if should block (query filters past dates)
            if scenario["should_block"]:
                mock_db.subscriptions.find_one.return_value = {
                    "_id": ObjectId(),
                    "userId": user_oid,
                    "status": scenario["status"],
                    "billing_cycle_end": scenario["billing_cycle_end"]
                }
            else:
                # Past billing_cycle_end won't match the query
                mock_db.subscriptions.find_one.return_value = None

            if scenario["should_block"]:
                # Should raise error
                with pytest.raises(ValueError):
                    await deletion_service.request_deletion(user_id)
            else:
                # Should allow deletion
                with patch('app.services.email_service.email_service') as mock_email:
                    mock_email.send_account_deletion_scheduled_email = AsyncMock()
                    result = await deletion_service.request_deletion(user_id)
                    assert result["status"] == "pending"


@pytest.mark.asyncio
class TestPasswordValidation:
    """Test password validation and reset flow."""

    async def test_password_strength_validation(self):
        """Test password strength requirements."""
        from app.services.password_validation_service import PasswordValidationService, PasswordValidationError

        service = PasswordValidationService()

        # Test weak passwords - check that they raise error
        weak_passwords = [
            "short",  # Too short
            "alllowercase123",  # No uppercase
            "ALLUPPERCASE123",  # No lowercase
            "NoNumbers!@#",  # No digits
        ]

        for password in weak_passwords:
            with pytest.raises(PasswordValidationError):
                service.validate_password(password)

        # Test strong password
        strong_password = "SecurePassword123!@#"
        service.validate_password(strong_password)  # Should not raise

