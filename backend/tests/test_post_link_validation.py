# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for post link validation functionality."""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock
from bson import ObjectId

from app.core.linking.link_extractor import (
    extract_links_from_markdown,
    extract_urls_only,
    count_links,
    ExtractedLink,
)
from app.services.post_link_validation import (
    PostLinkValidationService,
    PostLinkHealth,
    LinkValidationResult,
)


# ============================================================================
# Link Extractor Tests
# ============================================================================

class TestLinkExtractor:
    """Tests for link extraction from markdown content."""

    def test_extract_markdown_links(self):
        """Extract standard markdown links."""
        content = """
        Check out [Google](https://google.com) for search.
        Also see [Example](https://example.com/page) for more.
        """
        links = extract_links_from_markdown(content)

        assert len(links) == 2
        assert links[0].url == "https://google.com"
        assert links[0].anchor_text == "Google"
        assert links[0].is_external is True
        assert links[1].url == "https://example.com/page"
        assert links[1].anchor_text == "Example"

    def test_extract_html_links(self):
        """Extract HTML-style anchor tags."""
        content = """
        Visit <a href="https://test.com">Test Site</a> today.
        Also <a href="https://other.com">Other Site</a> here.
        """
        links = extract_links_from_markdown(content)

        assert len(links) == 2
        assert links[0].url == "https://test.com"
        assert links[0].anchor_text == "Test Site"

    def test_extract_internal_links(self):
        """Extract relative/internal links."""
        content = """
        See our [About Page](/about) for more.
        Check [Contact](/contact-us) too.
        """
        links = extract_links_from_markdown(content)

        assert len(links) == 2
        assert links[0].url == "/about"
        assert links[0].is_external is False
        assert links[1].url == "/contact-us"
        assert links[1].is_external is False

    def test_deduplicate_links(self):
        """Same URL mentioned multiple times only extracted once."""
        content = """
        Visit [Google](https://google.com) here.
        Or visit [Google Search](https://google.com) there.
        """
        links = extract_links_from_markdown(content)

        # Only first occurrence kept
        assert len(links) == 1
        assert links[0].url == "https://google.com"
        assert links[0].anchor_text == "Google"

    def test_skip_fragment_links(self):
        """Fragment-only links are skipped."""
        content = """
        See [Section 1](#section-1) below.
        Read [Introduction](#intro) first.
        But [External](https://example.com) is kept.
        """
        links = extract_links_from_markdown(content)

        assert len(links) == 1
        assert links[0].url == "https://example.com"

    def test_preserve_position(self):
        """Link positions are correctly calculated."""
        content = "Start [Link](https://example.com) end"
        links = extract_links_from_markdown(content)

        assert len(links) == 1
        assert links[0].position == 6  # Position of '[Link]'

    def test_mixed_content(self):
        """Mixed markdown and HTML links."""
        content = """
        Visit [Markdown Link](https://md.com) first.
        Then try <a href="https://html.com">HTML Link</a> second.
        """
        links = extract_links_from_markdown(content)

        assert len(links) == 2
        urls = {link.url for link in links}
        assert urls == {"https://md.com", "https://html.com"}

    def test_empty_content(self):
        """Empty content returns empty list."""
        links = extract_links_from_markdown("")
        assert links == []

    def test_no_links(self):
        """Content without links returns empty list."""
        content = "This is just plain text without any links."
        links = extract_links_from_markdown(content)
        assert links == []

    def test_count_links(self):
        """Count internal vs external links."""
        content = """
        [External](https://example.com)
        [Internal](/about)
        [Another External](https://test.com)
        """
        counts = count_links(content)

        assert counts["total"] == 3
        assert counts["external"] == 2
        assert counts["internal"] == 1

    def test_extract_urls_only(self):
        """Extract just URLs without metadata."""
        content = "[A](https://a.com) and [B](https://b.com)"
        urls = extract_urls_only(content)

        assert urls == ["https://a.com", "https://b.com"]


# ============================================================================
# PostLinkValidationService Tests
# ============================================================================

class TestPostLinkValidationService:
    """Tests for post link validation service."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        db = MagicMock()
        db.posts = MagicMock()
        db.link_checks = MagicMock()
        return db

    @pytest.fixture
    def service(self, mock_db):
        """Create service instance."""
        return PostLinkValidationService(mock_db)

    @pytest.fixture
    def valid_post_id(self):
        """Generate a valid ObjectId string for testing."""
        return str(ObjectId())

    @pytest.mark.asyncio
    async def test_validate_post_not_found(self, service, mock_db, valid_post_id):
        """Raises error when post not found."""
        mock_db.posts.find_one = AsyncMock(return_value=None)

        with pytest.raises(ValueError, match="Post not found"):
            await service.validate_post_links(valid_post_id)

    @pytest.mark.asyncio
    async def test_validate_empty_content(self, service, mock_db, valid_post_id):
        """Empty content returns zero links."""
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": ObjectId(valid_post_id),
            "bodyMd": "",
        })
        mock_db.posts.update_one = AsyncMock()

        health = await service.validate_post_links(valid_post_id)

        assert health.total_links == 0
        assert health.valid_links == 0
        assert health.broken_links == 0

    @pytest.mark.asyncio
    async def test_validate_all_valid(self, service, mock_db, valid_post_id):
        """All links valid returns correct counts."""
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": ObjectId(valid_post_id),
            "bodyMd": "[A](https://a.com) and [B](https://b.com)",
        })
        mock_db.posts.update_one = AsyncMock()

        # Mock link validator
        with patch.object(
            service.link_validator,
            'validate_url',
            new_callable=AsyncMock
        ) as mock_validate:
            mock_validate.return_value = {
                "valid": True,
                "status_code": 200,
                "effective_url": "https://a.com",
                "error_message": None,
            }

            health = await service.validate_post_links(valid_post_id)

        assert health.total_links == 2
        assert health.valid_links == 2
        assert health.broken_links == 0

    @pytest.mark.asyncio
    async def test_validate_mixed_results(self, service, mock_db, valid_post_id):
        """Mixed valid/invalid links counted correctly."""
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": ObjectId(valid_post_id),
            "bodyMd": "[Good](https://good.com) and [Bad](https://bad.com)",
        })
        mock_db.posts.update_one = AsyncMock()

        # Mock different responses per URL
        async def mock_validate(url, **kwargs):
            if "bad" in url:
                return {
                    "valid": False,
                    "status_code": 404,
                    "error_message": "HTTP 404: Not Found",
                }
            return {
                "valid": True,
                "status_code": 200,
                "error_message": None,
            }

        with patch.object(
            service.link_validator,
            'validate_url',
            side_effect=mock_validate
        ):
            health = await service.validate_post_links(valid_post_id)

        assert health.total_links == 2
        assert health.valid_links == 1
        assert health.broken_links == 1

    @pytest.mark.asyncio
    async def test_get_cached_health(self, service, mock_db, valid_post_id):
        """Returns cached health from post document."""
        cached_data = {
            "totalLinks": 5,
            "validLinks": 4,
            "brokenLinks": 1,
            "uncheckedLinks": 0,
            "lastValidated": datetime.utcnow().isoformat(),
            "validationResults": [],
        }
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": ObjectId(valid_post_id),
            "linkHealth": cached_data,
        })

        health = await service.get_cached_health(valid_post_id)

        assert health is not None
        assert health.total_links == 5
        assert health.valid_links == 4
        assert health.broken_links == 1

    @pytest.mark.asyncio
    async def test_get_cached_health_none(self, service, mock_db, valid_post_id):
        """Returns None when no cached health."""
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": ObjectId(valid_post_id),
        })

        health = await service.get_cached_health(valid_post_id)
        assert health is None

    @pytest.mark.asyncio
    async def test_get_broken_links_only(self, service, mock_db, valid_post_id):
        """Filters to only broken links."""
        cached_data = {
            "totalLinks": 3,
            "validLinks": 2,
            "brokenLinks": 1,
            "uncheckedLinks": 0,
            "validationResults": [
                {"url": "https://good1.com", "valid": True, "anchorText": "Good 1", "position": 0, "isExternal": True},
                {"url": "https://bad.com", "valid": False, "anchorText": "Bad", "position": 50, "errorMessage": "404", "isExternal": True},
                {"url": "https://good2.com", "valid": True, "anchorText": "Good 2", "position": 100, "isExternal": True},
            ],
        }
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": ObjectId(valid_post_id),
            "linkHealth": cached_data,
        })

        broken = await service.get_broken_links_only(valid_post_id)

        assert len(broken) == 1
        assert broken[0].url == "https://bad.com"


# ============================================================================
# Data Model Tests
# ============================================================================

class TestLinkValidationResult:
    """Tests for LinkValidationResult model."""

    def test_to_dict(self):
        """Convert to dict with camelCase keys."""
        result = LinkValidationResult(
            url="https://example.com",
            anchor_text="Example",
            position=100,
            valid=False,
            status_code=404,
            error_message="Not Found",
            is_external=True,
        )

        data = result.to_dict()

        assert data["url"] == "https://example.com"
        assert data["anchorText"] == "Example"
        assert data["position"] == 100
        assert data["valid"] is False
        assert data["statusCode"] == 404
        assert data["errorMessage"] == "Not Found"
        assert data["isExternal"] is True
        assert "validatedAt" in data

    def test_from_dict(self):
        """Create from dict."""
        data = {
            "url": "https://test.com",
            "anchorText": "Test",
            "position": 50,
            "valid": True,
            "statusCode": 200,
            "isExternal": False,
        }

        result = LinkValidationResult.from_dict(data)

        assert result.url == "https://test.com"
        assert result.anchor_text == "Test"
        assert result.valid is True


class TestPostLinkHealth:
    """Tests for PostLinkHealth model."""

    def test_to_dict(self):
        """Convert health summary to dict."""
        health = PostLinkHealth()
        health.total_links = 10
        health.valid_links = 8
        health.broken_links = 2
        health.last_validated = datetime.utcnow()

        data = health.to_dict()

        assert data["totalLinks"] == 10
        assert data["validLinks"] == 8
        assert data["brokenLinks"] == 2
        assert data["lastValidated"] is not None

    def test_from_dict(self):
        """Create from dict."""
        data = {
            "totalLinks": 5,
            "validLinks": 4,
            "brokenLinks": 1,
            "uncheckedLinks": 0,
            "lastValidated": "2026-02-15T10:00:00",
            "validationResults": [],
        }

        health = PostLinkHealth.from_dict(data)

        assert health.total_links == 5
        assert health.valid_links == 4
        assert health.broken_links == 1
