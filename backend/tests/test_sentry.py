# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Integration tests for Sentry error tracking and observability."""
import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi import Request
from starlette.middleware.base import RequestResponseEndpoint

from app.core.sentry import (
    init_sentry,
    set_user_context,
    clear_user_context,
    capture_message,
    capture_exception,
    filter_sensitive_data,
)
from app.middleware.sentry_context import SentryContextMiddleware
from app.core.config import settings


pytestmark = pytest.mark.unit


class TestSentryInitialization:
    """Test Sentry SDK initialization."""

    def test_init_without_dsn(self):
        """Test Sentry skips initialization when DSN is not configured."""
        with patch("app.core.sentry.settings") as mock_settings:
            mock_settings.SENTRY_DSN = ""
            
            with patch("app.core.sentry.sentry_sdk") as mock_sentry:
                init_sentry()
                
                # Should NOT call sentry_sdk.init
                mock_sentry.init.assert_not_called()

    def test_init_with_dsn(self):
        """Test Sentry initializes correctly with DSN."""
        with patch("app.core.sentry.settings") as mock_settings:
            mock_settings.SENTRY_DSN = "https://test@sentry.io/123"
            mock_settings.SENTRY_ENVIRONMENT = "testing"
            mock_settings.ENVIRONMENT = "development"
            mock_settings.SENTRY_TRACES_SAMPLE_RATE = 0.1
            mock_settings.SENTRY_PROFILES_SAMPLE_RATE = 0.1
            
            with patch("app.core.sentry.sentry_sdk") as mock_sentry:
                init_sentry()
                
                # Should call sentry_sdk.init with correct parameters
                mock_sentry.init.assert_called_once()
                call_args = mock_sentry.init.call_args[1]
                
                assert call_args["dsn"] == "https://test@sentry.io/123"
                assert call_args["environment"] == "testing"
                assert call_args["traces_sample_rate"] == 0.1
                assert call_args["profiles_sample_rate"] == 0.1
                assert call_args["send_default_pii"] is False
                assert call_args["attach_stacktrace"] is True
                assert len(call_args["integrations"]) == 4  # FastAPI, Celery, Redis, Logging


class TestUserContext:
    """Test user context management."""

    @patch("app.core.sentry.sentry_sdk")
    def test_set_user_context_development(self, mock_sentry):
        """Test user context includes full email in development."""
        with patch("app.core.sentry.settings") as mock_settings:
            mock_settings.ENVIRONMENT = "development"
            
            set_user_context(
                user_id="user123",
                email="test@example.com",
                plan_type="pro"
            )
            
            mock_sentry.set_user.assert_called_once_with({
                "id": "user123",
                "email": "test@example.com",
                "plan": "pro",
            })

    @patch("app.core.sentry.sentry_sdk")
    def test_set_user_context_production(self, mock_sentry):
        """Test user context redacts email in production."""
        with patch("app.core.sentry.settings") as mock_settings:
            mock_settings.ENVIRONMENT = "production"
            
            set_user_context(
                user_id="user123",
                email="test@example.com",
                plan_type="pro"
            )
            
            mock_sentry.set_user.assert_called_once()
            call_args = mock_sentry.set_user.call_args[0][0]
            
            assert call_args["id"] == "user123"
            assert call_args["email"] == "te***@example.com"
            assert call_args["plan"] == "pro"

    @patch("app.core.sentry.sentry_sdk")
    def test_clear_user_context(self, mock_sentry):
        """Test clearing user context."""
        clear_user_context()
        
        mock_sentry.set_user.assert_called_once_with(None)


class TestSensitiveDataFiltering:
    """Test sensitive data filtering in Sentry events."""

    def test_filter_password_in_request_data(self):
        """Test passwords are redacted from request data."""
        event = {
            "request": {
                "data": {
                    "username": "test",
                    "password": "super_secret",
                    "email": "test@example.com"
                }
            }
        }
        
        filtered = filter_sensitive_data(event, {})
        
        assert filtered["request"]["data"]["password"] == "[REDACTED]"
        assert filtered["request"]["data"]["username"] == "test"
        assert filtered["request"]["data"]["email"] == "test@example.com"

    def test_filter_token_in_headers(self):
        """Test tokens are redacted from headers."""
        event = {
            "request": {
                "headers": {
                    "Authorization": "Bearer secret_token_12345",
                    "Content-Type": "application/json"
                }
            }
        }
        
        filtered = filter_sensitive_data(event, {})
        
        assert filtered["request"]["headers"]["Authorization"] == "[REDACTED]"
        assert filtered["request"]["headers"]["Content-Type"] == "application/json"

    def test_filter_api_key_in_query_string(self):
        """Test API keys are redacted from query strings."""
        event = {
            "request": {
                "query_string": "api_key=secret123&limit=10"
            }
        }
        
        filtered = filter_sensitive_data(event, {})
        
        assert "secret123" not in filtered["request"]["query_string"]
        assert "limit=10" in filtered["request"]["query_string"]

    def test_filter_nested_sensitive_data(self):
        """Test sensitive data in nested structures."""
        event = {
            "extra": {
                "user_data": {
                    "profile": {
                        "password": "nested_secret",
                        "name": "John"
                    }
                }
            }
        }
        
        filtered = filter_sensitive_data(event, {})
        
        assert filtered["extra"]["user_data"]["profile"]["password"] == "[REDACTED]"
        assert filtered["extra"]["user_data"]["profile"]["name"] == "John"


class TestSentryMiddleware:
    """Test Sentry context middleware."""

    @pytest.mark.asyncio
    async def test_middleware_attaches_user_context(self):
        """Test middleware extracts JWT and attaches user context."""
        # Create mock request with Authorization header
        request = Mock(spec=Request)
        request.headers = {"Authorization": "Bearer fake_token"}
        
        # Mock decode_token to return user payload
        with patch("app.middleware.sentry_context.decode_token") as mock_decode:
            mock_decode.return_value = {
                "sub": "user123",
                "email": "test@example.com",
                "plan": "pro"
            }
            
            with patch("app.middleware.sentry_context.set_user_context") as mock_set_user:
                with patch("app.middleware.sentry_context.clear_user_context") as mock_clear:
                    # Create middleware
                    app = MagicMock()
                    middleware = SentryContextMiddleware(app)
                    
                    # Mock call_next to return response
                    async def mock_call_next(req):
                        return Mock(status_code=200)
                    
                    # Execute middleware
                    await middleware.dispatch(request, mock_call_next)
                    
                    # Verify user context was set
                    mock_set_user.assert_called_once_with(
                        user_id="user123",
                        email="test@example.com",
                        plan_type="pro"
                    )
                    
                    # Verify context was cleared after request
                    mock_clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_middleware_skips_without_token(self):
        """Test middleware doesn't set context for unauthenticated requests."""
        # Create mock request without Authorization header
        request = Mock(spec=Request)
        request.headers = {}
        
        with patch("app.middleware.sentry_context.set_user_context") as mock_set_user:
            with patch("app.middleware.sentry_context.clear_user_context") as mock_clear:
                # Create middleware
                app = MagicMock()
                middleware = SentryContextMiddleware(app)
                
                # Mock call_next to return response
                async def mock_call_next(req):
                    return Mock(status_code=200)
                
                # Execute middleware
                await middleware.dispatch(request, mock_call_next)
                
                # Verify user context was NOT set
                mock_set_user.assert_not_called()
                
                # Context should still be cleared (defensive)
                mock_clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_middleware_handles_invalid_token(self):
        """Test middleware handles invalid JWT tokens gracefully."""
        # Create mock request with invalid token
        request = Mock(spec=Request)
        request.headers = {"Authorization": "Bearer invalid_token"}
        
        # Mock decode_token to return None (invalid token)
        with patch("app.middleware.sentry_context.decode_token") as mock_decode:
            mock_decode.return_value = None
            
            with patch("app.middleware.sentry_context.set_user_context") as mock_set_user:
                with patch("app.middleware.sentry_context.clear_user_context") as mock_clear:
                    # Create middleware
                    app = MagicMock()
                    middleware = SentryContextMiddleware(app)
                    
                    # Mock call_next to return response
                    async def mock_call_next(req):
                        return Mock(status_code=200)
                    
                    # Execute middleware
                    await middleware.dispatch(request, mock_call_next)
                    
                    # Verify user context was NOT set
                    mock_set_user.assert_not_called()
                    
                    # Context should still be cleared
                    mock_clear.assert_called_once()


class TestManualCapture:
    """Test manual event capture functions."""

    @patch("app.core.sentry.sentry_sdk")
    def test_capture_message(self, mock_sentry):
        """Test manual message capture."""
        capture_message("Test message", level="info")
        
        mock_sentry.capture_message.assert_called_once_with(
            "Test message",
            level="info",
            extras={}
        )

    @patch("app.core.sentry.sentry_sdk")
    def test_capture_exception(self, mock_sentry):
        """Test manual exception capture."""
        try:
            raise ValueError("Test error")
        except ValueError as e:
            capture_exception(e)
        
        mock_sentry.capture_exception.assert_called_once()


class TestEndToEnd:
    """End-to-end integration tests."""

    @pytest.mark.asyncio
    async def test_error_captured_with_user_context(self):
        """Test that errors include user context when authenticated."""
        # This would be a full integration test with real FastAPI app
        # For now, we verify the components work together
        
        with patch("app.core.sentry.sentry_sdk") as mock_sentry:
            # Set user context
            set_user_context(
                user_id="user123",
                email="test@example.com",
                plan_type="pro"
            )
            
            # Capture an exception
            try:
                raise RuntimeError("Test error with user context")
            except RuntimeError as e:
                capture_exception(e)
            
            # Verify both calls were made
            mock_sentry.set_user.assert_called_once()
            mock_sentry.capture_exception.assert_called_once()
