# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Session Management Service

Tracks user sessions, implements inactivity timeouts, concurrent session limits,
and provides session activity logging for security auditing.

Features:
- Redis-based session tracking
- Automatic session expiry on inactivity
- Concurrent session limits per user
- Session activity logging
- Device/IP tracking for security
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict
import json

import redis.asyncio as redis
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SessionInfo:
    """Information about an active session."""
    session_id: str
    user_id: str
    created_at: datetime
    last_activity: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    device_info: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for Redis storage."""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "ip_address": self.ip_address or "",
            "user_agent": self.user_agent or "",
            "device_info": self.device_info or "",
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SessionInfo":
        """Create SessionInfo from dictionary."""
        return cls(
            session_id=data["session_id"],
            user_id=data["user_id"],
            created_at=datetime.fromisoformat(data["created_at"]),
            last_activity=datetime.fromisoformat(data["last_activity"]),
            ip_address=data.get("ip_address") or None,
            user_agent=data.get("user_agent") or None,
            device_info=data.get("device_info") or None,
        )


class SessionManager:
    """Manages user sessions with Redis storage and security features."""

    # Session configuration
    INACTIVITY_TIMEOUT_MINUTES = 60  # 1 hour of inactivity logs user out
    MAX_SESSION_LIFETIME_DAYS = 30   # Maximum session lifetime (matches refresh token)
    MAX_CONCURRENT_SESSIONS = 5       # Maximum concurrent sessions per user

    def __init__(self, redis_client: redis.Redis):
        """Initialize session manager with Redis client.

        Args:
            redis_client: Redis client instance for session storage
        """
        self.redis = redis_client

    def _get_session_key(self, session_id: str) -> str:
        """Generate Redis key for session data."""
        return f"session:{session_id}"

    def _get_user_sessions_key(self, user_id: str) -> str:
        """Generate Redis key for user's session list."""
        return f"user_sessions:{user_id}"

    def _get_activity_log_key(self, user_id: str) -> str:
        """Generate Redis key for user's activity log."""
        return f"session_activity:{user_id}"

    async def create_session(
        self,
        session_id: str,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        device_info: Optional[str] = None
    ) -> SessionInfo:
        """Create a new session for a user.

        Enforces concurrent session limits by removing oldest sessions if needed.

        Args:
            session_id: Unique session identifier (typically from JWT jti)
            user_id: User's ID
            ip_address: Client IP address
            user_agent: Client User-Agent string
            device_info: Parsed device information

        Returns:
            SessionInfo: Created session information
        """
        now = datetime.utcnow()

        session = SessionInfo(
            session_id=session_id,
            user_id=user_id,
            created_at=now,
            last_activity=now,
            ip_address=ip_address,
            user_agent=user_agent,
            device_info=device_info
        )

        try:
            # Store session data
            session_key = self._get_session_key(session_id)
            session_ttl = int(timedelta(days=self.MAX_SESSION_LIFETIME_DAYS).total_seconds())
            await self.redis.setex(
                session_key,
                session_ttl,
                json.dumps(session.to_dict())
            )

            # Add session to user's session list (sorted set by creation time)
            user_sessions_key = self._get_user_sessions_key(user_id)
            await self.redis.zadd(
                user_sessions_key,
                {session_id: now.timestamp()}
            )
            await self.redis.expire(user_sessions_key, session_ttl)

            # Enforce concurrent session limit
            await self._enforce_session_limit(user_id)

            # Log session creation
            await self._log_activity(
                user_id,
                "session_created",
                {
                    "session_id": session_id,
                    "ip_address": ip_address,
                    "device_info": device_info
                }
            )

            logger.info(f"Created session {session_id} for user {user_id} from {ip_address}")
            return session

        except Exception as e:
            logger.error(f"Error creating session: {e}")
            raise

    async def _get_session_data(self, session_id: str) -> Optional[SessionInfo]:
        """Get session data without expiry check (internal use).

        Args:
            session_id: Session identifier

        Returns:
            SessionInfo if exists, None otherwise
        """
        try:
            session_key = self._get_session_key(session_id)
            session_data = await self.redis.get(session_key)

            if not session_data:
                return None

            return SessionInfo.from_dict(json.loads(session_data))

        except Exception as e:
            logger.error(f"Error retrieving session data {session_id}: {e}")
            return None

    async def get_session(self, session_id: str) -> Optional[SessionInfo]:
        """Retrieve session information.

        Args:
            session_id: Session identifier

        Returns:
            SessionInfo if session exists and is valid, None otherwise
        """
        try:
            session = await self._get_session_data(session_id)

            if not session:
                return None

            # Check if session has expired due to inactivity
            inactivity_duration = datetime.utcnow() - session.last_activity
            if inactivity_duration > timedelta(minutes=self.INACTIVITY_TIMEOUT_MINUTES):
                await self.destroy_session(session_id, reason="inactivity_timeout")
                return None

            return session

        except Exception as e:
            logger.error(f"Error retrieving session {session_id}: {e}")
            return None

    async def update_activity(self, session_id: str) -> bool:
        """Update last activity timestamp for a session.

        Should be called on every authenticated request to track activity.

        Args:
            session_id: Session identifier

        Returns:
            bool: True if updated successfully, False otherwise
        """
        try:
            session = await self.get_session(session_id)
            if not session:
                return False

            # Update last activity
            session.last_activity = datetime.utcnow()

            session_key = self._get_session_key(session_id)
            session_ttl = int(timedelta(days=self.MAX_SESSION_LIFETIME_DAYS).total_seconds())
            await self.redis.setex(
                session_key,
                session_ttl,
                json.dumps(session.to_dict())
            )

            return True

        except Exception as e:
            logger.error(f"Error updating session activity: {e}")
            return False

    async def destroy_session(self, session_id: str, reason: str = "logout") -> bool:
        """Destroy a session (logout).

        Args:
            session_id: Session identifier
            reason: Reason for session destruction (logout, timeout, etc.)

        Returns:
            bool: True if destroyed successfully, False otherwise
        """
        try:
            # Get session info before deletion for logging (without expiry check to avoid recursion)
            session = await self._get_session_data(session_id)
            if not session:
                return False

            # Remove from Redis
            session_key = self._get_session_key(session_id)
            await self.redis.delete(session_key)

            # Remove from user's session list
            user_sessions_key = self._get_user_sessions_key(session.user_id)
            await self.redis.zrem(user_sessions_key, session_id)

            # Log session destruction
            await self._log_activity(
                session.user_id,
                f"session_destroyed_{reason}",
                {"session_id": session_id}
            )

            logger.info(f"Destroyed session {session_id} for user {session.user_id} (reason: {reason})")
            return True

        except Exception as e:
            logger.error(f"Error destroying session {session_id}: {e}")
            return False

    async def get_user_sessions(self, user_id: str) -> List[SessionInfo]:
        """Get all active sessions for a user.

        Args:
            user_id: User's ID

        Returns:
            List of active SessionInfo objects
        """
        try:
            user_sessions_key = self._get_user_sessions_key(user_id)
            session_ids = await self.redis.zrange(user_sessions_key, 0, -1)

            sessions = []
            for session_id in session_ids:
                session = await self.get_session(session_id)
                if session:
                    sessions.append(session)

            return sessions

        except Exception as e:
            logger.error(f"Error getting user sessions: {e}")
            return []

    async def destroy_all_user_sessions(self, user_id: str, except_session: Optional[str] = None) -> int:
        """Destroy all sessions for a user (useful for security events).

        Args:
            user_id: User's ID
            except_session: Optional session ID to preserve (current session)

        Returns:
            int: Number of sessions destroyed
        """
        try:
            sessions = await self.get_user_sessions(user_id)
            destroyed_count = 0

            for session in sessions:
                if except_session and session.session_id == except_session:
                    continue

                if await self.destroy_session(session.session_id, reason="admin_logout_all"):
                    destroyed_count += 1

            logger.warning(f"Destroyed {destroyed_count} sessions for user {user_id}")
            return destroyed_count

        except Exception as e:
            logger.error(f"Error destroying all user sessions: {e}")
            return 0

    async def _enforce_session_limit(self, user_id: str) -> int:
        """Enforce maximum concurrent sessions limit for a user.

        Removes oldest sessions if limit is exceeded.

        Args:
            user_id: User's ID

        Returns:
            int: Number of sessions removed
        """
        try:
            user_sessions_key = self._get_user_sessions_key(user_id)
            session_count = await self.redis.zcard(user_sessions_key)

            if session_count <= self.MAX_CONCURRENT_SESSIONS:
                return 0

            # Get oldest sessions to remove
            excess_count = session_count - self.MAX_CONCURRENT_SESSIONS
            oldest_sessions = await self.redis.zrange(user_sessions_key, 0, excess_count - 1)

            # Remove oldest sessions
            removed_count = 0
            for session_id in oldest_sessions:
                if await self.destroy_session(session_id, reason="concurrent_limit"):
                    removed_count += 1

            logger.info(
                f"Enforced session limit for user {user_id}: "
                f"removed {removed_count} oldest sessions"
            )
            return removed_count

        except Exception as e:
            logger.error(f"Error enforcing session limit: {e}")
            return 0

    async def _log_activity(self, user_id: str, event_type: str, metadata: Dict[str, Any]) -> None:
        """Log session activity for security auditing.

        Uses Redis lists with TTL for temporary activity logs.

        Args:
            user_id: User's ID
            event_type: Type of activity (login, logout, etc.)
            metadata: Additional event metadata
        """
        try:
            activity_log_key = self._get_activity_log_key(user_id)

            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "event_type": event_type,
                "metadata": metadata
            }

            # Add to list (newest first)
            await self.redis.lpush(activity_log_key, json.dumps(log_entry))

            # Trim to last 100 entries
            await self.redis.ltrim(activity_log_key, 0, 99)

            # Set TTL (30 days)
            await self.redis.expire(
                activity_log_key,
                int(timedelta(days=30).total_seconds())
            )

        except Exception as e:
            logger.error(f"Error logging activity: {e}")

    async def get_activity_log(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent session activity for a user.

        Args:
            user_id: User's ID
            limit: Maximum number of entries to return

        Returns:
            List of activity log entries
        """
        try:
            activity_log_key = self._get_activity_log_key(user_id)
            entries = await self.redis.lrange(activity_log_key, 0, limit - 1)

            return [json.loads(entry) for entry in entries]

        except Exception as e:
            logger.error(f"Error getting activity log: {e}")
            return []

    async def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions (maintenance task).

        Returns:
            int: Number of sessions cleaned up
        """
        # Redis TTL handles most cleanup, but this can be used for manual cleanup
        logger.info("Session cleanup: Redis TTL handles automatic expiry")
        return 0


# Singleton instance (will be initialized with Redis client)
_session_manager: Optional[SessionManager] = None


def get_session_manager(redis_client: redis.Redis) -> SessionManager:
    """Get or create SessionManager instance.

    Args:
        redis_client: Redis client instance

    Returns:
        SessionManager: Singleton session manager instance
    """
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager(redis_client)
    return _session_manager
