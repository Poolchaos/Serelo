"""
Tests for CAPTCHA fail-open behavior in monitor-only mode.

Tests cover:
1. hCaptcha API timeout in monitor mode (should allow)
2. DNS resolution failure in monitor mode (should allow)
3. Invalid response format in monitor mode (should allow)
4. Monitor-only mode logging behavior

Copyright (c) 2024 Serelo. All rights reserved.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from app.services.captcha_service import CaptchaService


class TestCaptchaFailOpenMonitorMode:
    """Tests for CAPTCHA fail-open behavior in monitor-only mode."""

    @pytest.fixture
    def captcha_service_monitor_mode(self):
        """CaptchaService configured in monitor-only mode."""
        with patch.dict("os.environ", {
            "RECAPTCHA_SECRET_KEY": "sk_test_secret123",
            "TANDS_CAPTCHA_ENABLED": "true",
            "TANDS_CAPTCHA_MONITOR_ONLY": "true",  # Key setting for fail-open
            "RECAPTCHA_SCORE_THRESHOLD": "0.5"
        }):
            return CaptchaService()

    @pytest.mark.asyncio
    async def test_timeout_in_monitor_mode_allows_request(self, captcha_service_monitor_mode):
        """
        Test hCaptcha API timeout in monitor mode allows user (fail-open).

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=true
        - hCaptcha API times out (10s timeout)
        - Result: success=True (user allowed)
        - Logs warning about timeout
        - Audit log created with timeout error
        """
        with patch("httpx.AsyncClient.post") as mock_post:
            # Simulate timeout from hCaptcha API
            mock_post.side_effect = httpx.TimeoutException("Request timeout after 10s")

            result = await captcha_service_monitor_mode.verify_captcha(
                token="timeout_test_token",
                user_ip="203.0.113.100",
                user_id="test_user_123"
            )

            # Monitor mode should allow (fail-open) on timeout
            assert result.success is True, "Monitor mode should allow requests on timeout"

    @pytest.mark.asyncio
    async def test_dns_failure_in_monitor_mode_allows_request(self, captcha_service_monitor_mode):
        """
        Test DNS resolution failure in monitor mode allows user (fail-open).

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=true
        - DNS resolution fails for hCaptcha API
        - Result: success=True (user allowed)
        - Logs warning about DNS failure
        """
        with patch("httpx.AsyncClient.post") as mock_post:
            # Simulate DNS failure (httpx.ConnectError for connection issues)
            mock_post.side_effect = httpx.ConnectError("Failed to resolve DNS for hcaptcha.com")

            result = await captcha_service_monitor_mode.verify_captcha(
                token="dns_fail_token",
                user_ip="198.51.100.50"
            )

            # Monitor mode should allow (fail-open) on DNS failure
            assert result.success is True, "Monitor mode should allow requests on DNS failure"

    @pytest.mark.asyncio
    async def test_invalid_response_format_in_monitor_mode_allows_request(self, captcha_service_monitor_mode):
        """
        Test invalid hCaptcha response format in monitor mode allows user.

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=true
        - hCaptcha API returns malformed JSON
        - Result: success=True (user allowed)
        - Logs warning about invalid response
        """
        with patch("httpx.AsyncClient.post") as mock_post:
            # Simulate invalid JSON response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.raise_for_status = MagicMock()
            mock_response.json = MagicMock(side_effect=ValueError("Invalid JSON"))
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await captcha_service_monitor_mode.verify_captcha(
                token="invalid_json_token",
                user_ip="192.168.1.100"
            )

            # Monitor mode should allow (fail-open) on invalid response
            assert result.success is True, "Monitor mode should allow requests on invalid response format"

    @pytest.mark.asyncio
    async def test_monitor_mode_logs_failures_but_allows(self, captcha_service_monitor_mode, caplog):
        """
        Test monitor-only mode logs failures but still allows requests.

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=true
        - hCaptcha verification fails (low score or error)
        - Result: success=True (user allowed)
        - Logs contain "[MONITOR-ONLY]" prefix
        - Logs indicate "would block" but allowing
        """
        import logging
        caplog.set_level(logging.WARNING)

        with patch("httpx.AsyncClient.post") as mock_post:
            # Simulate API error (500)
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            mock_response.raise_for_status = MagicMock(side_effect=httpx.HTTPStatusError(
                "500 Error",
                request=MagicMock(),
                response=mock_response
            ))
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await captcha_service_monitor_mode.verify_captcha(
                token="api_error_token",
                user_ip="10.0.0.1"
            )

            # Monitor mode should allow
            assert result.success is True

            # Check for monitor-only log messages
            log_messages = [record.message for record in caplog.records]
            # Should contain monitor-only warnings
            assert any("[MONITOR-ONLY]" in msg or "monitor" in msg.lower() for msg in log_messages), \
                "Logs should indicate monitor-only mode behavior"


class TestCaptchaFailClosedEnforcementMode:
    """Tests for CAPTCHA enforcement mode (fail-closed) behavior."""

    @pytest.fixture
    def captcha_service_enforcement_mode(self):
        """CaptchaService configured in enforcement mode (fail-closed)."""
        with patch.dict("os.environ", {
            "RECAPTCHA_SECRET_KEY": "sk_test_secret123",
            "TANDS_CAPTCHA_ENABLED": "true",
            "TANDS_CAPTCHA_MONITOR_ONLY": "false",  # Enforcement mode
            "RECAPTCHA_SCORE_THRESHOLD": "0.5"
        }):
            return CaptchaService()

    @pytest.mark.asyncio
    async def test_timeout_in_enforcement_mode_blocks_request(self, captcha_service_enforcement_mode):
        """
        Test hCaptcha API timeout in enforcement mode blocks user (fail-closed).

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=false (enforcement mode)
        - hCaptcha API times out
        - Result: success=False (user blocked)
        - Error code: "timeout-or-duplicate"
        """
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.side_effect = httpx.TimeoutException("Request timeout")

            result = await captcha_service_enforcement_mode.verify_captcha(
                token="timeout_token",
                user_ip="203.0.113.200"
            )

            # Enforcement mode should block (fail-closed) on timeout
            assert result.success is False, "Enforcement mode should block requests on timeout"
            assert result.error_codes is not None
            assert "timeout" in result.error_codes[0].lower()

    @pytest.mark.asyncio
    async def test_dns_failure_in_enforcement_mode_blocks_request(self, captcha_service_enforcement_mode):
        """
        Test DNS failure in enforcement mode blocks user (fail-closed).

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=false
        - DNS resolution fails
        - Result: success=False (user blocked)
        """
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.side_effect = httpx.ConnectError("DNS resolution failed")

            result = await captcha_service_enforcement_mode.verify_captcha(
                token="dns_fail_token",
                user_ip="198.51.100.100"
            )

            # Enforcement mode should block
            assert result.success is False, "Enforcement mode should block requests on DNS failure"

    @pytest.mark.asyncio
    async def test_invalid_response_in_enforcement_mode_blocks_request(self, captcha_service_enforcement_mode):
        """
        Test invalid response in enforcement mode blocks user (fail-closed).

        Requirements:
        - TANDS_CAPTCHA_MONITOR_ONLY=false
        - Invalid JSON response from API
        - Result: success=False (user blocked)
        """
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.raise_for_status = MagicMock()
            mock_response.json = MagicMock(side_effect=ValueError("Malformed JSON"))
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await captcha_service_enforcement_mode.verify_captcha(
                token="invalid_json_token",
                user_ip="192.168.2.100"
            )

            # Enforcement mode should block
            assert result.success is False, "Enforcement mode should block requests on invalid response"
