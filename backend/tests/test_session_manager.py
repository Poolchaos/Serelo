# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for Session Management Service

Tests session tracking, timeouts, concurrent session limits, and activity logging.
"""
import pytest
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

from app.services.session_manager import SessionManager, SessionInfo


class TestSessionManager:
    """Test session management functionality."""

    @pytest.fixture
    async def mock_redis(self):
        """Create a mock Redis client."""
        redis = AsyncMock()
        redis.setex = AsyncMock()
        redis.get = AsyncMock()
        redis.delete = AsyncMock()
        redis.zadd = AsyncMock()
        redis.zrem = AsyncMock()
        redis.zcard = AsyncMock(return_value=0)
        redis.zrange = AsyncMock(return_value=[])
        redis.expire = AsyncMock()
        redis.lpush = AsyncMock()
        redis.ltrim = AsyncMock()
        redis.lrange = AsyncMock(return_value=[])
        return redis

    @pytest.fixture
    def session_manager(self, mock_redis):
        """Create SessionManager with mocked Redis."""
        return SessionManager(mock_redis)

    async def test_create_session(self, session_manager, mock_redis):
        """Test creating a new session."""
        session = await session_manager.create_session(
            session_id="test_session_123",
            user_id="user_456",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            device_info="Desktop - Chrome"
        )

        assert session.session_id == "test_session_123"
        assert session.user_id == "user_456"
        assert session.ip_address == "192.168.1.1"
        assert session.user_agent == "Mozilla/5.0"
        assert session.device_info == "Desktop - Chrome"
        assert isinstance(session.created_at, datetime)
        assert isinstance(session.last_activity, datetime)

        # Verify Redis calls
        mock_redis.setex.assert_called()
        mock_redis.zadd.assert_called()

    async def test_get_session_success(self, session_manager, mock_redis):
        """Test retrieving an existing session."""
        # Mock Redis to return session data
        session_data = {
            "session_id": "test_123",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "192.168.1.1",
            "user_agent": "Mozilla/5.0",
            "device_info": "Desktop"
        }
        mock_redis.get.return_value = json.dumps(session_data)

        session = await session_manager.get_session("test_123")

        assert session is not None
        assert session.session_id == "test_123"
        assert session.user_id == "user_456"
        mock_redis.get.assert_called_once()

    async def test_get_session_not_found(self, session_manager, mock_redis):
        """Test retrieving non-existent session."""
        mock_redis.get.return_value = None

        session = await session_manager.get_session("nonexistent")

        assert session is None

    async def test_get_session_expired_by_inactivity(self, session_manager, mock_redis):
        """Test that inactive sessions are automatically expired."""
        # Create session with old last_activity
        old_time = datetime.utcnow() - timedelta(hours=2)  # 2 hours ago
        session_data = {
            "session_id": "test_123",
            "user_id": "user_456",
            "created_at": old_time.isoformat(),
            "last_activity": old_time.isoformat(),
            "ip_address": "192.168.1.1",
            "user_agent": "",
            "device_info": ""
        }
        mock_redis.get.return_value = json.dumps(session_data)

        session = await session_manager.get_session("test_123")

        # Session should be destroyed due to inactivity
        assert session is None
        mock_redis.delete.assert_called()

    async def test_update_activity(self, session_manager, mock_redis):
        """Test updating session activity timestamp."""
        # Mock existing session
        session_data = {
            "session_id": "test_123",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "192.168.1.1",
            "user_agent": "",
            "device_info": ""
        }
        mock_redis.get.return_value = json.dumps(session_data)

        result = await session_manager.update_activity("test_123")

        assert result is True
        # Should update session in Redis
        assert mock_redis.setex.call_count >= 1

    async def test_destroy_session(self, session_manager, mock_redis):
        """Test destroying a session (logout)."""
        # Mock existing session
        session_data = {
            "session_id": "test_123",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "",
            "user_agent": "",
            "device_info": ""
        }
        mock_redis.get.return_value = json.dumps(session_data)

        result = await session_manager.destroy_session("test_123", reason="logout")

        assert result is True
        mock_redis.delete.assert_called()
        mock_redis.zrem.assert_called()

    async def test_get_user_sessions(self, session_manager, mock_redis):
        """Test getting all sessions for a user."""
        # Mock user has 2 sessions
        mock_redis.zrange.return_value = ["session_1", "session_2"]

        session_data = {
            "session_id": "session_1",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "",
            "user_agent": "",
            "device_info": ""
        }
        mock_redis.get.return_value = json.dumps(session_data)

        sessions = await session_manager.get_user_sessions("user_456")

        assert len(sessions) == 2
        mock_redis.zrange.assert_called_once()

    async def test_concurrent_session_limit_enforcement(self, session_manager, mock_redis):
        """Test that concurrent session limit is enforced."""
        # Mock 6 existing sessions (limit is 5)
        mock_redis.zcard.return_value = 6
        mock_redis.zrange.return_value = ["oldest_session"]

        # Mock get_session for the oldest session
        session_data = {
            "session_id": "oldest_session",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "",
            "user_agent": "",
            "device_info": ""
        }
        mock_redis.get.return_value = json.dumps(session_data)

        removed = await session_manager._enforce_session_limit("user_456")

        # Should remove 1 session to get back to limit
        assert removed == 1

    async def test_destroy_all_user_sessions(self, session_manager, mock_redis):
        """Test destroying all sessions for a user."""
        # Mock 2 sessions
        mock_redis.zrange.return_value = ["session_1", "session_2"]

        session_data = {
            "session_id": "session_1",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "",
            "user_agent": "",
            "device_info": ""
        }
        mock_redis.get.return_value = json.dumps(session_data)

        count = await session_manager.destroy_all_user_sessions("user_456")

        assert count == 2

    async def test_destroy_all_except_current_session(self, session_manager, mock_redis):
        """Test destroying all sessions except current one."""
        # Mock 2 sessions
        mock_redis.zrange.return_value = ["session_1", "session_2"]

        session_data_1 = {
            "session_id": "session_1",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "",
            "user_agent": "",
            "device_info": ""
        }
        session_data_2 = {
            "session_id": "session_2",
            "user_id": "user_456",
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "ip_address": "",
            "user_agent": "",
            "device_info": ""
        }

        # Return different data based on session_id
        def get_side_effect(key):
            if "session_1" in key:
                return json.dumps(session_data_1)
            elif "session_2" in key:
                return json.dumps(session_data_2)
            return None

        mock_redis.get.side_effect = get_side_effect

        count = await session_manager.destroy_all_user_sessions(
            "user_456",
            except_session="session_2"
        )

        # Should only destroy session_1, not session_2
        assert count == 1

    async def test_activity_logging(self, session_manager, mock_redis):
        """Test session activity logging."""
        await session_manager._log_activity(
            "user_456",
            "session_created",
            {"session_id": "test_123", "ip": "192.168.1.1"}
        )

        # Should add to Redis list
        mock_redis.lpush.assert_called_once()
        mock_redis.ltrim.assert_called_once()
        mock_redis.expire.assert_called()

    async def test_get_activity_log(self, session_manager, mock_redis):
        """Test retrieving activity log."""
        log_entries = [
            json.dumps({
                "timestamp": datetime.utcnow().isoformat(),
                "event_type": "session_created",
                "metadata": {"session_id": "123"}
            })
        ]
        mock_redis.lrange.return_value = log_entries

        logs = await session_manager.get_activity_log("user_456", limit=10)

        assert len(logs) == 1
        assert logs[0]["event_type"] == "session_created"
        mock_redis.lrange.assert_called_once()

    def test_session_info_serialization(self):
        """Test SessionInfo to/from dict conversion."""
        now = datetime.utcnow()
        session = SessionInfo(
            session_id="test_123",
            user_id="user_456",
            created_at=now,
            last_activity=now,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            device_info="Desktop"
        )

        # Test to_dict
        data = session.to_dict()
        assert data["session_id"] == "test_123"
        assert data["user_id"] == "user_456"
        assert data["ip_address"] == "192.168.1.1"

        # Test from_dict
        restored = SessionInfo.from_dict(data)
        assert restored.session_id == session.session_id
        assert restored.user_id == session.user_id
        assert restored.ip_address == session.ip_address

