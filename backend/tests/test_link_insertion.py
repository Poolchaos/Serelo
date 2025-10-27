# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Unit tests for link insertion logic."""
import pytest
from app.tasks.linking_processor import (
    insert_links,
    find_exclusion_zones,
    is_in_exclusion_zone,
    find_anchor_occurrences,
    LinkToInsert
)


class TestFindExclusionZones:
    """Test exclusion zone detection."""

    def test_find_heading_zones(self):
        """Detect headings as exclusion zones."""
        content = "<h2>API Security</h2><p>Content here</p><h3>OAuth</h3>"
        zones = find_exclusion_zones(content)

        # Should find 2 heading zones
        assert len(zones) >= 2

        # Check that headings are in zones
        h2_start = content.index("<h2>")
        assert any(start <= h2_start < end for start, end in zones)

    def test_find_existing_link_zones(self):
        """Detect existing links as exclusion zones."""
        content = '<p>Check out <a href="/guide">this guide</a> for more info.</p>'
        zones = find_exclusion_zones(content)

        # Should find link zone
        link_start = content.index("<a")
        assert any(start <= link_start < end for start, end in zones)

    def test_find_code_block_zones(self):
        """Detect code blocks as exclusion zones."""
        content = "<p>Use <code>API.authenticate()</code> to login.</p>"
        zones = find_exclusion_zones(content)

        # Should find code zone
        code_start = content.index("<code>")
        assert any(start <= code_start < end for start, end in zones)

    def test_find_blockquote_zones(self):
        """Detect blockquotes as exclusion zones."""
        content = '<blockquote>API security is important</blockquote>'
        zones = find_exclusion_zones(content)

        # Should find blockquote zone
        assert len(zones) >= 1


class TestIsInExclusionZone:
    """Test exclusion zone checking."""

    def test_position_inside_zone(self):
        """Position inside zone should return True."""
        zones = [(10, 20), (30, 40)]
        assert is_in_exclusion_zone(15, zones) is True
        assert is_in_exclusion_zone(35, zones) is True

    def test_position_outside_zone(self):
        """Position outside zone should return False."""
        zones = [(10, 20), (30, 40)]
        assert is_in_exclusion_zone(5, zones) is False
        assert is_in_exclusion_zone(25, zones) is False
        assert is_in_exclusion_zone(45, zones) is False

    def test_position_at_zone_boundaries(self):
        """Position at zone boundaries."""
        zones = [(10, 20)]
        assert is_in_exclusion_zone(10, zones) is True  # Start is inclusive
        assert is_in_exclusion_zone(20, zones) is False  # End is exclusive


class TestFindAnchorOccurrences:
    """Test finding anchor text occurrences."""

    def test_find_single_occurrence(self):
        """Find single occurrence of anchor text."""
        content = "<p>Learn about API security best practices.</p>"
        anchor = "API security"
        zones = []

        occurrences = find_anchor_occurrences(content, anchor, zones)
        assert len(occurrences) == 1
        assert "API security" in content[occurrences[0]:occurrences[0] + len(anchor)]

    def test_find_multiple_occurrences(self):
        """Find multiple occurrences of anchor text."""
        content = "<p>API security is crucial. Good API security prevents attacks.</p>"
        anchor = "API security"
        zones = []

        occurrences = find_anchor_occurrences(content, anchor, zones)
        assert len(occurrences) == 2

    def test_case_insensitive_matching(self):
        """Anchor matching should be case-insensitive."""
        content = "<p>Learn about api SECURITY and API Security.</p>"
        anchor = "API Security"
        zones = []

        occurrences = find_anchor_occurrences(content, anchor, zones)
        assert len(occurrences) == 2

    def test_exclude_zones(self):
        """Should not find occurrences in exclusion zones."""
        content = "<h2>API Security</h2><p>Learn about API Security.</p>"
        anchor = "API Security"

        # Manually define heading as exclusion zone
        zones = [(0, 24)]  # <h2>API Security</h2>

        occurrences = find_anchor_occurrences(content, anchor, zones)
        assert len(occurrences) == 1  # Only the one in <p>, not in <h2>

    def test_word_boundary_matching(self):
        """Should respect word boundaries (not match partial words)."""
        content = "<p>APIs are important for API development.</p>"
        anchor = "API"
        zones = []

        occurrences = find_anchor_occurrences(content, anchor, zones)
        # Should find "API" but not "APIs" (due to word boundary)
        assert len(occurrences) == 1


class TestInsertLinks:
    """Test link insertion with various scenarios."""

    def test_simple_link_insertion(self):
        """Insert single link without complications."""
        content = "<p>Learn about API security best practices.</p>"
        links = [LinkToInsert(anchor="API security", url="/guides/api-security", link_type="internal")]

        result, metadata = insert_links(content, links)

        assert '<a href="/guides/api-security">API security</a>' in result
        assert metadata["internalLinksInserted"] == 1
        assert metadata["externalLinksInserted"] == 0

    def test_external_link_with_attributes(self):
        """External links should have noopener and target attributes."""
        content = "<p>Check out the OWASP API Security guide.</p>"
        links = [LinkToInsert(anchor="OWASP", url="https://owasp.org", link_type="external")]

        result, metadata = insert_links(content, links)

        assert 'rel="noopener noreferrer"' in result
        assert 'target="_blank"' in result
        assert metadata["externalLinksInserted"] == 1

    def test_case_preservation(self):
        """Link insertion should preserve original case."""
        content = "<p>Learn about api SECURITY and API Security.</p>"
        links = [LinkToInsert(anchor="API Security", url="/guide", link_type="internal")]

        result, metadata = insert_links(content, links)

        # Should preserve "api SECURITY" case (first occurrence)
        assert '<a href="/guide">api SECURITY</a>' in result

    def test_overlapping_anchors_longest_first(self):
        """Longer anchor text should take precedence over shorter."""
        content = "<p>API security best practices are important.</p>"
        links = [
            LinkToInsert(anchor="API security best practices", url="/full-guide", link_type="internal"),
            LinkToInsert(anchor="API security", url="/api-security", link_type="internal")
        ]

        result, metadata = insert_links(content, links)

        # Should link the longer phrase
        assert '<a href="/full-guide">API security best practices</a>' in result
        # Should only have one link (no overlap)
        assert result.count('<a') == 1

    def test_exclusion_zones_respected(self):
        """Should not insert links in headings."""
        content = "<h2>API Security Guide</h2><p>Learn about API Security.</p>"
        links = [LinkToInsert(anchor="API Security", url="/guide", link_type="internal")]

        result, metadata = insert_links(content, links)

        # Should only link in <p>, not in <h2>
        assert result.count('<a') == 1
        assert '<h2>API Security Guide</h2>' in result  # Heading unchanged

    def test_no_nested_links(self):
        """Should not create nested links."""
        content = '<p>Check <a href="/oauth">OAuth and API security</a> guide.</p>'
        links = [LinkToInsert(anchor="API security", url="/api-security", link_type="internal")]

        result, metadata = insert_links(content, links)

        # Should not link inside existing link
        assert result.count('<a') == 1  # Original link only
        assert metadata["internalLinksInserted"] == 0

    def test_density_limit_enforcement(self):
        """Should respect max links per 1000 words."""
        # Create content with 1000 words
        content = "<p>" + " ".join(["word"] * 1000) + "</p>"

        # Try to insert 10 links
        links = [
            LinkToInsert(anchor="word", url=f"/link{i}", link_type="internal")
            for i in range(10)
        ]

        config = {"maxInternalLinksPerK": 4}
        result, metadata = insert_links(content, links, config)

        # Should only insert 4 links (density limit)
        assert metadata["internalLinksInserted"] <= 4

    def test_empty_anchor_raises_error(self):
        """Empty anchor text should raise ValueError."""
        content = "<p>Some content</p>"
        links = [LinkToInsert(anchor="", url="/link", link_type="internal")]

        with pytest.raises(ValueError, match="Anchor text cannot be empty"):
            insert_links(content, links)

    def test_empty_url_raises_error(self):
        """Empty URL should raise ValueError."""
        content = "<p>Some content</p>"
        links = [LinkToInsert(anchor="link", url="", link_type="internal")]

        with pytest.raises(ValueError, match="URL cannot be empty"):
            insert_links(content, links)

    def test_metadata_accuracy(self):
        """Metadata should accurately reflect insertions."""
        content = "<p>" + " ".join(["word"] * 2000) + " API security OAuth</p>"
        links = [
            LinkToInsert(anchor="API security", url="/api", link_type="internal"),
            LinkToInsert(anchor="OAuth", url="https://oauth.net", link_type="external")
        ]

        result, metadata = insert_links(content, links)

        assert metadata["internalLinksInserted"] == 1
        assert metadata["externalLinksInserted"] == 1
        assert metadata["totalLinksInserted"] == 2
        assert metadata["internalDensityPerK"] == 0.5  # 1 link per 2000 words = 0.5 per K
        assert metadata["externalDensityPerK"] == 0.5
        assert len(metadata["insertedLinks"]) == 2

    def test_no_links_to_insert(self):
        """Handle empty links list gracefully."""
        content = "<p>Some content here.</p>"
        links = []

        result, metadata = insert_links(content, links)

        assert result == content  # Unchanged
        assert metadata["internalLinksInserted"] == 0
        assert metadata["externalLinksInserted"] == 0

    def test_anchor_not_found_in_content(self):
        """Anchor text not in content should be skipped."""
        content = "<p>Some content here.</p>"
        links = [LinkToInsert(anchor="not found", url="/link", link_type="internal")]

        result, metadata = insert_links(content, links)

        assert result == content  # Unchanged
        assert metadata["internalLinksInserted"] == 0


class TestRealisticScenarios:
    """Test realistic content generation scenarios."""

    def test_blog_post_with_multiple_links(self):
        """Realistic blog post with several internal links."""
        content = """
        <h1>API Security Best Practices</h1>
        <p>API security is crucial for modern applications. In this guide, we'll cover
        OAuth 2.0 authentication and rate limiting strategies.</p>
        <h2>Authentication</h2>
        <p>OAuth 2.0 is the industry standard for API authentication. It provides
        secure delegated access without sharing passwords.</p>
        <h2>Rate Limiting</h2>
        <p>Implementing rate limiting helps prevent abuse and ensures fair usage.</p>
        """

        links = [
            LinkToInsert(anchor="OAuth 2.0", url="/guides/oauth", link_type="internal", priority="high"),
            LinkToInsert(anchor="rate limiting", url="/guides/rate-limiting", link_type="internal", priority="high"),
            LinkToInsert(anchor="API authentication", url="/guides/authentication", link_type="internal", priority="medium")
        ]

        result, metadata = insert_links(content, links)

        # Should insert at least 1 internal link (v1 implementation links first occurrence)
        assert metadata["internalLinksInserted"] >= 1

        # Should have at least one of the key links
        has_oauth = '<a href="/guides/oauth">OAuth 2.0</a>' in result
        has_rate_limiting = '<a href="/guides/rate-limiting">rate limiting</a>' in result
        has_api_auth = '<a href="/guides/authentication">API authentication</a>' in result

        # At least 1 link should be present
        assert sum([has_oauth, has_rate_limiting, has_api_auth]) >= 1

        # Headers should remain unchanged (no links in headings)
        assert '<h1>API Security Best Practices</h1>' in result
        assert '<h2>Authentication</h2>' in result
