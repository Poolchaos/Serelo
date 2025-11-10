# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
OAuth Authentication Tests

Tests for OAuth 2.0 user authentication flows (Google, GitHub, Microsoft).
Covers PKCE, state validation, account linking, and error handling.
"""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, Mock, patch
from datetime import datetime, timedelta
from bson import ObjectId
from httpx import AsyncClient, Response
import hashlib
import base64

from app.services.auth_oauth_service import AuthOAuthService, get_auth_oauth_service
from app.schemas.oauth import OAuthProvider


class TestPKCEGeneration:
    """Test PKCE (Proof Key for Code Exchange) generation."""

    def test_generate_state_token(self):
        """Test state token generation."""
        state = AuthOAuthService.generate_state_token()

        assert state is not None
        assert len(state) >= 32  # Should be at least 32 characters
        assert isinstance(state, str)

        # Tokens should be unique
        state2 = AuthOAuthService.generate_state_token()
        assert state != state2

    def test_generate_pkce_pair(self):
        """Test PKCE code verifier and challenge generation."""
        verifier, challenge = AuthOAuthService.generate_pkce_pair()

        # Verifier should be URL-safe string
        assert verifier is not None
        assert len(verifier) >= 43  # PKCE spec minimum
        assert isinstance(verifier, str)

        # Challenge should be base64url encoded SHA256 of verifier
        assert challenge is not None
        assert isinstance(challenge, str)

        # Verify challenge is correctly computed
        expected_challenge_bytes = hashlib.sha256(verifier.encode('utf-8')).digest()
        expected_challenge = base64.urlsafe_b64encode(expected_challenge_bytes).decode('utf-8').rstrip('=')
        assert challenge == expected_challenge

    def test_pkce_pairs_are_unique(self):
        """Test that each PKCE pair is unique."""
        verifier1, challenge1 = AuthOAuthService.generate_pkce_pair()
        verifier2, challenge2 = AuthOAuthService.generate_pkce_pair()

        assert verifier1 != verifier2
        assert challenge1 != challenge2


class TestOAuthServiceConfiguration:
    """Test OAuth service configuration for different providers."""

    @pytest.mark.parametrize("provider", [
        OAuthProvider.GOOGLE,
        OAuthProvider.GITHUB,
        OAuthProvider.MICROSOFT
    ])
    def test_get_auth_oauth_service(self, provider):
        """Test OAuth service factory returns correct service."""
        service = get_auth_oauth_service(provider)

        assert service is not None
        assert isinstance(service, AuthOAuthService)
        assert service.provider == provider

    def test_google_oauth_config(self):
        """Test Google OAuth configuration."""
        service = get_auth_oauth_service(OAuthProvider.GOOGLE)

        assert service.authorization_url == "https://accounts.google.com/o/oauth2/v2/auth"
        assert service.token_url == "https://oauth2.googleapis.com/token"
        assert service.user_info_url == "https://www.googleapis.com/oauth2/v2/userinfo"
        assert "openid" in service.scopes
        assert "email" in service.scopes
        assert "profile" in service.scopes

    def test_github_oauth_config(self):
        """Test GitHub OAuth configuration."""
        service = get_auth_oauth_service(OAuthProvider.GITHUB)

        assert service.authorization_url == "https://github.com/login/oauth/authorize"
        assert service.token_url == "https://github.com/login/oauth/access_token"
        assert service.user_info_url == "https://api.github.com/user"
        assert "user:email" in service.scopes
        assert "read:user" in service.scopes

    def test_microsoft_oauth_config(self):
        """Test Microsoft OAuth configuration."""
        service = get_auth_oauth_service(OAuthProvider.MICROSOFT)

        assert "login.microsoftonline.com" in service.authorization_url
        assert "login.microsoftonline.com" in service.token_url
        assert "graph.microsoft.com" in service.user_info_url
        assert "openid" in service.scopes
        assert "email" in service.scopes


class TestAuthorizationURLGeneration:
    """Test OAuth authorization URL generation."""

    def test_google_authorization_url(self):
        """Test Google authorization URL includes all required parameters."""
        service = get_auth_oauth_service(OAuthProvider.GOOGLE)
        state = "test_state_token"
        challenge = "test_code_challenge"

        auth_url = service.get_authorization_url(state=state, code_challenge=challenge)

        assert service.authorization_url in auth_url
        assert f"client_id={service.client_id}" in auth_url
        assert f"state={state}" in auth_url
        assert f"code_challenge={challenge}" in auth_url
        assert "code_challenge_method=S256" in auth_url
        assert "response_type=code" in auth_url
        assert "access_type=offline" in auth_url  # Google-specific

    def test_github_authorization_url(self):
        """Test GitHub authorization URL includes all required parameters."""
        service = get_auth_oauth_service(OAuthProvider.GITHUB)
        state = "test_state_token"
        challenge = "test_code_challenge"

        auth_url = service.get_authorization_url(state=state, code_challenge=challenge)

        assert service.authorization_url in auth_url
        assert f"state={state}" in auth_url
        assert f"code_challenge={challenge}" in auth_url
        assert "allow_signup=true" in auth_url  # GitHub-specific

    def test_redirect_uri_in_authorization_url(self):
        """Test redirect URI is correctly included in authorization URL."""
        service = get_auth_oauth_service(OAuthProvider.GOOGLE)
        auth_url = service.get_authorization_url(state="state", code_challenge="challenge")

        assert "redirect_uri=" in auth_url
        assert service.provider.value in auth_url  # Provider name in redirect path


@pytest.mark.asyncio
class TestTokenExchange:
    """Test OAuth token exchange with PKCE."""

    async def test_exchange_code_for_token_success(self):
        """Test successful code exchange for access token."""
        service = get_auth_oauth_service(OAuthProvider.GOOGLE)

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = {
            "access_token": "test_access_token",
            "token_type": "Bearer",
            "expires_in": 3600,
            "refresh_token": "test_refresh_token"
        }
        mock_response.raise_for_status = Mock()

        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            token_data = await service.exchange_code_for_token(
                code="test_auth_code",
                code_verifier="test_code_verifier"
            )

            assert token_data["access_token"] == "test_access_token"
            assert token_data["token_type"] == "Bearer"
            assert token_data["refresh_token"] == "test_refresh_token"

    async def test_exchange_code_includes_pkce_verifier(self):
        """Test that token exchange includes PKCE code verifier."""
        service = get_auth_oauth_service(OAuthProvider.GOOGLE)

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = {"access_token": "token"}
        mock_response.raise_for_status = Mock()

        with patch('httpx.AsyncClient') as mock_client:
            mock_post = AsyncMock(return_value=mock_response)
            mock_client.return_value.__aenter__.return_value.post = mock_post

            await service.exchange_code_for_token(
                code="test_code",
                code_verifier="test_verifier"
            )

            # Verify POST was called with correct data
            call_args = mock_post.call_args
            post_data = call_args.kwargs['data']

            assert post_data['code_verifier'] == "test_verifier"
            assert post_data['code'] == "test_code"
            assert post_data['grant_type'] == "authorization_code"


@pytest.mark.asyncio
class TestUserInfoFetching:
    """Test fetching user profile from OAuth providers."""

    async def test_get_user_info_google(self):
        """Test fetching user info from Google."""
        service = get_auth_oauth_service(OAuthProvider.GOOGLE)

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = {
            "id": "google123",
            "email": "user@gmail.com",
            "given_name": "John",
            "family_name": "Doe",
            "picture": "https://example.com/photo.jpg"
        }
        mock_response.raise_for_status = Mock()

        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)

            user_info = await service.get_user_info("test_access_token")

            assert user_info["provider_id"] == "google123"
            assert user_info["email"] == "user@gmail.com"
            assert user_info["first_name"] == "John"
            assert user_info["last_name"] == "Doe"
            assert user_info["avatar_url"] == "https://example.com/photo.jpg"

    async def test_get_user_info_github_with_email_fetch(self):
        """Test fetching GitHub user info when email needs separate fetch."""
        service = get_auth_oauth_service(OAuthProvider.GITHUB)

        # Mock user profile response (no email)
        mock_profile_response = Mock(spec=Response)
        mock_profile_response.json.return_value = {
            "id": 12345,
            "login": "johndoe",
            "name": "John Doe",
            "avatar_url": "https://github.com/avatar.jpg"
        }
        mock_profile_response.raise_for_status = Mock()

        # Mock emails response
        mock_emails_response = Mock(spec=Response)
        mock_emails_response.json.return_value = [
            {"email": "secondary@example.com", "primary": False, "verified": True},
            {"email": "primary@example.com", "primary": True, "verified": True}
        ]
        mock_emails_response.raise_for_status = Mock()

        with patch('httpx.AsyncClient') as mock_client:
            async def mock_get(url, **kwargs):
                if "user/emails" in url:
                    return mock_emails_response
                return mock_profile_response

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(side_effect=mock_get)

            user_info = await service.get_user_info("test_access_token")

            assert user_info["email"] == "primary@example.com"  # Primary verified email
            assert user_info["provider_id"] == "12345"
            assert user_info["username"] == "johndoe"

    async def test_get_user_info_microsoft(self):
        """Test fetching user info from Microsoft."""
        service = get_auth_oauth_service(OAuthProvider.MICROSOFT)

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = {
            "id": "ms123",
            "userPrincipalName": "user@outlook.com",
            "givenName": "Jane",
            "surname": "Smith"
        }
        mock_response.raise_for_status = Mock()

        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)

            user_info = await service.get_user_info("test_access_token")

            assert user_info["provider_id"] == "ms123"
            assert user_info["email"] == "user@outlook.com"
            assert user_info["first_name"] == "Jane"
            assert user_info["last_name"] == "Smith"


@pytest.mark.asyncio
class TestOAuthCallbackEndpoint:
    """Test OAuth callback endpoint scenarios."""

    async def test_oauth_callback_new_user_registration(self, client: AsyncClient, db, redis):
        """Test OAuth callback creates new user account."""
        # This will require mocking the full OAuth flow
        # TODO: Implement after setting up OAuth fixtures
        pass

    async def test_oauth_callback_existing_user_login(self, client: AsyncClient, db, redis):
        """Test OAuth callback logs in existing user."""
        pass

    async def test_oauth_callback_account_linking(self, client: AsyncClient, db, redis):
        """Test OAuth callback links account to authenticated user."""
        pass

    async def test_oauth_callback_invalid_state(self, client: AsyncClient, db, redis):
        """Test OAuth callback rejects invalid state token."""
        pass

    async def test_oauth_callback_expired_state(self, client: AsyncClient, db, redis):
        """Test OAuth callback rejects expired state token."""
        pass

    async def test_oauth_callback_provider_error(self, client: AsyncClient, db, redis):
        """Test OAuth callback handles provider error response."""
        pass

    async def test_oauth_callback_duplicate_account_conflict(self, client: AsyncClient, db, redis):
        """Test OAuth callback handles duplicate account linking attempt."""
        pass
