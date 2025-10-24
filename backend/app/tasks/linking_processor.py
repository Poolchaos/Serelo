# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Linking processor for automated internal and external link insertion.

This module provides the core functionality for:
1. Applying anchor text rules (link-none, link-all, link-first-n, link-range)
2. Inserting links with collision detection
3. Enforcing exclusion zones (headings, existing links, code blocks)
4. Respecting density limits
"""
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class LinkToInsert:
    """Represents a link to be inserted into content."""
    anchor: str
    url: str
    link_type: str = "internal"  # "internal" or "external"
    priority: str = "medium"  # "low", "medium", "high"


def apply_anchor_rule(anchors: List[str], rule: Dict) -> List[str]:
    """
    Apply anchor text rule to list of anchor texts.

    Args:
        anchors: List of anchor text options
        rule: Rule configuration dict with 'type' and optional params
              Examples:
                {"type": "link-none"}
                {"type": "link-all"}
                {"type": "link-first-n", "n": 3}
                {"type": "link-range", "start": 1, "end": 3}

    Returns:
        List of anchor texts to use for linking (subset of input)

    Examples:
        >>> apply_anchor_rule(["a", "b", "c"], {"type": "link-none"})
        []
        >>> apply_anchor_rule(["a", "b", "c"], {"type": "link-all"})
        ['a', 'b', 'c']
        >>> apply_anchor_rule(["a", "b", "c", "d"], {"type": "link-first-n", "n": 2})
        ['a', 'b']
        >>> apply_anchor_rule(["a", "b", "c", "d"], {"type": "link-range", "start": 1, "end": 3})
        ['b', 'c']
    """
    rule_type = rule.get("type", "link-all")

    if rule_type == "link-none":
        return []

    if rule_type == "link-all":
        return anchors

    if rule_type == "link-first-n":
        n = rule.get("n", 3)
        return anchors[:n]

    if rule_type == "link-range":
        start = rule.get("start", 0)
        end = rule.get("end", len(anchors))
        # Clamp to valid range
        start = max(0, start)
        end = min(len(anchors), end)
        return anchors[start:end]

    # Default: link all
    return anchors


def parse_anchor_rule_string(rule_string: str) -> Dict:
    """
    Parse anchor rule string into rule dict.

    Args:
        rule_string: Rule string (e.g., "link-first-n:3", "link-range:1:3")

    Returns:
        Rule dict for apply_anchor_rule()

    Examples:
        >>> parse_anchor_rule_string("link-none")
        {'type': 'link-none'}
        >>> parse_anchor_rule_string("link-all")
        {'type': 'link-all'}
        >>> parse_anchor_rule_string("link-first-n:3")
        {'type': 'link-first-n', 'n': 3}
        >>> parse_anchor_rule_string("link-range:1:3")
        {'type': 'link-range', 'start': 1, 'end': 3}
    """
    if rule_string == "link-none":
        return {"type": "link-none"}

    if rule_string == "link-all":
        return {"type": "link-all"}

    if rule_string.startswith("link-first-n:"):
        n = int(rule_string.split(":")[1])
        return {"type": "link-first-n", "n": n}

    if rule_string.startswith("link-range:"):
        parts = rule_string.split(":")
        start, end = int(parts[1]), int(parts[2])
        return {"type": "link-range", "start": start, "end": end}

    # Default
    return {"type": "link-all"}


def find_exclusion_zones(content: str) -> List[Tuple[int, int]]:
    """
    Find zones where links should not be inserted.

    Exclusion zones include:
    - Headings (h1-h6)
    - Existing links (<a> tags)
    - Code blocks (<code>, <pre>)
    - Blockquotes (<blockquote>)

    Args:
        content: HTML content

    Returns:
        List of (start, end) tuples representing exclusion zones
    """
    zones = []

    # Pattern for headings
    heading_pattern = re.compile(r'<h[1-6][^>]*>.*?</h[1-6]>', re.IGNORECASE | re.DOTALL)
    for match in heading_pattern.finditer(content):
        zones.append((match.start(), match.end()))

    # Pattern for existing links
    link_pattern = re.compile(r'<a\s+[^>]*>.*?</a>', re.IGNORECASE | re.DOTALL)
    for match in link_pattern.finditer(content):
        zones.append((match.start(), match.end()))

    # Pattern for code blocks
    code_pattern = re.compile(r'<(code|pre)[^>]*>.*?</\1>', re.IGNORECASE | re.DOTALL)
    for match in code_pattern.finditer(content):
        zones.append((match.start(), match.end()))

    # Pattern for blockquotes
    quote_pattern = re.compile(r'<blockquote[^>]*>.*?</blockquote>', re.IGNORECASE | re.DOTALL)
    for match in quote_pattern.finditer(content):
        zones.append((match.start(), match.end()))

    return zones


def is_in_exclusion_zone(position: int, exclusion_zones: List[Tuple[int, int]]) -> bool:
    """Check if position is within any exclusion zone."""
    for start, end in exclusion_zones:
        if start <= position < end:
            return True
    return False


def find_anchor_occurrences(
    content: str,
    anchor: str,
    exclusion_zones: List[Tuple[int, int]]
) -> List[int]:
    """
    Find all occurrences of anchor text in content (case-insensitive).

    Excludes matches within exclusion zones and requires word boundaries.

    Args:
        content: HTML content
        anchor: Anchor text to find
        exclusion_zones: List of (start, end) zones to exclude

    Returns:
        List of positions where anchor occurs
    """
    occurrences = []

    # Use word boundaries for more precise matching
    # Escape special regex characters in anchor
    escaped_anchor = re.escape(anchor)
    pattern = re.compile(r'\b' + escaped_anchor + r'\b', re.IGNORECASE)

    for match in pattern.finditer(content):
        position = match.start()

        # Skip if in exclusion zone
        if is_in_exclusion_zone(position, exclusion_zones):
            continue

        occurrences.append(position)

    return occurrences


def insert_links(
    content: str,
    links: List[LinkToInsert],
    config: Optional[Dict] = None
) -> Tuple[str, Dict]:
    """
    Insert links into content with collision detection and rule enforcement.

    Algorithm:
    1. Find exclusion zones (headings, existing links, code)
    2. Sort links by anchor length (longest first) to handle overlaps
    3. For each link:
       a. Find all occurrences of anchor text
       b. Filter out exclusion zones
       c. Apply anchor text rule
       d. Check density limits
       e. Insert links from end to start (to preserve positions)

    Args:
        content: HTML content
        links: List of LinkToInsert objects
        config: Optional config dict with density limits

    Returns:
        Tuple of (modified_content, metadata_dict)

    Raises:
        ValueError: If anchor text is empty or URL is invalid
    """
    if config is None:
        config = {}

    # Validate inputs
    for link in links:
        if not link.anchor or link.anchor.strip() == "":
            raise ValueError("Anchor text cannot be empty")
        if not link.url or link.url.strip() == "":
            raise ValueError("URL cannot be empty")

    # Calculate word count for density limits
    text_only = re.sub(r'<[^>]+>', '', content)
    words = re.findall(r'\b\w+\b', text_only)
    word_count = len(words)

    # Get density limits
    max_internal_per_k = config.get("maxInternalLinksPerK", 4)
    max_external_per_k = config.get("maxExternalLinksPerK", 2)

    # Calculate max links allowed
    # For content < 1000 words, allow at least 1 link (ceil instead of floor)
    if word_count > 0:
        max_internal = max(1, int((word_count / 1000) * max_internal_per_k))
        max_external = max(1, int((word_count / 1000) * max_external_per_k))
    else:
        max_internal = 0
        max_external = 0

    # Find exclusion zones
    exclusion_zones = find_exclusion_zones(content)

    # Sort links by anchor length (longest first) to handle overlapping anchors
    sorted_links = sorted(links, key=lambda x: len(x.anchor), reverse=True)

    # Track inserted links
    inserted_internal = 0
    inserted_external = 0
    inserted_details = []

    # Process each link
    modified_content = content
    used_positions = set()  # Track positions already used

    for link in sorted_links:
        # Check density limits
        if link.link_type == "internal" and inserted_internal >= max_internal:
            continue
        if link.link_type == "external" and inserted_external >= max_external:
            continue

        # Find all occurrences
        occurrences = find_anchor_occurrences(modified_content, link.anchor, exclusion_zones)

        # Filter out already used positions (to handle overlaps)
        available_occurrences = [pos for pos in occurrences if pos not in used_positions]

        if not available_occurrences:
            continue

        # Apply anchor text rule (for now, just take first occurrence)
        # TODO: Support full anchor rules in future iteration
        positions_to_link = available_occurrences[:1]  # Link first occurrence

        # Insert links from end to start to preserve positions
        for position in sorted(positions_to_link, reverse=True):
            # Find the exact match at this position (preserve original case)
            match = re.search(
                r'\b' + re.escape(link.anchor) + r'\b',
                modified_content[position:position + len(link.anchor) + 20],
                re.IGNORECASE
            )

            if match:
                original_text = match.group(0)

                # Build link HTML
                rel_attr = ""
                if link.link_type == "external":
                    rel_attr = ' rel="noopener noreferrer" target="_blank"'

                link_html = f'<a href="{link.url}"{rel_attr}>{original_text}</a>'

                # Insert link
                start_pos = position + match.start()
                end_pos = position + match.end()
                modified_content = (
                    modified_content[:start_pos] +
                    link_html +
                    modified_content[end_pos:]
                )

                # Track insertion
                used_positions.add(position)
                if link.link_type == "internal":
                    inserted_internal += 1
                else:
                    inserted_external += 1

                inserted_details.append({
                    "anchorText": original_text,
                    "targetUrl": link.url,
                    "linkType": link.link_type,
                    "position": position,
                    "priority": link.priority
                })

    # Build metadata
    metadata = {
        "internalLinksInserted": inserted_internal,
        "externalLinksInserted": inserted_external,
        "totalLinksInserted": inserted_internal + inserted_external,
        "densityPerK": round(
            ((inserted_internal + inserted_external) / (word_count / 1000))
            if word_count > 0 else 0,
            2
        ),
        "internalDensityPerK": round(
            (inserted_internal / (word_count / 1000))
            if word_count > 0 else 0,
            2
        ),
        "externalDensityPerK": round(
            (inserted_external / (word_count / 1000))
            if word_count > 0 else 0,
            2
        ),
        "insertedLinks": inserted_details
    }

    return modified_content, metadata
