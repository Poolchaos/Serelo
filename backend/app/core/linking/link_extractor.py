# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Link extractor utility for extracting links from markdown/HTML content.

Extracts all hyperlinks with their anchor text and position for validation.
"""
import re
import logging
from dataclasses import dataclass
from typing import List, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


@dataclass
class ExtractedLink:
    """Represents an extracted link from content."""

    url: str
    anchor_text: str
    position: int  # Character position in content
    is_external: bool

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "url": self.url,
            "anchor_text": self.anchor_text,
            "position": self.position,
            "is_external": self.is_external,
        }


def extract_links_from_markdown(content: str) -> List[ExtractedLink]:
    """
    Extract all links from markdown content.

    Handles both markdown-style links [text](url) and HTML-style <a href="url">text</a>.

    Args:
        content: Markdown or HTML content string

    Returns:
        List of ExtractedLink objects with url, anchor_text, position, is_external

    Example:
        >>> links = extract_links_from_markdown("Check out [Google](https://google.com) for more.")
        >>> links[0].url
        'https://google.com'
        >>> links[0].anchor_text
        'Google'
    """
    extracted_links: List[ExtractedLink] = []
    seen_urls: set = set()  # Deduplicate by URL

    # Pattern for markdown links: [anchor text](url)
    # Captures: group(1) = anchor text, group(2) = url
    markdown_pattern = r'\[([^\]]+)\]\(([^)]+)\)'

    # Pattern for HTML links: <a href="url">anchor text</a>
    # Captures: group(1) = url, group(2) = anchor text
    html_pattern = r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>'

    # Extract markdown-style links
    for match in re.finditer(markdown_pattern, content):
        anchor_text = match.group(1).strip()
        url = match.group(2).strip()
        position = match.start()

        # Skip if already seen this URL (first occurrence wins)
        if url in seen_urls:
            continue
        seen_urls.add(url)

        # Skip empty URLs or anchors
        if not url or not anchor_text:
            continue

        # Skip fragment-only links
        if url.startswith('#'):
            continue

        # Determine if external (has scheme) or internal (relative)
        parsed = urlparse(url)
        is_external = bool(parsed.scheme and parsed.netloc)

        extracted_links.append(ExtractedLink(
            url=url,
            anchor_text=anchor_text,
            position=position,
            is_external=is_external,
        ))

    # Extract HTML-style links
    for match in re.finditer(html_pattern, content, re.IGNORECASE):
        url = match.group(1).strip()
        anchor_text = match.group(2).strip()
        position = match.start()

        # Skip if already seen
        if url in seen_urls:
            continue
        seen_urls.add(url)

        # Skip empty or fragment-only
        if not url or not anchor_text or url.startswith('#'):
            continue

        parsed = urlparse(url)
        is_external = bool(parsed.scheme and parsed.netloc)

        extracted_links.append(ExtractedLink(
            url=url,
            anchor_text=anchor_text,
            position=position,
            is_external=is_external,
        ))

    # Sort by position for consistent ordering
    extracted_links.sort(key=lambda x: x.position)

    logger.debug(f"Extracted {len(extracted_links)} unique links from content")
    return extracted_links


def extract_urls_only(content: str) -> List[str]:
    """
    Extract just the URLs from content, without anchor text.

    Useful for quick validation checks.

    Args:
        content: Markdown or HTML content

    Returns:
        List of unique URLs found in content
    """
    links = extract_links_from_markdown(content)
    return [link.url for link in links]


def count_links(content: str) -> dict:
    """
    Count internal and external links in content.

    Args:
        content: Markdown or HTML content

    Returns:
        Dict with 'internal', 'external', and 'total' counts
    """
    links = extract_links_from_markdown(content)

    internal_count = sum(1 for link in links if not link.is_external)
    external_count = sum(1 for link in links if link.is_external)

    return {
        "internal": internal_count,
        "external": external_count,
        "total": len(links),
    }
