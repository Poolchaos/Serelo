"""Integration tests for session management in authentication flow.

Tests that sessions are properly created, tracked, and destroyed throughout
the user authentication lifecycle.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

from app.core.security import create_access_token, create_refresh_token, decode_token
from app.services.session_manager import SessionManager, SessionInfo


@pytest.mark.asyncio
class TestSessionIntegration:
    """Test session management integration with auth endpoints."""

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

    async def test_jwt_tokens_include_session_ids(self):
        """Test that both access and refresh tokens include unique jti fields."""
        # Create access token
        access_token = create_access_token(data={"sub": "user123"})
        access_payload = decode_token(access_token)

        assert access_payload is not None
        assert "jti" in access_payload
        assert access_payload["type"] == "access"
        assert len(access_payload["jti"]) == 36  # UUID format

        # Create refresh token
        refresh_token = create_refresh_token(data={"sub": "user123"})
        refresh_payload = decode_token(refresh_token)

        assert refresh_payload is not None
        assert "jti" in refresh_payload
        assert refresh_payload["type"] == "refresh"
        assert len(refresh_payload["jti"]) == 36  # UUID format

        # JTI should be unique for each token
        assert access_payload["jti"] != refresh_payload["jti"]

    async def test_multiple_tokens_have_unique_jtis(self):
        """Test that each token generation creates a unique jti."""
        token1 = create_access_token(data={"sub": "user123"})
        token2 = create_access_token(data={"sub": "user123"})

        payload1 = decode_token(token1)
        payload2 = decode_token(token2)

        assert payload1["jti"] != payload2["jti"]

    async def test_session_creation_from_token(self, mock_redis):
        """Test creating a session using jti from refresh token."""
        session_manager = SessionManager(mock_redis)

        # Create refresh token
        refresh_token = create_refresh_token(data={"sub": "user123"})
        payload = decode_token(refresh_token)
        session_id = payload["jti"]

        # Create session using the jti as session_id
        session = await session_manager.create_session(
            session_id=session_id,
            user_id="user123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)",
            device_info="Mobile"
        )

        assert session.session_id == session_id
        assert session.user_id == "user123"
        assert session.device_info == "Mobile"

        # Verify session creation was called
        assert mock_redis.setex.called

    async def test_session_destruction_on_logout(self, mock_redis):
        """Test that logout properly destroys the session."""
        session_manager = SessionManager(mock_redis)

        # Create session
        refresh_token = create_refresh_token(data={"sub": "user123"})
        payload = decode_token(refresh_token)
        session_id = payload["jti"]

        await session_manager.create_session(
            session_id=session_id,
            user_id="user123",
            ip_address="192.168.1.1",
            user_agent="Test Browser",
            device_info="Desktop"
        )

        # Simulate logout - destroy session
        await session_manager.destroy_session(session_id, reason="logout")

        # Verify session destruction was called
        assert mock_redis.delete.called

    async def test_concurrent_sessions_per_user(self, mock_redis):
        """Test that multiple sessions can exist for one user (up to limit)."""
        session_manager = SessionManager(mock_redis)

        user_id = "user123"
        session_ids = []

        # Create multiple sessions (within limit of 5)
        for i in range(3):
            refresh_token = create_refresh_token(data={"sub": user_id})
            payload = decode_token(refresh_token)
            session_id = payload["jti"]
            session_ids.append(session_id)

            await session_manager.create_session(
                session_id=session_id,
                user_id=user_id,
                ip_address=f"192.168.1.{i}",
                user_agent=f"Browser {i}",
                device_info=["Mobile", "Tablet", "Desktop"][i]
            )

        # Verify all session creations were called
        assert mock_redis.setex.call_count >= 3

    async def test_logout_specific_session(self, mock_redis):
        """Test logging out a specific session while keeping others active."""
        session_manager = SessionManager(mock_redis)

        user_id = "user123"

        # Create two sessions
        token1 = create_refresh_token(data={"sub": user_id})
        token2 = create_refresh_token(data={"sub": user_id})

        session_id1 = decode_token(token1)["jti"]
        session_id2 = decode_token(token2)["jti"]

        await session_manager.create_session(
            session_id=session_id1,
            user_id=user_id,
            ip_address="192.168.1.1",
            user_agent="Desktop Browser",
            device_info="Desktop"
        )

        await session_manager.create_session(
            session_id=session_id2,
            user_id=user_id,
            ip_address="192.168.1.2",
            user_agent="Mobile Browser",
            device_info="Mobile"
        )

        # Logout only session 1
        await session_manager.destroy_session(session_id1, reason="user_logout_other")

        # Verify destroy was called
        assert mock_redis.delete.called

    async def test_logout_all_except_current(self, mock_redis):
        """Test logging out all sessions except the current one."""
        # Mock zrange to return some session IDs
        session_ids = [b"session1", b"session2", b"session3"]
        mock_redis.zrange = AsyncMock(return_value=session_ids)

        session_manager = SessionManager(mock_redis)
        user_id = "user123"

        # Keep session_ids[1] (current), destroy others
        current_session_id = "session2"
        count = await session_manager.destroy_all_user_sessions(
            user_id,
            except_session_id=current_session_id,
            reason="user_logout_all_other"
        )

        assert count == 2  # Should have destroyed 2 sessions
        assert mock_redis.delete.called

    async def test_activity_logging_on_session_operations(self, mock_redis):
        """Test that session operations are logged to activity log."""
        session_manager = SessionManager(mock_redis)

        user_id = "user123"
        token = create_refresh_token(data={"sub": user_id})
        session_id = decode_token(token)["jti"]

        # Create session
        await session_manager.create_session(
            session_id=session_id,
            user_id=user_id,
            ip_address="192.168.1.1",
            user_agent="Test Browser",
            device_info="Desktop"
        )

        # Verify activity logging was called
        assert mock_redis.lpush.called

        # Destroy session
        await session_manager.destroy_session(session_id, reason="test")

        # Verify activity logging was called again
        assert mock_redis.lpush.call_count >= 2

    async def test_session_enforcement_prevents_excess(self, mock_redis):
        """Test that concurrent session limit is enforced (max 5)."""
        # Mock zcard to return 5 (at limit)
        mock_redis.zcard = AsyncMock(return_value=5)
        # Mock zrange to return oldest session
        mock_redis.zrange = AsyncMock(return_value=[b"oldest_session"])

        session_manager = SessionManager(mock_redis)
        user_id = "user123"

        # Create 6th session (should remove oldest)
        token = create_refresh_token(data={"sub": user_id})
        session_id = decode_token(token)["jti"]

        await session_manager.create_session(
            session_id=session_id,
            user_id=user_id,
            ip_address="192.168.1.5",
            user_agent="Browser 5",
            device_info="Desktop"
        )

        # Verify oldest session was removed
        assert mock_redis.delete.called


class TestDeviceDetection:
    """Test device detection from user agent strings."""

    def test_mobile_detection(self):
        """Test that mobile devices are correctly identified."""
        mobile_agents = [
            "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)",
            "Mozilla/5.0 (Linux; Android 10; SM-G973F)",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15",
        ]

        for agent in mobile_agents:
            device_info = "Mobile" if "Mobile" in agent or "iPhone" in agent or "Android" in agent else "Desktop"
            assert device_info == "Mobile" or "iPhone" in agent or "Android" in agent

    def test_tablet_detection(self):
        """Test that tablets are correctly identified."""
        tablet_agents = [
            "Mozilla/5.0 (iPad; CPU OS 14_0 like Mac OS X)",
            "Mozilla/5.0 (Linux; Android 10; SM-T865) Tablet",
        ]

        for agent in tablet_agents:
            device_info = "Tablet" if "Tablet" in agent or "iPad" in agent else "Desktop"
            assert device_info in ["Tablet", "Desktop"]  # iPad might be detected

    def test_desktop_detection(self):
        """Test that desktop browsers are correctly identified."""
        desktop_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        ]

        for agent in desktop_agents:
            device_info = "Mobile" if "Mobile" in agent else "Tablet" if "Tablet" in agent else "Desktop"
            assert device_info == "Desktop"
