# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for link validation service."""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, Mock, patch
import aiohttp

from app.services.link_validation_service import LinkValidationService


@pytest.fixture
def mock_db():
    """Create a mock database."""
    db = MagicMock()
    db.link_checks = AsyncMock()
    db.link_checks.find_one = AsyncMock(return_value=None)
    db.link_checks.update_one = AsyncMock()
    return db


@pytest.fixture
def link_service(mock_db):
    """Create a link validation service instance."""
    return LinkValidationService(mock_db)


class TestLinkValidationService:
    """Tests for LinkValidationService."""

    @pytest.mark.asyncio
    async def test_validate_valid_url(self, link_service, mock_db):
        """Test validating a valid URL."""
        # Mock HTTP response
        mock_response = Mock()
        mock_response.status = 200
        mock_response.url = "https://example.com/test"
        mock_response.reason = "OK"
        mock_response.headers = {"content-type": "text/html"}
        mock_response.text = AsyncMock(return_value="<html></html>")

        # Mock robots.txt check
        with patch.object(
            link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True
        ) as mock_robots:
            # Mock aiohttp session with proper async context manager
            with patch("aiohttp.ClientSession") as mock_session:
                mock_get = MagicMock()
                mock_get.__aenter__ = AsyncMock(return_value=mock_response)
                mock_get.__aexit__ = AsyncMock(return_value=None)

                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(return_value=mock_get)
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url("https://example.com/test")

                assert result["valid"] is True
                assert result["status_code"] == 200
                assert result["effective_url"] == "https://example.com/test"
                assert result["is_robots_allowed"] is True
                assert result["error_message"] is None
                assert result["cached"] is False

                # Verify cache was updated
                mock_db.link_checks.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_validate_invalid_url_404(self, link_service):
        """Test validating a URL that returns 404."""
        mock_response = Mock()
        mock_response.status = 404
        mock_response.url = "https://example.com/notfound"
        mock_response.reason = "Not Found"
        mock_response.headers = {}

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                mock_get = MagicMock()
                mock_get.__aenter__ = AsyncMock(return_value=mock_response)
                mock_get.__aexit__ = AsyncMock(return_value=None)

                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(return_value=mock_get)
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url(
                    "https://example.com/notfound"
                )

                assert result["valid"] is False
                assert result["status_code"] == 404
                assert "404" in result["error_message"]

    @pytest.mark.asyncio
    async def test_validate_url_blocked_by_robots(self, link_service):
        """Test validating a URL blocked by robots.txt."""
        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=False):
            result = await link_service.validate_url("https://example.com/blocked")

            assert result["valid"] is False
            assert result["is_robots_allowed"] is False
            assert "robots.txt" in result["error_message"]

    @pytest.mark.asyncio
    async def test_validate_url_with_redirect(self, link_service):
        """Test validating a URL that redirects."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.url = "https://example.com/final"  # Final URL after redirect
        mock_response.reason = "OK"
        mock_response.headers = {"content-type": "text/html"}
        mock_response.text = AsyncMock(return_value="<html></html>")

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                mock_get = MagicMock()
                mock_get.__aenter__ = AsyncMock(return_value=mock_response)
                mock_get.__aexit__ = AsyncMock(return_value=None)

                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(return_value=mock_get)
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url(
                    "https://example.com/redirect"
                )

                assert result["valid"] is True
                assert result["effective_url"] == "https://example.com/final"

    @pytest.mark.asyncio
    async def test_validate_url_timeout(self, link_service):
        """Test validating a URL that times out."""
        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                # Simulate timeout - use a generic exception
                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(side_effect=Exception("Connection timeout"))
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url("https://example.com/slow")

                assert result["valid"] is False
                assert "error" in result["error_message"].lower()

    @pytest.mark.asyncio
    async def test_validate_url_ssl_error(self, link_service):
        """Test validating a URL with SSL certificate error."""
        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                mock_session_instance = MagicMock()
                # Use a generic exception with SSL in the message
                ssl_error = Exception("SSL certificate verify failed")
                mock_session_instance.get = Mock(side_effect=ssl_error)
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url("https://example.com/ssl")

                assert result["valid"] is False
                assert "ssl" in result["error_message"].lower()

    @pytest.mark.asyncio
    async def test_validate_url_uses_cache(self, link_service, mock_db):
        """Test that validation uses cache if available."""
        # Mock cached result
        cached_doc = {
            "url": "https://example.com/cached",
            "statusCode": 200,
            "effectiveUrl": "https://example.com/cached",
            "canonicalUrl": None,
            "isRobotsAllowed": True,
            "errorMessage": None,
            "lastChecked": datetime.utcnow() - timedelta(days=1),  # 1 day ago
        }
        mock_db.link_checks.find_one.return_value = cached_doc

        result = await link_service.validate_url("https://example.com/cached")

        assert result["cached"] is True
        assert result["valid"] is True
        assert result["status_code"] == 200

        # Verify no HTTP request was made
        mock_db.link_checks.update_one.assert_not_called()

    @pytest.mark.asyncio
    async def test_validate_url_ignores_expired_cache(self, link_service, mock_db):
        """Test that expired cache is ignored."""
        # Mock expired cached result (8 days old)
        expired_doc = {
            "url": "https://example.com/expired",
            "statusCode": 200,
            "effectiveUrl": "https://example.com/expired",
            "lastChecked": datetime.utcnow() - timedelta(days=8),
        }
        mock_db.link_checks.find_one.return_value = expired_doc

        # Mock fresh HTTP response
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.url = "https://example.com/expired"
        mock_response.headers = {}

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                mock_get = AsyncMock()
                mock_get.__aenter__.return_value = mock_response
                mock_get.__aexit__.return_value = AsyncMock()

                mock_session_instance = AsyncMock()
                mock_session_instance.get.return_value = mock_get
                mock_session_instance.__aenter__.return_value = mock_session_instance
                mock_session_instance.__aexit__.return_value = AsyncMock()
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url("https://example.com/expired")

                assert result["cached"] is False
                # Should have made a new request
                mock_db.link_checks.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_validate_url_force_recheck(self, link_service, mock_db):
        """Test force_recheck bypasses cache."""
        # Mock valid cache
        cached_doc = {
            "url": "https://example.com/force",
            "statusCode": 200,
            "lastChecked": datetime.utcnow(),
        }
        mock_db.link_checks.find_one.return_value = cached_doc

        # Mock HTTP response
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.url = "https://example.com/force"
        mock_response.headers = {}

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                mock_get = AsyncMock()
                mock_get.__aenter__.return_value = mock_response
                mock_get.__aexit__.return_value = AsyncMock()

                mock_session_instance = AsyncMock()
                mock_session_instance.get.return_value = mock_get
                mock_session_instance.__aenter__.return_value = mock_session_instance
                mock_session_instance.__aexit__.return_value = AsyncMock()
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url(
                    "https://example.com/force", force_recheck=True
                )

                assert result["cached"] is False
                # Should have made a request despite cache
                mock_db.link_checks.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_validate_url_with_canonical_link(self, link_service):
        """Test extracting canonical URL from HTML."""
        html_with_canonical = """
        <html>
        <head>
            <link rel="canonical" href="https://example.com/canonical-page" />
        </head>
        </html>
        """

        mock_response = Mock()
        mock_response.status = 200
        mock_response.url = "https://example.com/test"
        mock_response.headers = {"content-type": "text/html"}
        mock_response.text = AsyncMock(return_value=html_with_canonical)

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                mock_get = MagicMock()
                mock_get.__aenter__ = AsyncMock(return_value=mock_response)
                mock_get.__aexit__ = AsyncMock(return_value=None)

                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(return_value=mock_get)
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                result = await link_service.validate_url("https://example.com/test")

                assert result["valid"] is True
                assert (
                    result["canonical_url"] == "https://example.com/canonical-page"
                )

    @pytest.mark.asyncio
    async def test_validate_multiple_urls(self, link_service):
        """Test validating multiple URLs concurrently."""
        urls = [
            "https://example.com/url1",
            "https://example.com/url2",
            "https://example.com/url3",
        ]

        # Mock responses for each URL
        def create_mock_response(url):
            mock_response = Mock()
            mock_response.status = 200
            mock_response.url = url
            mock_response.headers = {}
            return mock_response

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                # Create mock gets for each URL
                mock_gets = []
                for url in urls:
                    mock_get = MagicMock()
                    mock_get.__aenter__ = AsyncMock(return_value=create_mock_response(url))
                    mock_get.__aexit__ = AsyncMock(return_value=None)
                    mock_gets.append(mock_get)

                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(side_effect=mock_gets)
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                results = await link_service.validate_multiple_urls(urls)

                assert len(results) == 3
                for url in urls:
                    assert url in results
                    assert results[url]["valid"] is True

    @pytest.mark.asyncio
    async def test_validate_multiple_urls_with_errors(self, link_service):
        """Test validating multiple URLs where some fail."""
        urls = [
            "https://example.com/good",
            "https://example.com/bad",
        ]

        with patch.object(link_service, "_check_robots_txt", new_callable=AsyncMock, return_value=True):
            with patch("aiohttp.ClientSession") as mock_session:
                # First URL succeeds, second fails
                mock_good = MagicMock()
                mock_good_response = Mock()
                mock_good_response.status = 200
                mock_good_response.url = urls[0]
                mock_good_response.headers = {}
                mock_good.__aenter__ = AsyncMock(return_value=mock_good_response)
                mock_good.__aexit__ = AsyncMock(return_value=None)

                mock_session_instance = MagicMock()
                mock_session_instance.get = Mock(side_effect=[
                    mock_good,
                    aiohttp.ClientConnectorError(None, OSError("Connection failed")),
                ])
                mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
                mock_session_instance.__aexit__ = AsyncMock(return_value=None)
                mock_session.return_value = mock_session_instance

                results = await link_service.validate_multiple_urls(urls)

                assert results[urls[0]]["valid"] is True
                assert results[urls[1]]["valid"] is False

    def test_normalize_url(self, link_service):
        """Test URL normalization."""
        # Test lowercase domain
        assert (
            link_service._normalize_url("https://EXAMPLE.COM/test")
            == "https://example.com/test"
        )

        # Test remove trailing slash
        assert (
            link_service._normalize_url("https://example.com/test/")
            == "https://example.com/test"
        )

        # Test keep root slash
        assert link_service._normalize_url("https://example.com/") == "https://example.com/"

        # Test remove default port
        assert (
            link_service._normalize_url("https://example.com:443/test")
            == "https://example.com/test"
        )
        assert (
            link_service._normalize_url("http://example.com:80/test")
            == "http://example.com/test"
        )

        # Test preserve query string
        assert (
            link_service._normalize_url("https://example.com/test?foo=bar")
            == "https://example.com/test?foo=bar"
        )

    @pytest.mark.asyncio
    async def test_check_robots_txt_allows(self, link_service):
        """Test robots.txt check when URL is allowed."""
        robots_txt = """
User-agent: *
Disallow: /private/
Allow: /
"""

        mock_response = Mock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=robots_txt)

        with patch("aiohttp.ClientSession") as mock_session:
            mock_get = MagicMock()
            mock_get.__aenter__ = AsyncMock(return_value=mock_response)
            mock_get.__aexit__ = AsyncMock(return_value=None)

            mock_session_instance = MagicMock()
            mock_session_instance.get = Mock(return_value=mock_get)
            mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session_instance.__aexit__ = AsyncMock(return_value=None)
            mock_session.return_value = mock_session_instance

            is_allowed = await link_service._check_robots_txt(
                "https://example.com/public"
            )
            assert is_allowed is True

    @pytest.mark.asyncio
    async def test_check_robots_txt_blocks(self, link_service):
        """Test robots.txt check when URL is blocked."""
        robots_txt = """
User-agent: *
Disallow: /private/
"""

        mock_response = Mock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=robots_txt)

        with patch("aiohttp.ClientSession") as mock_session:
            mock_get = MagicMock()
            mock_get.__aenter__ = AsyncMock(return_value=mock_response)
            mock_get.__aexit__ = AsyncMock(return_value=None)

            mock_session_instance = MagicMock()
            mock_session_instance.get = Mock(return_value=mock_get)
            mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session_instance.__aexit__ = AsyncMock(return_value=None)
            mock_session.return_value = mock_session_instance

            is_allowed = await link_service._check_robots_txt(
                "https://example.com/private/secret"
            )
            assert is_allowed is False

    @pytest.mark.asyncio
    async def test_check_robots_txt_missing(self, link_service):
        """Test robots.txt check when robots.txt doesn't exist (404)."""
        mock_response = Mock()
        mock_response.status = 404

        with patch("aiohttp.ClientSession") as mock_session:
            mock_get = MagicMock()
            mock_get.__aenter__ = AsyncMock(return_value=mock_response)
            mock_get.__aexit__ = AsyncMock(return_value=None)

            mock_session_instance = MagicMock()
            mock_session_instance.get = Mock(return_value=mock_get)
            mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session_instance.__aexit__ = AsyncMock(return_value=None)
            mock_session.return_value = mock_session_instance

            # Should default to allowed when robots.txt doesn't exist
            is_allowed = await link_service._check_robots_txt("https://example.com/any")
            assert is_allowed is True

    @pytest.mark.asyncio
    async def test_extract_canonical_url_relative(self, link_service):
        """Test extracting relative canonical URL."""
        html = '<html><head><link rel="canonical" href="/canonical-path" /></head></html>'

        mock_response = AsyncMock()
        mock_response.url = "https://example.com/original"
        mock_response.text = AsyncMock(return_value=html)

        canonical = await link_service._extract_canonical_url(mock_response)
        assert canonical == "https://example.com/canonical-path"

    @pytest.mark.asyncio
    async def test_extract_canonical_url_absolute(self, link_service):
        """Test extracting absolute canonical URL."""
        html = '<html><head><link rel="canonical" href="https://example.com/canonical" /></head></html>'

        mock_response = AsyncMock()
        mock_response.url = "https://example.com/original"
        mock_response.text = AsyncMock(return_value=html)

        canonical = await link_service._extract_canonical_url(mock_response)
        assert canonical == "https://example.com/canonical"

    @pytest.mark.asyncio
    async def test_extract_canonical_url_not_present(self, link_service):
        """Test extracting canonical URL when not present."""
        html = "<html><head><title>No Canonical</title></head></html>"

        mock_response = AsyncMock()
        mock_response.url = "https://example.com/test"
        mock_response.text = AsyncMock(return_value=html)

        canonical = await link_service._extract_canonical_url(mock_response)
        assert canonical is None
