# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for currency detection and conversion service."""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.services.currency_service import currency_service


def create_mock_http_response(json_data, status_code=200):
    """Helper to create a mock HTTP response."""
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.json.return_value = json_data
    mock_response.raise_for_status = MagicMock()
    return mock_response


def create_mock_async_client(response):
    """Helper to create a mock AsyncClient."""
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = AsyncMock()
    mock_client.get.return_value = response
    return mock_client


class TestCurrencyDetection:
    """Tests for IP-based currency detection."""

    @pytest.mark.asyncio
    async def test_detect_usd_from_us_ip(self):
        """Test USD detection from US IP address."""
        response = create_mock_http_response({
            "status": "success",
            "countryCode": "US",
            "country": "United States"
        })

        with patch('httpx.AsyncClient', return_value=create_mock_async_client(response)):
            currency = await currency_service.detect_currency_from_ip("8.8.8.8")
            assert currency == "USD"

    @pytest.mark.asyncio
    async def test_detect_zar_from_south_africa_ip(self):
        """Test ZAR detection from South African IP address."""
        response = create_mock_http_response({
            "status": "success",
            "countryCode": "ZA",
            "country": "South Africa"
        })

        with patch('httpx.AsyncClient', return_value=create_mock_async_client(response)):
            currency = await currency_service.detect_currency_from_ip("105.184.0.0")
            assert currency == "ZAR"

    @pytest.mark.asyncio
    async def test_localhost_returns_zar(self):
        """Test that localhost IP returns ZAR (handles Docker network IPs as South African default)."""
        currency = await currency_service.detect_currency_from_ip("127.0.0.1")
        assert currency == "ZAR"

    @pytest.mark.asyncio
    async def test_invalid_ip_returns_usd(self):
        """Test that invalid/unparseable IPs return USD as fallback."""
        # Test with clearly invalid IP that will cause the geolocation API to fail
        currency = await currency_service.detect_currency_from_ip("999.999.999.999")
        assert currency == "USD"


class TestCurrencyConversion:
    """Tests for currency conversion with exchange rates."""

    @pytest.mark.asyncio
    async def test_same_currency_no_conversion(self):
        """Test that converting to same currency returns original amount."""
        result = await currency_service.convert_price(100, "USD", "USD")
        assert result == 100.0

    @pytest.mark.asyncio
    async def test_usd_to_zar_conversion(self, test_db):
        """Test USD to ZAR conversion with live rate."""
        response = create_mock_http_response({
            "rates": {  # exchangerate-api.com uses "rates" not "conversion_rates"
                "ZAR": 18.50
            }
        })

        with patch('httpx.AsyncClient', return_value=create_mock_async_client(response)):
            result = await currency_service.convert_price(100, "USD", "ZAR")
            assert result == 1850.0  # 100 * 18.50


class TestCurrencyInfo:
    """Tests for getting currency info (code + symbol)."""

    @pytest.mark.asyncio
    async def test_get_usd_info(self):
        """Test getting USD currency info."""
        response = create_mock_http_response({
            "status": "success",
            "countryCode": "US"
        })

        with patch('httpx.AsyncClient', return_value=create_mock_async_client(response)):
            code, symbol = await currency_service.get_currency_info("8.8.8.8")
            assert code == "USD"
            assert symbol == "$"

    @pytest.mark.asyncio
    async def test_get_zar_info(self):
        """Test getting ZAR currency info."""
        response = create_mock_http_response({
            "status": "success",
            "countryCode": "ZA"
        })

        with patch('httpx.AsyncClient', return_value=create_mock_async_client(response)):
            code, symbol = await currency_service.get_currency_info("105.184.0.0")
            assert code == "ZAR"
            assert symbol == "R"

