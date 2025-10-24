# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Account Lockout Service

Tracks failed login attempts and implements temporary account lockouts
to prevent brute force and credential stuffing attacks.

Based on OWASP Authentication Security best practices:
- Track failed attempts per email address
- Implement progressive delays
- Temporary lockout after threshold
- Clear attempts on successful login
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple
import redis.asyncio as redis

logger = logging.getLogger(__name__)


class AccountLockoutService:
    """
    Service to track failed login attempts and implement account lockouts.

    Security Features:
    - Tracks failed attempts per email in Redis
    - 15-minute window for attempt counting
    - 5 failed attempts = 15-minute lockout
    - Exponential backoff for repeated lockouts
    - Automatic cleanup of old attempt records
    """

    def __init__(self, redis_client: redis.Redis):
        """
        Initialize account lockout service.

        Args:
            redis_client: Redis client for storing attempt data
        """
        self.redis = redis_client

        # Configuration
        self.max_attempts = 5  # Maximum failed attempts before lockout
        self.attempt_window = 900  # 15 minutes in seconds
        self.lockout_duration = 900  # 15 minutes lockout in seconds
        self.lockout_multiplier = 2  # Exponential backoff multiplier

    def _get_attempt_key(self, email: str) -> str:
        """Get Redis key for failed attempt counter."""
        return f"login_attempts:{email}"

    def _get_lockout_key(self, email: str) -> str:
        """Get Redis key for lockout timestamp."""
        return f"account_locked:{email}"

    def _get_lockout_count_key(self, email: str) -> str:
        """Get Redis key for total lockout count (for exponential backoff)."""
        return f"lockout_count:{email}"

    async def is_account_locked(self, email: str) -> Tuple[bool, Optional[datetime]]:
        """
        Check if account is currently locked out.

        Args:
            email: User's email address

        Returns:
            Tuple of (is_locked, unlock_time)
        """
        try:
            lockout_key = self._get_lockout_key(email)
            lockout_until_str = await self.redis.get(lockout_key)

            if not lockout_until_str:
                return False, None

            # Parse lockout expiration time
            lockout_until = datetime.fromisoformat(lockout_until_str.decode())

            # Check if lockout has expired
            if datetime.utcnow() >= lockout_until:
                # Lockout expired, clean up
                await self.redis.delete(lockout_key)
                return False, None

            return True, lockout_until

        except Exception as e:
            logger.error(f"Error checking account lockout for {email}: {e}")
            # Fail open - don't block legitimate users if Redis fails
            return False, None

    async def record_failed_attempt(self, email: str, ip_address: Optional[str] = None) -> dict:
        """
        Record a failed login attempt and check if lockout should be triggered.

        Args:
            email: User's email address
            ip_address: IP address of the attempt (for logging)

        Returns:
            Dictionary with:
                - locked: bool (whether account is now locked)
                - attempts: int (current attempt count)
                - unlock_time: datetime (when lockout expires, if locked)
        """
        try:
            attempt_key = self._get_attempt_key(email)

            # Increment attempt counter with expiry
            attempts = await self.redis.incr(attempt_key)

            # Set expiry on first attempt (15-minute rolling window)
            if attempts == 1:
                await self.redis.expire(attempt_key, self.attempt_window)

            logger.warning(
                f"Failed login attempt {attempts}/{self.max_attempts} for {email} "
                f"from IP {ip_address or 'unknown'}"
            )

            # Check if threshold exceeded
            if attempts >= self.max_attempts:
                return await self._trigger_lockout(email, attempts)

            return {
                "locked": False,
                "attempts": attempts,
                "remaining_attempts": self.max_attempts - attempts,
                "unlock_time": None
            }

        except Exception as e:
            logger.error(f"Error recording failed attempt for {email}: {e}")
            # Fail open - don't block legitimate users if Redis fails
            return {
                "locked": False,
                "attempts": 0,
                "remaining_attempts": self.max_attempts,
                "unlock_time": None
            }

    async def _trigger_lockout(self, email: str, attempts: int) -> dict:
        """
        Trigger account lockout after too many failed attempts.

        Args:
            email: User's email address
            attempts: Number of failed attempts

        Returns:
            Dictionary with lockout details
        """
        try:
            lockout_count_key = self._get_lockout_count_key(email)
            lockout_key = self._get_lockout_key(email)

            # Get total lockout count for this email (for exponential backoff)
            lockout_count = await self.redis.incr(lockout_count_key)

            # Set expiry for lockout count (24 hours)
            await self.redis.expire(lockout_count_key, 86400)

            # Calculate lockout duration with exponential backoff
            # First lockout: 15 min, second: 30 min, third: 60 min, etc.
            duration_seconds = self.lockout_duration * (self.lockout_multiplier ** (lockout_count - 1))

            # Cap at 4 hours max
            duration_seconds = min(duration_seconds, 14400)

            unlock_time = datetime.utcnow() + timedelta(seconds=duration_seconds)

            # Store lockout expiration time
            await self.redis.set(
                lockout_key,
                unlock_time.isoformat(),
                ex=int(duration_seconds)
            )

            # Clear attempt counter (will start fresh after lockout expires)
            attempt_key = self._get_attempt_key(email)
            await self.redis.delete(attempt_key)

            logger.error(
                f"ACCOUNT LOCKED: {email} after {attempts} failed attempts. "
                f"Lockout #{lockout_count}, duration: {duration_seconds/60:.1f} minutes, "
                f"unlocks at {unlock_time.isoformat()}"
            )

            return {
                "locked": True,
                "attempts": attempts,
                "unlock_time": unlock_time,
                "lockout_count": lockout_count,
                "duration_minutes": duration_seconds / 60
            }

        except Exception as e:
            logger.error(f"Error triggering lockout for {email}: {e}")
            # If lockout fails, at least return the attempt info
            return {
                "locked": False,
                "attempts": attempts,
                "unlock_time": None
            }

    async def clear_failed_attempts(self, email: str):
        """
        Clear failed attempt counter after successful login.

        Args:
            email: User's email address
        """
        try:
            attempt_key = self._get_attempt_key(email)
            await self.redis.delete(attempt_key)
            logger.info(f"Cleared failed login attempts for {email}")
        except Exception as e:
            logger.error(f"Error clearing attempts for {email}: {e}")

    async def get_lockout_info(self, email: str) -> dict:
        """
        Get current lockout status and attempt count for an email.

        Args:
            email: User's email address

        Returns:
            Dictionary with lockout status
        """
        try:
            # Check if locked
            is_locked, unlock_time = await self.is_account_locked(email)

            if is_locked:
                return {
                    "locked": True,
                    "unlock_time": unlock_time,
                    "minutes_remaining": (unlock_time - datetime.utcnow()).total_seconds() / 60
                }

            # Get attempt count
            attempt_key = self._get_attempt_key(email)
            attempts = await self.redis.get(attempt_key)
            attempts = int(attempts) if attempts else 0

            return {
                "locked": False,
                "attempts": attempts,
                "remaining_attempts": max(0, self.max_attempts - attempts),
                "unlock_time": None
            }

        except Exception as e:
            logger.error(f"Error getting lockout info for {email}: {e}")
            return {
                "locked": False,
                "attempts": 0,
                "remaining_attempts": self.max_attempts,
                "unlock_time": None
            }


# Singleton instance
_lockout_service: Optional[AccountLockoutService] = None


def get_lockout_service(redis_client: redis.Redis) -> AccountLockoutService:
    """
    Get or create account lockout service singleton.

    Args:
        redis_client: Redis client instance

    Returns:
        AccountLockoutService instance
    """
    global _lockout_service
    if _lockout_service is None:
        _lockout_service = AccountLockoutService(redis_client)
    return _lockout_service
