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
import random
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
        start_position = match.start()
        end_position = match.end()

        # Skip if inside an HTML tag (between < and >)
        # Find the nearest < before this position
        last_open_bracket = content.rfind('<', 0, start_position)
        last_close_bracket = content.rfind('>', 0, start_position)

        # If there's an unclosed < tag before this position, skip it
        if last_open_bracket != -1 and (last_close_bracket == -1 or last_open_bracket > last_close_bracket):
            continue

        # Skip if any part of the match overlaps with an exclusion zone
        # Check if start or end is in a zone, or if the match spans a zone
        overlaps_exclusion = False
        for zone_start, zone_end in exclusion_zones:
            # Check for any overlap between [start_position, end_position) and [zone_start, zone_end)
            if not (end_position <= zone_start or start_position >= zone_end):
                overlaps_exclusion = True
                break

        if overlaps_exclusion:
            continue

        occurrences.append(start_position)

    return occurrences


def select_occurrences_by_rule(
    occurrences: List[int],
    anchor_rule: str = "first"
) -> List[int]:
    """
    Select which occurrences to link based on anchor placement rule.

    Args:
        occurrences: List of positions where anchor text occurs
        anchor_rule: Rule for selecting occurrences
            - "first": Link only the first occurrence (default)
            - "all": Link all occurrences
            - "last": Link only the last occurrence
            - "random": Link one random occurrence
            - "nth:N": Link every Nth occurrence (e.g., "nth:2" links 2nd, 4th, 6th...)

    Returns:
        List of positions to link

    Examples:
        >>> select_occurrences_by_rule([10, 20, 30, 40], "first")
        [10]
        >>> select_occurrences_by_rule([10, 20, 30, 40], "all")
        [10, 20, 30, 40]
        >>> select_occurrences_by_rule([10, 20, 30, 40], "last")
        [40]
        >>> select_occurrences_by_rule([10, 20, 30, 40, 50], "nth:2")
        [20, 40]
    """
    if not occurrences:
        return []

    if anchor_rule == "all":
        return occurrences

    if anchor_rule == "first":
        return occurrences[:1]

    if anchor_rule == "last":
        return occurrences[-1:]

    if anchor_rule == "random":
        return [random.choice(occurrences)]

    if anchor_rule.startswith("nth:"):
        try:
            n = int(anchor_rule.split(":")[1])
            if n < 1:
                return occurrences[:1]  # Fallback to first
            # Select every Nth occurrence (0-indexed, so nth-1, 2n-1, 3n-1...)
            return [occurrences[i] for i in range(n-1, len(occurrences), n)]
        except (ValueError, IndexError):
            return occurrences[:1]  # Fallback to first on error

    # Default: link first
    return occurrences[:1]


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
        config: Optional config dict with:
            - maxInternalLinksPerK: Max internal links per 1000 words
            - maxExternalLinksPerK: Max external links per 1000 words
            - anchorRule: Rule for selecting anchor occurrences ("first", "all", "last", "random", "nth:N")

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

    # Sort links by priority (higher first) only
    # Process in input order within same priority to avoid position shift issues
    sorted_links = sorted(links, key=lambda x: x.priority, reverse=True)

    # Track inserted links
    inserted_internal = 0
    inserted_external = 0
    inserted_details = []

    # PHASE 1: Find ALL occurrences of ALL anchors in the ORIGINAL content
    # This avoids position shift issues when processing multiple anchors
    all_planned_insertions = []  # List of (position, link, original_text)

    for link in sorted_links:
        # Apply anchor placement rule to determine which occurrences to link
        anchor_rule = config.get("anchorRule", "first")

        # Find all occurrences in ORIGINAL content
        initial_occurrences = find_anchor_occurrences(content, link.anchor, exclusion_zones)

        if not initial_occurrences:
            continue

        # Select which occurrences to link based on rule
        if anchor_rule == "all":
            selected_positions = initial_occurrences
        elif anchor_rule.startswith("nth:"):
            selected_positions = select_occurrences_by_rule(initial_occurrences, anchor_rule)
        else:
            # first, last, random
            selected_positions = select_occurrences_by_rule(initial_occurrences, anchor_rule)

        # For each selected position, find the exact match and plan insertion
        for position in selected_positions:
            # Find the exact match at this position (preserve original case)
            match = re.search(
                r'\b' + re.escape(link.anchor) + r'\b',
                content[position:position + len(link.anchor) + 20],
                re.IGNORECASE
            )

            if match:
                original_text = match.group(0)
                actual_start = position + match.start()
                actual_end = position + match.end()

                # Plan this insertion
                all_planned_insertions.append({
                    'position': actual_start,
                    'end_position': actual_end,
                    'link': link,
                    'original_text': original_text
                })

    # PHASE 2: Sort insertions by position (reverse order) and apply them
    # Inserting from end to start avoids position shifts affecting earlier positions
    all_planned_insertions.sort(key=lambda x: x['position'], reverse=True)

    # Apply density limits while inserting
    modified_content = content

    for insertion in all_planned_insertions:
        link = insertion['link']

        # Check density limits
        if link.link_type == "internal" and inserted_internal >= max_internal:
            continue
        if link.link_type == "external" and inserted_external >= max_external:
            continue

        # Build link HTML
        rel_attr = ""
        if link.link_type == "external":
            rel_attr = ' rel="noopener noreferrer" target="_blank"'

        link_html = f'<a href="{link.url}"{rel_attr}>{insertion["original_text"]}</a>'

        # Insert link (positions are from original content, but we're going reverse so they remain valid)
        start_pos = insertion['position']
        end_pos = insertion['end_position']
        modified_content = (
            modified_content[:start_pos] +
            link_html +
            modified_content[end_pos:]
        )

        # Track insertion
        if link.link_type == "internal":
            inserted_internal += 1
        else:
            inserted_external += 1

        inserted_details.append({
            "anchorText": insertion['original_text'],
            "targetUrl": link.url,
            "linkType": link.link_type,
            "position": start_pos,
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
