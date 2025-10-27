# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for Audit Log Service

Tests the audit logging infrastructure for Trust & Safety events.
Covers: log_event(), get_user_events(), get_flagged_events(), get_ip_events(),
index creation, TTL calculation, error handling.

Target Coverage: >95%
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.audit_log_service import (
    AuditLogService,
    AuditLogEntry,
    AuditEventType,
    AuditAction,
    get_audit_log_service,
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def mock_db():
    """Mock MongoDB database"""
    db = MagicMock()
    db.audit_logs = MagicMock()
    return db


@pytest.fixture
def audit_service(mock_db):
    """AuditLogService instance with mocked database"""
    return AuditLogService(mock_db)


@pytest.fixture
def sample_audit_entry():
    """Sample audit log entry for testing"""
    return AuditLogEntry(
        event_type=AuditEventType.MODERATION_INPUT,
        action=AuditAction.ALLOW,
        user_id="user_123",
        ip_address="192.168.1.1",
        user_agent="Mozilla/5.0",
        metadata={
            "topic": "How to bake cookies",
            "flagged": False,
            "monitor_only": True
        }
    )


# ============================================================================
# TEST: AuditLogEntry Class
# ============================================================================

class TestAuditLogEntry:
    """Test AuditLogEntry data structure"""

    def test_entry_initialization_with_all_fields(self):
        """Test creating entry with all fields"""
        entry = AuditLogEntry(
            event_type=AuditEventType.CAPTCHA_VERIFY,
            action=AuditAction.BLOCK,
            user_id="user_456",
            ip_address="10.0.0.1",
            user_agent="Chrome/120.0",
            metadata={"score": 0.2, "is_bot": True}
        )

        assert entry.event_type == AuditEventType.CAPTCHA_VERIFY
        assert entry.action == AuditAction.BLOCK
        assert entry.user_id == "user_456"
        assert entry.ip_address == "10.0.0.1"
        assert entry.user_agent == "Chrome/120.0"
        assert entry.metadata["score"] == 0.2
        assert isinstance(entry.timestamp, datetime)
        assert isinstance(entry.ttl_expire_at, datetime)

    def test_entry_initialization_with_minimal_fields(self):
        """Test creating entry with only required fields"""
        entry = AuditLogEntry(
            event_type=AuditEventType.EMAIL_VALIDATION,
            action=AuditAction.ALLOW
        )

        assert entry.event_type == AuditEventType.EMAIL_VALIDATION
        assert entry.action == AuditAction.ALLOW
        assert entry.user_id is None
        assert entry.ip_address is None
        assert entry.user_agent is None
        assert entry.metadata == {}

    def test_ttl_calculation_default_90_days(self):
        """Test TTL expiration is set to 90 days by default"""
        now = datetime.utcnow()
        entry = AuditLogEntry(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            timestamp=now
        )

        expected_ttl = now + timedelta(days=90)
        # Allow 1 second tolerance for test execution time
        assert abs((entry.ttl_expire_at - expected_ttl).total_seconds()) < 1

    def test_ttl_calculation_custom_days(self):
        """Test TTL expiration with custom days"""
        now = datetime.utcnow()
        entry = AuditLogEntry(
            event_type=AuditEventType.REGISTER,
            action=AuditAction.ALLOW,
            timestamp=now,
            ttl_days=30  # Custom 30-day retention
        )

        expected_ttl = now + timedelta(days=30)
        assert abs((entry.ttl_expire_at - expected_ttl).total_seconds()) < 1

    def test_to_dict_conversion(self):
        """Test converting entry to dictionary for MongoDB"""
        entry = AuditLogEntry(
            event_type=AuditEventType.MODERATION_OUTPUT,
            action=AuditAction.MONITOR,
            user_id="user_789",
            ip_address="172.16.0.1",
            metadata={"content_length": 1500}
        )

        result = entry.to_dict()

        assert result["event_type"] == "moderation_output"
        assert result["action"] == "monitor"
        assert result["user_id"] == "user_789"
        assert result["ip_address"] == "172.16.0.1"
        assert result["metadata"]["content_length"] == 1500
        assert "timestamp" in result
        assert "ttl_expire_at" in result


# ============================================================================
# TEST: AuditLogService - Index Creation
# ============================================================================

class TestAuditLogServiceIndexes:
    """Test index creation and management"""

    @pytest.mark.asyncio
    async def test_ensure_indexes_creates_all_indexes(self, audit_service, mock_db):
        """Test that all required indexes are created"""
        audit_service._indexes_created = False
        mock_db.audit_logs.create_index = AsyncMock()

        await audit_service.ensure_indexes()

        # Verify all 6 indexes were created
        assert mock_db.audit_logs.create_index.call_count == 6

        # Verify TTL index
        ttl_call = mock_db.audit_logs.create_index.call_args_list[0]
        assert ttl_call[0][0] == "ttl_expire_at"
        assert ttl_call[1]["expireAfterSeconds"] == 0
        assert ttl_call[1]["name"] == "ttl_expire_at_index"

    @pytest.mark.asyncio
    async def test_ensure_indexes_only_runs_once(self, audit_service, mock_db):
        """Test that indexes are only created once"""
        mock_db.audit_logs.create_index = AsyncMock()

        # Call twice
        await audit_service.ensure_indexes()
        await audit_service.ensure_indexes()

        # Should only create indexes once
        assert mock_db.audit_logs.create_index.call_count == 6

    @pytest.mark.asyncio
    async def test_ensure_indexes_handles_errors_gracefully(self, audit_service, mock_db):
        """Test that index creation errors don't break the service"""
        audit_service._indexes_created = False
        mock_db.audit_logs.create_index = AsyncMock(side_effect=Exception("Index error"))

        # Should not raise exception
        await audit_service.ensure_indexes()

        # Service should still work
        assert audit_service._indexes_created is False


# ============================================================================
# TEST: AuditLogService - log_event()
# ============================================================================

class TestAuditLogServiceLogEvent:
    """Test logging audit events"""

    @pytest.mark.asyncio
    async def test_log_event_creates_document(self, audit_service, mock_db):
        """Test that log_event creates a document in MongoDB"""
        mock_db.audit_logs.insert_one = AsyncMock(return_value=MagicMock(inserted_id="doc_123"))
        mock_db.audit_logs.create_index = AsyncMock()  # Mock index creation

        result = await audit_service.log_event(
            event_type=AuditEventType.EMAIL_VALIDATION,
            action=AuditAction.BLOCK,
            user_id="user_999",
            ip_address="203.0.113.1",
            metadata={"email": "test@guerrillamail.com", "is_disposable": True}
        )

        assert result == "doc_123"
        assert mock_db.audit_logs.insert_one.called

        # Verify document structure
        inserted_doc = mock_db.audit_logs.insert_one.call_args[0][0]
        assert inserted_doc["event_type"] == "email_validation"
        assert inserted_doc["action"] == "block"
        assert inserted_doc["user_id"] == "user_999"
        assert inserted_doc["ip_address"] == "203.0.113.1"

    @pytest.mark.asyncio
    async def test_log_event_with_minimal_fields(self, audit_service, mock_db):
        """Test logging with only required fields"""
        mock_db.audit_logs.insert_one = AsyncMock(return_value=MagicMock(inserted_id="doc_456"))
        mock_db.audit_logs.create_index = AsyncMock()

        result = await audit_service.log_event(
            event_type=AuditEventType.RATE_LIMIT_HIT,
            action=AuditAction.BLOCK
        )

        assert result == "doc_456"
        inserted_doc = mock_db.audit_logs.insert_one.call_args[0][0]
        assert inserted_doc["user_id"] is None
        assert inserted_doc["ip_address"] is None
        assert inserted_doc["metadata"] == {}

    @pytest.mark.asyncio
    async def test_log_event_fails_gracefully_on_db_error(self, audit_service, mock_db):
        """Test that database errors don't break the application"""
        mock_db.audit_logs.insert_one = AsyncMock(side_effect=Exception("DB connection lost"))
        mock_db.audit_logs.create_index = AsyncMock()

        result = await audit_service.log_event(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW
        )

        # Should return None on error, not raise exception
        assert result is None

    @pytest.mark.asyncio
    async def test_log_event_calls_ensure_indexes(self, audit_service, mock_db):
        """Test that log_event ensures indexes exist"""
        mock_db.audit_logs.insert_one = AsyncMock(return_value=MagicMock(inserted_id="doc_789"))
        mock_db.audit_logs.create_index = AsyncMock()
        audit_service._indexes_created = False

        await audit_service.log_event(
            event_type=AuditEventType.CAPTCHA_VERIFY,
            action=AuditAction.ALLOW
        )

        # Indexes should be created
        assert audit_service._indexes_created is True


# ============================================================================
# TEST: AuditLogService - get_user_events()
# ============================================================================

class TestAuditLogServiceGetUserEvents:
    """Test querying user-specific events"""

    @pytest.mark.asyncio
    async def test_get_user_events_returns_user_logs(self, audit_service, mock_db):
        """Test retrieving events for a specific user"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {"_id": "log_1", "event_type": "register", "action": "allow"},
            {"_id": "log_2", "event_type": "login", "action": "allow"},
        ])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        result = await audit_service.get_user_events("user_123")

        assert len(result) == 2
        assert result[0]["_id"] == "log_1"
        assert result[1]["_id"] == "log_2"

        # Verify query parameters
        query_call = mock_db.audit_logs.find.call_args[0][0]
        assert query_call["user_id"] == "user_123"

    @pytest.mark.asyncio
    async def test_get_user_events_filters_by_event_type(self, audit_service, mock_db):
        """Test filtering events by type"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        await audit_service.get_user_events(
            "user_456",
            event_type=AuditEventType.LOGIN
        )

        query_call = mock_db.audit_logs.find.call_args[0][0]
        assert query_call["event_type"] == "login"

    @pytest.mark.asyncio
    async def test_get_user_events_filters_by_action(self, audit_service, mock_db):
        """Test filtering events by action"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        await audit_service.get_user_events(
            "user_789",
            action=AuditAction.BLOCK
        )

        query_call = mock_db.audit_logs.find.call_args[0][0]
        assert query_call["action"] == "block"

    @pytest.mark.asyncio
    async def test_get_user_events_pagination(self, audit_service, mock_db):
        """Test pagination with skip and limit"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        await audit_service.get_user_events("user_111", limit=50, skip=100)

        mock_cursor.skip.assert_called_with(100)
        mock_cursor.limit.assert_called_with(50)

    @pytest.mark.asyncio
    async def test_get_user_events_returns_empty_on_error(self, audit_service, mock_db):
        """Test that query errors return empty list"""
        mock_db.audit_logs.find = MagicMock(side_effect=Exception("Query error"))

        result = await audit_service.get_user_events("user_error")

        assert result == []


# ============================================================================
# TEST: AuditLogService - get_flagged_events()
# ============================================================================

class TestAuditLogServiceGetFlaggedEvents:
    """Test querying flagged/blocked events"""

    @pytest.mark.asyncio
    async def test_get_flagged_events_last_24h(self, audit_service, mock_db):
        """Test retrieving flagged events from last 24 hours"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {"_id": "log_1", "action": "block", "event_type": "moderation_input"},
            {"_id": "log_2", "action": "flag", "event_type": "captcha_verify"},
        ])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        result = await audit_service.get_flagged_events(hours=24)

        assert len(result) == 2

        # Verify query includes action filter and timestamp
        query_call = mock_db.audit_logs.find.call_args[0][0]
        assert "action" in query_call
        assert query_call["action"]["$in"] == ["block", "flag"]
        assert "timestamp" in query_call

    @pytest.mark.asyncio
    async def test_get_flagged_events_filters_by_type(self, audit_service, mock_db):
        """Test filtering flagged events by type"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        await audit_service.get_flagged_events(
            event_type=AuditEventType.MODERATION_INPUT
        )

        query_call = mock_db.audit_logs.find.call_args[0][0]
        assert query_call["event_type"] == "moderation_input"

    @pytest.mark.asyncio
    async def test_get_flagged_events_custom_time_window(self, audit_service, mock_db):
        """Test custom time window (e.g., last 7 days)"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        await audit_service.get_flagged_events(hours=168)  # 7 days

        # Just verify it runs without error
        assert mock_db.audit_logs.find.called


# ============================================================================
# TEST: AuditLogService - get_ip_events()
# ============================================================================

class TestAuditLogServiceGetIpEvents:
    """Test querying events by IP address"""

    @pytest.mark.asyncio
    async def test_get_ip_events_returns_all_from_ip(self, audit_service, mock_db):
        """Test retrieving all events from a specific IP"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {"_id": "log_1", "ip_address": "203.0.113.50", "event_type": "register"},
            {"_id": "log_2", "ip_address": "203.0.113.50", "event_type": "login"},
            {"_id": "log_3", "ip_address": "203.0.113.50", "event_type": "login"},
        ])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        result = await audit_service.get_ip_events("203.0.113.50")

        assert len(result) == 3

        # Verify query
        query_call = mock_db.audit_logs.find.call_args[0][0]
        assert query_call["ip_address"] == "203.0.113.50"
        assert "timestamp" in query_call

    @pytest.mark.asyncio
    async def test_get_ip_events_custom_time_window(self, audit_service, mock_db):
        """Test custom time window for IP events"""
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_cursor.sort = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_db.audit_logs.find = MagicMock(return_value=mock_cursor)

        await audit_service.get_ip_events("10.0.0.1", hours=1)  # Last hour

        assert mock_db.audit_logs.find.called


# ============================================================================
# TEST: Singleton get_audit_log_service()
# ============================================================================

class TestGetAuditLogService:
    """Test singleton factory function"""

    @patch("app.db.mongodb.get_database")
    def test_get_audit_log_service_returns_singleton(self, mock_get_db):
        """Test that get_audit_log_service returns the same instance"""
        mock_get_db.return_value = MagicMock()

        # Reset singleton
        import app.services.audit_log_service as audit_module
        audit_module._audit_log_service = None

        service1 = get_audit_log_service()
        service2 = get_audit_log_service()

        assert service1 is service2

    @patch("app.db.mongodb.get_database")
    def test_get_audit_log_service_creates_instance(self, mock_get_db):
        """Test that get_audit_log_service creates AuditLogService instance"""
        mock_db = MagicMock()
        mock_get_db.return_value = mock_db

        # Reset singleton
        import app.services.audit_log_service as audit_module
        audit_module._audit_log_service = None

        service = get_audit_log_service()

        assert isinstance(service, AuditLogService)
        assert service.db is mock_db


# ============================================================================
# TEST: Enum Values
# ============================================================================

class TestAuditEnums:
    """Test AuditEventType and AuditAction enums"""

    def test_audit_event_type_values(self):
        """Test that all expected event types exist"""
        expected_types = [
            "moderation_input",
            "moderation_output",
            "email_validation",
            "captcha_verify",
            "register",
            "login",
            "logout",
            "account_suspend",
            "account_reinstate",
            "rate_limit_hit",
            "risk_score_calculated",
            "abuse_report_submitted",
            "abuse_report_reviewed",
        ]

        for event_type in expected_types:
            assert any(e.value == event_type for e in AuditEventType)

    def test_audit_action_values(self):
        """Test that all expected actions exist"""
        expected_actions = ["allow", "block", "monitor", "flag", "error"]

        for action in expected_actions:
            assert any(a.value == action for a in AuditAction)

