# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""OAuth 2.0 user authentication service with PKCE support.

This service handles OAuth authentication for USER LOGIN (Google, GitHub, Microsoft),
NOT for social media publishing (which is handled by oauth_service.py).
"""
import hashlib
import base64
import secrets
import httpx
import os
from typing import Optional, Dict, Any
from urllib.parse import urlencode

from app.core.config import settings
from app.schemas.oauth import OAuthProvider


class AuthOAuthService:
    """OAuth 2.0 service for user authentication with PKCE support."""

    def __init__(self, provider: OAuthProvider):
        self.provider = provider
        self.client_id = self._get_client_id()
        self.client_secret = self._get_client_secret()
        self.redirect_uri = self._get_redirect_uri()
        self.authorization_url = self._get_authorization_url()
        self.token_url = self._get_token_url()
        self.user_info_url = self._get_user_info_url()
        self.scopes = self._get_scopes()

    def _get_client_id(self) -> str:
        """Get OAuth client ID from settings."""
        if self.provider == OAuthProvider.GOOGLE:
            return settings.GOOGLE_AUTH_CLIENT_ID
        elif self.provider == OAuthProvider.GITHUB:
            return settings.GITHUB_AUTH_CLIENT_ID
        elif self.provider == OAuthProvider.MICROSOFT:
            return settings.MICROSOFT_AUTH_CLIENT_ID
        raise ValueError(f"Unsupported provider: {self.provider}")

    def _get_client_secret(self) -> str:
        """Get OAuth client secret from settings."""
        if self.provider == OAuthProvider.GOOGLE:
            return settings.GOOGLE_AUTH_CLIENT_SECRET
        elif self.provider == OAuthProvider.GITHUB:
            return settings.GITHUB_AUTH_CLIENT_SECRET
        elif self.provider == OAuthProvider.MICROSOFT:
            return settings.MICROSOFT_AUTH_CLIENT_SECRET
        raise ValueError(f"Unsupported provider: {self.provider}")

    def _get_redirect_uri(self) -> str:
        """Get OAuth redirect URI from settings."""
        base_url = settings.FRONTEND_URL or "http://localhost:3000"
        return f"{base_url}/auth/{self.provider.value}/callback"

    def _get_authorization_url(self) -> str:
        """Get provider's authorization endpoint."""
        if self.provider == OAuthProvider.GOOGLE:
            return "https://accounts.google.com/o/oauth2/v2/auth"
        elif self.provider == OAuthProvider.GITHUB:
            return "https://github.com/login/oauth/authorize"
        elif self.provider == OAuthProvider.MICROSOFT:
            return "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
        raise ValueError(f"Unsupported provider: {self.provider}")

    def _get_token_url(self) -> str:
        """Get provider's token endpoint."""
        if self.provider == OAuthProvider.GOOGLE:
            return "https://oauth2.googleapis.com/token"
        elif self.provider == OAuthProvider.GITHUB:
            return "https://github.com/login/oauth/access_token"
        elif self.provider == OAuthProvider.MICROSOFT:
            return "https://login.microsoftonline.com/common/oauth2/v2.0/token"
        raise ValueError(f"Unsupported provider: {self.provider}")

    def _get_user_info_url(self) -> str:
        """Get provider's user info endpoint."""
        if self.provider == OAuthProvider.GOOGLE:
            return "https://www.googleapis.com/oauth2/v2/userinfo"
        elif self.provider == OAuthProvider.GITHUB:
            return "https://api.github.com/user"
        elif self.provider == OAuthProvider.MICROSOFT:
            return "https://graph.microsoft.com/v1.0/me"
        raise ValueError(f"Unsupported provider: {self.provider}")

    def _get_scopes(self) -> list[str]:
        """Get required OAuth scopes."""
        if self.provider == OAuthProvider.GOOGLE:
            return ["openid", "email", "profile"]
        elif self.provider == OAuthProvider.GITHUB:
            return ["user:email", "read:user"]
        elif self.provider == OAuthProvider.MICROSOFT:
            return ["openid", "email", "profile"]
        return []

    @staticmethod
    def generate_state_token() -> str:
        """Generate a cryptographically secure state token for CSRF protection."""
        return secrets.token_urlsafe(32)

    @staticmethod
    def generate_pkce_pair() -> tuple[str, str]:
        """
        Generate PKCE code verifier and code challenge.

        Returns:
            tuple: (code_verifier, code_challenge)
        """
        # Generate code_verifier: 43-128 character random string
        code_verifier = secrets.token_urlsafe(96)  # Generates ~128 chars

        # Generate code_challenge: BASE64URL(SHA256(code_verifier))
        code_challenge_bytes = hashlib.sha256(code_verifier.encode('utf-8')).digest()
        code_challenge = base64.urlsafe_b64encode(code_challenge_bytes).decode('utf-8').rstrip('=')

        return code_verifier, code_challenge

    def get_authorization_url(
        self,
        state: str,
        code_challenge: str,
        prompt: str = "select_account"
    ) -> str:
        """
        Build the OAuth authorization URL with PKCE.

        Args:
            state: CSRF protection token
            code_challenge: PKCE code challenge
            prompt: OAuth prompt parameter (select_account, consent, none)

        Returns:
            str: Complete authorization URL to redirect user to
        """
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.scopes),
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256"
        }

        # Add provider-specific parameters
        if self.provider == OAuthProvider.GOOGLE:
            params["access_type"] = "offline"  # Request refresh token
            params["prompt"] = prompt  # Allow account selection
        elif self.provider == OAuthProvider.GITHUB:
            params["allow_signup"] = "true"  # Allow new user signups

        return f"{self.authorization_url}?{urlencode(params)}"

    async def exchange_code_for_token(
        self,
        code: str,
        code_verifier: str
    ) -> Dict[str, Any]:
        """
        Exchange authorization code for access token using PKCE.

        Args:
            code: Authorization code from OAuth provider
            code_verifier: PKCE code verifier

        Returns:
            dict: Token response with access_token, refresh_token, etc.

        Raises:
            httpx.HTTPStatusError: If token exchange fails
        """
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "code_verifier": code_verifier,
            "grant_type": "authorization_code",
            "redirect_uri": self.redirect_uri
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.token_url,
                data=data,
                headers={"Accept": "application/json"}
            )
            response.raise_for_status()
            return response.json()

    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Fetch user profile information from OAuth provider.

        Args:
            access_token: OAuth access token

        Returns:
            dict: Normalized user profile data
        """
        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient() as client:
            # Fetch primary user info
            response = await client.get(self.user_info_url, headers=headers)
            response.raise_for_status()
            user_data = response.json()

            # GitHub: Fetch email separately if not in profile
            if self.provider == OAuthProvider.GITHUB and not user_data.get("email"):
                email_response = await client.get(
                    "https://api.github.com/user/emails",
                    headers=headers
                )
                email_response.raise_for_status()
                emails = email_response.json()
                # Get primary verified email
                primary_email = next(
                    (e["email"] for e in emails if e["primary"] and e["verified"]),
                    None
                )
                if primary_email:
                    user_data["email"] = primary_email

            # Normalize user data across providers
            return self._normalize_user_data(user_data)

    def _normalize_user_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize user data from different providers to a consistent format.

        Returns:
            dict: {
                "provider_id": str,
                "email": str,
                "first_name": str,
                "last_name": str,
                "username": str (optional),
                "avatar_url": str (optional)
            }
        """
        if self.provider == OAuthProvider.GOOGLE:
            return {
                "provider_id": raw_data.get("id"),
                "email": raw_data.get("email"),
                "first_name": raw_data.get("given_name", ""),
                "last_name": raw_data.get("family_name", ""),
                "username": None,
                "avatar_url": raw_data.get("picture")
            }
        elif self.provider == OAuthProvider.GITHUB:
            name_parts = raw_data.get("name", "").split(maxsplit=1) if raw_data.get("name") else ["", ""]
            return {
                "provider_id": str(raw_data.get("id")),
                "email": raw_data.get("email"),
                "first_name": name_parts[0] if len(name_parts) > 0 else "",
                "last_name": name_parts[1] if len(name_parts) > 1 else "",
                "username": raw_data.get("login"),
                "avatar_url": raw_data.get("avatar_url")
            }
        elif self.provider == OAuthProvider.MICROSOFT:
            return {
                "provider_id": raw_data.get("id"),
                "email": raw_data.get("mail") or raw_data.get("userPrincipalName"),
                "first_name": raw_data.get("givenName", ""),
                "last_name": raw_data.get("surname", ""),
                "username": None,
                "avatar_url": None  # Microsoft Graph doesn't include photo URL by default
            }

        return raw_data


def get_auth_oauth_service(provider: OAuthProvider) -> AuthOAuthService:
    """Factory function to get OAuth service for a provider."""
    return AuthOAuthService(provider)
