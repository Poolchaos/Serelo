# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
OAuth Service for Social Media Account Connections

Provides secure OAuth 2.0 flow management, token encryption, and token refresh
for all supported social media platforms.

Security Features:
- Token encryption at rest using Fernet (symmetric encryption)
- OAuth state parameter validation (CSRF protection)
- Secure token storage with automatic expiry tracking
- Token refresh automation

Usage:
    oauth_service = OAuthService(db, encryption_key)

    # Generate authorization URL
    auth_url, state = await oauth_service.get_authorization_url("facebook", redirect_uri)

    # Handle OAuth callback
    account = await oauth_service.handle_callback("facebook", code, state, user_id)
"""

import os
import secrets
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any
from urllib.parse import urlencode

import httpx
from bson import ObjectId
from cryptography.fernet import Fernet
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.social_media import ConnectedAccount, SocialPlatform, AccountStatus, AccountType


logger = logging.getLogger(__name__)


class TokenEncryptionService:
    """
    Handles encryption and decryption of OAuth tokens.
    Uses Fernet (symmetric encryption) for secure token storage.
    """

    def __init__(self, encryption_key: str):
        """
        Initialize encryption service.

        Args:
            encryption_key: Base64-encoded Fernet key from environment
        """
        if not encryption_key:
            raise ValueError("SOCIAL_TOKEN_ENCRYPTION_KEY environment variable is required")

        try:
            self.cipher = Fernet(encryption_key.encode())
        except Exception as e:
            raise ValueError(f"Invalid encryption key format: {e}")

    def encrypt_token(self, token: str) -> str:
        """Encrypt an access token."""
        try:
            encrypted = self.cipher.encrypt(token.encode())
            return encrypted.decode()
        except Exception as e:
            logger.error(f"Token encryption failed: {e}")
            raise

    def decrypt_token(self, encrypted_token: str) -> str:
        """Decrypt an access token."""
        try:
            decrypted = self.cipher.decrypt(encrypted_token.encode())
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Token decryption failed: {e}")
            raise


class OAuthStateManager:
    """
    Manages OAuth state parameters for CSRF protection.
    States are stored in memory with short TTL (10 minutes).
    """

    def __init__(self):
        self._states: Dict[str, Dict[str, Any]] = {}

    def generate_state(self, user_id: str, platform: str) -> str:
        """
        Generate a secure random state parameter.

        Args:
            user_id: User initiating OAuth flow
            platform: Social platform being connected

        Returns:
            Secure random state string
        """
        state = secrets.token_urlsafe(32)
        self._states[state] = {
            "user_id": user_id,
            "platform": platform,
            "created_at": datetime.utcnow(),
        }
        return state

    def validate_state(self, state: str, expected_user_id: str) -> bool:
        """
        Validate OAuth state parameter.

        Args:
            state: State parameter from OAuth callback
            expected_user_id: User ID that initiated the flow

        Returns:
            True if state is valid and matches user
        """
        if state not in self._states:
            logger.warning(f"Invalid OAuth state: {state}")
            return False

        state_data = self._states[state]

        # Check expiry (10 minutes)
        if datetime.utcnow() - state_data["created_at"] > timedelta(minutes=10):
            logger.warning(f"Expired OAuth state: {state}")
            del self._states[state]
            return False

        # Check user ID
        if state_data["user_id"] != expected_user_id:
            logger.warning(f"OAuth state user mismatch: {state}")
            return False

        # Valid - remove state (one-time use)
        del self._states[state]
        return True

    def cleanup_expired_states(self):
        """Remove expired states from memory."""
        now = datetime.utcnow()
        expired = [
            state for state, data in self._states.items()
            if now - data["created_at"] > timedelta(minutes=10)
        ]
        for state in expired:
            del self._states[state]


class PlatformOAuthConfig:
    """Configuration for platform-specific OAuth flows."""

    FACEBOOK = {
        "auth_url": "https://www.facebook.com/v18.0/dialog/oauth",
        "token_url": "https://graph.facebook.com/v18.0/oauth/access_token",
        # Development mode: Only use approved permissions
        # After Facebook App Review, add: "pages_manage_posts", "pages_read_engagement"
        "scopes": ["public_profile", "email"],
        "token_expiry_days": 60,  # Facebook tokens expire in 60 days
    }

    LINKEDIN = {
        "auth_url": "https://www.linkedin.com/oauth/v2/authorization",
        "token_url": "https://www.linkedin.com/oauth/v2/accessToken",
        "scopes": ["openid", "profile", "w_member_social"],
        "token_expiry_days": 60,  # LinkedIn tokens expire in 60 days
    }

    @classmethod
    def get_config(cls, platform: str) -> Dict[str, Any]:
        """Get OAuth configuration for a platform."""
        configs = {
            "facebook": cls.FACEBOOK,
            "linkedin": cls.LINKEDIN,
        }
        return configs.get(platform.lower(), {})


class OAuthService:
    """
    Core OAuth service for social media platform authentication.
    Handles authorization flows, token management, and account connections.
    """

    def __init__(self, db: AsyncIOMotorDatabase, encryption_key: str):
        """
        Initialize OAuth service.

        Args:
            db: MongoDB database instance
            encryption_key: Fernet encryption key for token storage
        """
        self.db = db
        self.encryption = TokenEncryptionService(encryption_key)
        self.state_manager = OAuthStateManager()
        self.http_client = httpx.AsyncClient(timeout=30.0)

    async def get_authorization_url(
        self,
        platform: str,
        redirect_uri: str,
        user_id: str,
    ) -> Tuple[str, str]:
        """
        Generate OAuth authorization URL for a platform.

        Args:
            platform: Social platform (facebook, linkedin)
            redirect_uri: OAuth callback URL
            user_id: User initiating connection

        Returns:
            Tuple of (authorization_url, state_parameter)
        """
        config = PlatformOAuthConfig.get_config(platform)
        if not config:
            raise ValueError(f"Unsupported platform: {platform}")

        # Generate secure state parameter
        state = self.state_manager.generate_state(user_id, platform)

        # Get client ID from environment
        client_id_key = f"{platform.upper()}_CLIENT_ID"
        client_id = os.getenv(client_id_key)
        if not client_id:
            raise ValueError(f"Missing {client_id_key} environment variable")

        # Build authorization URL
        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "state": state,
            "scope": " ".join(config["scopes"]),
            "response_type": "code",
        }

        auth_url = f"{config['auth_url']}?{urlencode(params)}"

        logger.info(f"Generated OAuth URL for {platform} (user: {user_id})")
        return auth_url, state

    async def exchange_code_for_token(
        self,
        platform: str,
        code: str,
        redirect_uri: str,
    ) -> Dict[str, Any]:
        """
        Exchange authorization code for access token.

        Args:
            platform: Social platform
            code: Authorization code from OAuth callback
            redirect_uri: OAuth callback URL (must match)

        Returns:
            Token response with access_token, expires_in, etc.
        """
        config = PlatformOAuthConfig.get_config(platform)

        # Get client credentials from environment
        client_id = os.getenv(f"{platform.upper()}_CLIENT_ID")
        client_secret = os.getenv(f"{platform.upper()}_CLIENT_SECRET")

        if not client_id or not client_secret:
            raise ValueError(f"Missing {platform.upper()} OAuth credentials")

        # Exchange code for token
        data = {
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }

        try:
            response = await self.http_client.post(config["token_url"], data=data)
            response.raise_for_status()
            token_data = response.json()

            logger.info(f"Successfully exchanged code for {platform} token")
            return token_data

        except httpx.HTTPStatusError as e:
            logger.error(f"Token exchange failed for {platform}: {e.response.text}")
            raise ValueError(f"Failed to exchange authorization code: {e.response.text}")
        except Exception as e:
            logger.error(f"Token exchange error for {platform}: {e}")
            raise

    async def save_connected_account(
        self,
        user_id: str,
        platform: str,
        access_token: str,
        token_expires_in: int,
        account_data: Dict[str, Any],
        refresh_token: Optional[str] = None,
    ) -> ConnectedAccount:
        """
        Save a connected social media account to the database.

        Args:
            user_id: User connecting the account
            platform: Social platform
            access_token: OAuth access token (will be encrypted)
            token_expires_in: Token expiry time in seconds
            account_data: Platform-specific account information
            refresh_token: Optional refresh token

        Returns:
            Created ConnectedAccount instance
        """
        # Encrypt access token
        encrypted_token = self.encryption.encrypt_token(access_token)

        # Calculate token expiry
        token_expires_at = datetime.utcnow() + timedelta(seconds=token_expires_in)

        # Check if account already exists (same user, platform, and account_id)
        existing = await self.db.connected_accounts.find_one({
            "userId": ObjectId(user_id),
            "platform": platform,
            "accountId": account_data["id"],
        })

        # Prepare account data
        account_dict = {
            "userId": ObjectId(user_id),
            "platform": platform,
            "accountType": account_data.get("account_type", "profile"),
            "accountName": account_data.get("name", "Unknown Account"),
            "accountId": account_data["id"],
            "profileImageUrl": account_data.get("profile_image_url"),
            "encryptedAccessToken": encrypted_token,
            "refreshToken": refresh_token,
            "tokenExpiresAt": token_expires_at,
            "scopes": account_data.get("scopes", []),
            "status": "active",
            "lastVerifiedAt": datetime.utcnow(),
        }

        if existing:
            # Update existing account
            await self.db.connected_accounts.update_one(
                {"_id": existing["_id"]},
                {"$set": account_dict}
            )
            account_id = existing["_id"]
            logger.info(f"Updated existing connected account: {platform} - {account_dict['accountName']} (user: {user_id})")
        else:
            # Insert new account
            account_dict["connectedAt"] = datetime.utcnow()
            account_dict["postsPublished"] = 0
            result = await self.db.connected_accounts.insert_one(account_dict)
            account_id = result.inserted_id
            logger.info(f"Saved new connected account: {platform} - {account_dict['accountName']} (user: {user_id})")

        # Create ConnectedAccount instance
        account = ConnectedAccount(
            id=account_id,
            user_id=user_id,
            platform=SocialPlatform(platform),
            account_type=AccountType(account_data.get("account_type", "profile")),
            account_name=account_data.get("name", "Unknown Account"),
            account_id=account_data["id"],
            profile_image_url=account_data.get("profile_image_url"),
            encrypted_access_token=encrypted_token,
            refresh_token=refresh_token,
            token_expires_at=token_expires_at,
            scopes=account_data.get("scopes", []),
            status=AccountStatus.ACTIVE,
        )

        return account

    async def get_decrypted_token(self, account_id: str) -> Optional[str]:
        """
        Get decrypted access token for a connected account.

        Args:
            account_id: Connected account ID

        Returns:
            Decrypted access token or None if not found/expired
        """
        account_doc = await self.db.connected_accounts.find_one({"_id": account_id})
        if not account_doc:
            return None

        account = ConnectedAccount(**account_doc)

        # Check if token is expired
        if account.status != AccountStatus.ACTIVE:
            logger.warning(f"Account {account_id} is not active: {account.status}")
            return None

        if account.token_expires_at < datetime.utcnow():
            logger.warning(f"Token expired for account {account_id}")
            # Update status
            await self.db.connected_accounts.update_one(
                {"_id": account_id},
                {"$set": {"status": AccountStatus.EXPIRED}}
            )
            return None

        # Decrypt and return token
        try:
            return self.encryption.decrypt_token(account.encrypted_access_token)
        except Exception as e:
            logger.error(f"Failed to decrypt token for account {account_id}: {e}")
            return None

    async def refresh_token_if_needed(self, account_id: str) -> bool:
        """
        Refresh access token if it's close to expiry.

        Args:
            account_id: Connected account ID

        Returns:
            True if token was refreshed or is still valid
        """
        account_doc = await self.db.connected_accounts.find_one({"_id": account_id})
        if not account_doc:
            return False

        account = ConnectedAccount(**account_doc)

        # Check if refresh is needed (within 24 hours of expiry)
        time_until_expiry = account.token_expires_at - datetime.utcnow()
        if time_until_expiry > timedelta(hours=24):
            return True  # Still valid

        # Attempt platform-specific token refresh
        try:
            new_token, new_expiry = await self._refresh_platform_token(
                account.platform,
                account.refresh_token,
                account.encrypted_token
            )

            if new_token:
                # Update token in database
                encrypted_new_token = self.encryption_service.encrypt_token(new_token)
                await self.db.connected_accounts.update_one(
                    {"_id": account_id},
                    {
                        "$set": {
                            "encrypted_token": encrypted_new_token,
                            "token_expires_at": new_expiry,
                            "last_refreshed_at": datetime.utcnow()
                        }
                    }
                )
                logger.info(f"Successfully refreshed token for account {account_id}")
                return True
            else:
                logger.warning(f"Token refresh returned no new token for account {account_id}")
                return False

        except Exception as e:
            logger.error(f"Token refresh failed for account {account_id}: {e}")
            return False

    async def _refresh_platform_token(
        self, platform: str, refresh_token: Optional[str], encrypted_token: str
    ) -> Tuple[Optional[str], Optional[datetime]]:
        """
        Refresh OAuth token for a specific platform.

        Args:
            platform: Social media platform (facebook, linkedin, twitter, instagram)
            refresh_token: Encrypted refresh token (if platform supports it)
            encrypted_token: Current encrypted access token

        Returns:
            Tuple of (new_access_token, new_expiry_datetime) or (None, None) if refresh failed
        """
        if platform == SocialPlatform.FACEBOOK:
            return await self._refresh_facebook_token(encrypted_token)
        elif platform == SocialPlatform.LINKEDIN:
            return await self._refresh_linkedin_token(refresh_token)
        elif platform == SocialPlatform.TWITTER:
            # Twitter/X OAuth 2.0 with PKCE supports refresh tokens
            return await self._refresh_twitter_token(refresh_token)
        elif platform == SocialPlatform.INSTAGRAM:
            # Instagram uses Facebook's OAuth system (Meta Graph API)
            return await self._refresh_facebook_token(encrypted_token)
        else:
            logger.warning(f"Token refresh not implemented for platform: {platform}")
            return None, None

    async def _refresh_facebook_token(self, encrypted_token: str) -> Tuple[Optional[str], Optional[datetime]]:
        """
        Refresh Facebook/Instagram long-lived access token.

        Facebook tokens can be extended once per day to a new 60-day token.
        https://developers.facebook.com/docs/facebook-login/guides/access-tokens/get-long-lived
        """
        try:
            current_token = self.encryption_service.decrypt_token(encrypted_token)

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://graph.facebook.com/v18.0/oauth/access_token",
                    params={
                        "grant_type": "fb_exchange_token",
                        "client_id": os.getenv("FACEBOOK_APP_ID"),
                        "client_secret": os.getenv("FACEBOOK_APP_SECRET"),
                        "fb_exchange_token": current_token
                    },
                    timeout=10.0
                )

                if response.status_code == 200:
                    data = response.json()
                    new_token = data.get("access_token")
                    expires_in = data.get("expires_in", 5184000)  # Default 60 days
                    new_expiry = datetime.utcnow() + timedelta(seconds=expires_in)
                    return new_token, new_expiry
                else:
                    logger.error(f"Facebook token refresh failed: {response.status_code} - {response.text}")
                    return None, None

        except Exception as e:
            logger.error(f"Facebook token refresh error: {e}")
            return None, None

    async def _refresh_linkedin_token(self, encrypted_refresh_token: Optional[str]) -> Tuple[Optional[str], Optional[datetime]]:
        """
        Refresh LinkedIn access token using refresh token.

        LinkedIn OAuth 2.0 supports refresh tokens with 1-year validity.
        https://learn.microsoft.com/en-us/linkedin/shared/authentication/authentication
        """
        if not encrypted_refresh_token:
            logger.warning("LinkedIn refresh token not available")
            return None, None

        try:
            refresh_token = self.encryption_service.decrypt_token(encrypted_refresh_token)

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://www.linkedin.com/oauth/v2/accessToken",
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": refresh_token,
                        "client_id": os.getenv("LINKEDIN_CLIENT_ID"),
                        "client_secret": os.getenv("LINKEDIN_CLIENT_SECRET")
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=10.0
                )

                if response.status_code == 200:
                    data = response.json()
                    new_token = data.get("access_token")
                    expires_in = data.get("expires_in", 5184000)  # Default 60 days
                    new_expiry = datetime.utcnow() + timedelta(seconds=expires_in)
                    return new_token, new_expiry
                else:
                    logger.error(f"LinkedIn token refresh failed: {response.status_code} - {response.text}")
                    return None, None

        except Exception as e:
            logger.error(f"LinkedIn token refresh error: {e}")
            return None, None

    async def _refresh_twitter_token(self, encrypted_refresh_token: Optional[str]) -> Tuple[Optional[str], Optional[datetime]]:
        """
        Refresh Twitter/X access token using refresh token.

        Twitter OAuth 2.0 with PKCE supports refresh tokens.
        https://developer.twitter.com/en/docs/authentication/oauth-2-0/authorization-code
        """
        if not encrypted_refresh_token:
            logger.warning("Twitter refresh token not available")
            return None, None

        try:
            refresh_token = self.encryption_service.decrypt_token(encrypted_refresh_token)

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.twitter.com/2/oauth2/token",
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": refresh_token,
                        "client_id": os.getenv("TWITTER_CLIENT_ID")
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=10.0
                )

                if response.status_code == 200:
                    data = response.json()
                    new_token = data.get("access_token")
                    expires_in = data.get("expires_in", 7200)  # Default 2 hours
                    new_expiry = datetime.utcnow() + timedelta(seconds=expires_in)

                    # Update refresh token if a new one was provided
                    new_refresh_token = data.get("refresh_token")
                    if new_refresh_token:
                        logger.info("Twitter provided new refresh token")
                        # Note: Would need to update refresh_token in DB here

                    return new_token, new_expiry
                else:
                    logger.error(f"Twitter token refresh failed: {response.status_code} - {response.text}")
                    return None, None

        except Exception as e:
            logger.error(f"Twitter token refresh error: {e}")
            return None, None

    async def disconnect_account(self, account_id: str, user_id: str) -> bool:
        """
        Disconnect a social media account.

        Args:
            account_id: Connected account ID
            user_id: User requesting disconnection

        Returns:
            True if successfully disconnected
        """
        result = await self.db.connected_accounts.update_one(
            {"_id": ObjectId(account_id), "userId": ObjectId(user_id)},
            {"$set": {"status": "revoked", "lastVerifiedAt": datetime.utcnow()}}
        )

        if result.modified_count > 0:
            logger.info(f"Disconnected account {account_id} (user: {user_id})")
            return True

        return False


# Singleton instance
_oauth_service: Optional[OAuthService] = None


def get_oauth_service(db: AsyncIOMotorDatabase) -> OAuthService:
    """Get or create OAuth service singleton."""
    global _oauth_service

    if _oauth_service is None:
        encryption_key = os.getenv("SOCIAL_TOKEN_ENCRYPTION_KEY")
        if not encryption_key:
            raise ValueError("SOCIAL_TOKEN_ENCRYPTION_KEY environment variable is required")

        _oauth_service = OAuthService(db, encryption_key)

    return _oauth_service
