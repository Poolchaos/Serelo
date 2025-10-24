# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""OAuth state token management with Redis storage.

Handles secure state token generation, storage, and validation for OAuth flows.
State tokens include PKCE verifiers and are stored in Redis with TTL.
"""
import hmac
import hashlib
import json
from typing import Optional
from datetime import datetime, timedelta

from redis.asyncio import Redis

from app.core.config import settings
from app.schemas.oauth import OAuthProvider, OAuthState


class OAuthStateManager:
    """Manages OAuth state tokens with Redis storage and HMAC signing."""

    def __init__(self, redis: Redis):
        """
        Initialize state manager.

        Args:
            redis: Redis client instance
        """
        self.redis = redis
        self.secret = settings.OAUTH_STATE_SECRET.encode()
        self.state_ttl = 600  # 10 minutes

    def _sign_state(self, state_token: str) -> str:
        """
        Generate HMAC signature for state token.

        Args:
            state_token: State token to sign

        Returns:
            str: HMAC signature (hex)
        """
        return hmac.new(
            self.secret,
            state_token.encode(),
            hashlib.sha256
        ).hexdigest()

    def _verify_signature(self, state_token: str, signature: str) -> bool:
        """
        Verify HMAC signature for state token.

        Args:
            state_token: State token to verify
            signature: Signature to check

        Returns:
            bool: True if signature is valid
        """
        expected_signature = self._sign_state(state_token)
        return hmac.compare_digest(expected_signature, signature)

    async def create_state(
        self,
        state_token: str,
        code_verifier: str,
        provider: OAuthProvider,
        redirect_after: Optional[str] = None,
        linking_mode: bool = False,
        user_id: Optional[str] = None
    ) -> OAuthState:
        """
        Create and store OAuth state in Redis.

        Args:
            state_token: Unique state token
            code_verifier: PKCE code verifier
            provider: OAuth provider
            redirect_after: URL to redirect to after auth
            linking_mode: True if linking account to existing user
            user_id: User ID if linking mode

        Returns:
            OAuthState: Created state object
        """
        # Create state object
        state = OAuthState(
            state_token=state_token,
            code_verifier=code_verifier,
            provider=provider,
            redirect_after=redirect_after,
            linking_mode=linking_mode,
            user_id=user_id,
            created_at=datetime.utcnow()
        )

        # Generate signature
        signature = self._sign_state(state_token)

        # Store in Redis with TTL
        redis_key = f"oauth_state:{state_token}"
        redis_data = {
            "signature": signature,
            **state.model_dump(mode="json")
        }

        await self.redis.setex(
            redis_key,
            self.state_ttl,
            json.dumps(redis_data)
        )

        return state

    async def get_state(self, state_token: str) -> Optional[OAuthState]:
        """
        Retrieve and validate OAuth state from Redis.

        Args:
            state_token: State token to retrieve

        Returns:
            OAuthState: Retrieved state or None if invalid/expired
        """
        redis_key = f"oauth_state:{state_token}"

        # Get from Redis
        data_json = await self.redis.get(redis_key)
        if not data_json:
            return None

        try:
            data = json.loads(data_json)
        except json.JSONDecodeError:
            return None

        # Verify signature
        signature = data.pop("signature", None)
        if not signature or not self._verify_signature(state_token, signature):
            # Delete invalid state
            await self.redis.delete(redis_key)
            return None

        # Parse datetime
        if "created_at" in data and isinstance(data["created_at"], str):
            data["created_at"] = datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))

        # Create state object
        return OAuthState(**data)

    async def consume_state(self, state_token: str) -> Optional[OAuthState]:
        """
        Retrieve state and delete it (one-time use).

        Args:
            state_token: State token to consume

        Returns:
            OAuthState: Retrieved state or None if invalid/expired
        """
        state = await self.get_state(state_token)
        if state:
            # Delete state from Redis (one-time use)
            redis_key = f"oauth_state:{state_token}"
            await self.redis.delete(redis_key)

        return state

    async def cleanup_expired_states(self) -> int:
        """
        Clean up expired state tokens from Redis.

        Returns:
            int: Number of expired states deleted
        """
        # Redis automatically expires keys with TTL, but we can manually scan
        # for states older than TTL that might not have been cleaned up
        pattern = "oauth_state:*"
        deleted = 0

        async for key in self.redis.scan_iter(match=pattern):
            # Check TTL
            ttl = await self.redis.ttl(key)
            if ttl == -2:  # Key doesn't exist
                continue
            elif ttl == -1:  # Key exists but has no TTL (shouldn't happen)
                await self.redis.delete(key)
                deleted += 1

        return deleted


async def get_oauth_state_manager(redis: Redis) -> OAuthStateManager:
    """Factory function to get OAuth state manager instance."""
    return OAuthStateManager(redis)
