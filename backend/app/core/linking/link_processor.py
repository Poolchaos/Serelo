# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Core link processing engine for automatic link insertion.

This module provides the main functionality for:
1. Extracting link opportunities from generated content
2. Matching opportunities against the Link Library
3. Enforcing density limits (min/max per 1000 words)
4. Inserting HTML links with proper attributes
5. Generating link metadata for analytics
"""
import re
import logging
from typing import List, Dict, Tuple, Optional
from urllib.parse import urlparse

from app.schemas.linking import (
    LinkingConfiguration,
    LinkMetadata,
    LinkOpportunity,
    InsertedLink,
)
from app.models.internal_link import InternalLink, LinkPriority

logger = logging.getLogger(__name__)


def extract_link_opportunities(content: str) -> List[Dict]:
    """
    Extract potential link opportunities from content.

    Analyzes the markdown content to identify:
    - Technical terms and phrases (2-5 words)
    - Existing headers and emphasis
    - Context-rich sentences for link placement

    Args:
        content: Markdown content to analyze

    Returns:
        List of opportunities with topic, context, and position

    Example:
        >>> opportunities = extract_link_opportunities("OAuth 2.0 is an authorization framework...")
        >>> opportunities[0]
        {
            'topic': 'OAuth 2.0',
            'context': 'OAuth 2.0 is an authorization framework that enables applications...',
            'position': 0,
            'char_index': 0
        }
    """
    opportunities = []

    # Remove code blocks to avoid linking inside code
    content_no_code = re.sub(r'```[\s\S]*?```', '', content)
    content_no_code = re.sub(r'`[^`]+`', '', content_no_code)

    # Split into sentences for context
    sentences = re.split(r'(?<=[.!?])\s+', content_no_code)

    char_position = 0
    for sentence in sentences:
        if not sentence.strip():
            char_position += len(sentence)
            continue

        # Find potential anchor text patterns (2-5 word technical phrases)
        # Look for capitalized terms, technical jargon, noun phrases
        patterns = [
            r'\b[A-Z][a-zA-Z0-9\s]{2,40}\b',  # Capitalized terms (e.g., "OAuth 2.0", "API Security")
            r'\b(?:API|HTTP|REST|JSON|XML|SQL|NoSQL|JWT|OAuth|CORS|XSS|CSRF)\b[a-zA-Z0-9\s]{0,30}',  # Tech terms
            r'\b[a-z]+(?:\s+[a-z]+){1,4}\b(?=\s+(?:is|are|can|should|will))',  # Noun phrases before verbs
        ]

        for pattern in patterns:
            matches = re.finditer(pattern, sentence, re.IGNORECASE)
            for match in matches:
                topic = match.group().strip()

                # Filter out too short or too long matches
                word_count = len(topic.split())
                if word_count < 2 or word_count > 5:
                    continue

                # Filter out common stop phrases
                stop_phrases = ['in this', 'at the', 'for the', 'of the', 'with the', 'to the']
                if any(topic.lower().startswith(stop) for stop in stop_phrases):
                    continue

                # Calculate position in original content
                sentence_start = content.find(sentence, char_position)
                if sentence_start == -1:
                    continue

                topic_start = sentence_start + match.start()

                opportunities.append({
                    'topic': topic,
                    'context': sentence[:200],  # First 200 chars of sentence
                    'position': len(opportunities),  # Sequential position
                    'char_index': topic_start,  # Character position in content
                })

        char_position += len(sentence)

    # Remove duplicates (same topic mentioned multiple times)
    seen_topics = set()
    unique_opportunities = []
    for opp in opportunities:
        topic_lower = opp['topic'].lower()
        if topic_lower not in seen_topics:
            seen_topics.add(topic_lower)
            unique_opportunities.append(opp)

    logger.info(f"Extracted {len(unique_opportunities)} unique link opportunities from content")
    return unique_opportunities


def match_link_library(
    opportunities: List[Dict],
    link_library: List[InternalLink],
    enable_internal: bool = True,
    enable_external: bool = True
) -> List[Dict]:
    """
    Match link opportunities against the Link Library.

    For each opportunity, finds the best matching link from the library
    based on anchor text similarity. Prioritizes high-priority links.

    Args:
        opportunities: List of extracted opportunities
        link_library: List of InternalLink objects from database
        enable_internal: Whether to include internal links
        enable_external: Whether to include external links

    Returns:
        List of matched opportunities with selected link and anchor text

    Example:
        >>> matched = match_link_library(opportunities, link_library)
        >>> matched[0]
        {
            'topic': 'OAuth 2.0',
            'matched_link': InternalLink(...),
            'selected_anchor': 'OAuth 2.0',
            'is_external': False,
            ...
        }
    """
    matched_opportunities = []

    # Separate internal and external links
    internal_links = []
    external_links = []

    for link in link_library:
        # Determine if external based on URL
        is_external = bool(urlparse(link.target_url).scheme)

        if is_external and enable_external:
            external_links.append(link)
        elif not is_external and enable_internal:
            internal_links.append(link)

    # Sort by priority (high first)
    priority_order = {LinkPriority.HIGH: 0, LinkPriority.MEDIUM: 1, LinkPriority.LOW: 2}
    internal_links.sort(key=lambda x: priority_order.get(x.priority, 3))
    external_links.sort(key=lambda x: priority_order.get(x.priority, 3))

    all_links = internal_links + external_links

    for opp in opportunities:
        topic = opp['topic'].lower()
        best_match = None
        best_anchor = None
        best_score = 0

        for link in all_links:
            for anchor in link.anchor_texts:
                anchor_lower = anchor.lower()

                # Exact match (highest score)
                if topic == anchor_lower:
                    score = 100
                # Topic contains anchor
                elif anchor_lower in topic:
                    score = 80
                # Anchor contains topic
                elif topic in anchor_lower:
                    score = 70
                # Word overlap
                else:
                    topic_words = set(topic.split())
                    anchor_words = set(anchor_lower.split())
                    overlap = len(topic_words & anchor_words)
                    if overlap > 0:
                        score = (overlap / max(len(topic_words), len(anchor_words))) * 60
                    else:
                        score = 0

                if score > best_score:
                    best_score = score
                    best_match = link
                    best_anchor = anchor

        # Only include matches with reasonable confidence (score >= 70)
        if best_match and best_score >= 70:
            is_external = bool(urlparse(best_match.target_url).scheme)

            matched_opportunities.append({
                **opp,
                'matched_link': best_match,
                'selected_anchor': best_anchor,
                'is_external': is_external,
                'match_score': best_score,
                'priority': best_match.priority,
            })

    logger.info(
        f"Matched {len(matched_opportunities)} of {len(opportunities)} opportunities "
        f"({len(matched_opportunities)/max(len(opportunities), 1)*100:.1f}%)"
    )
    return matched_opportunities


def enforce_density_limits(
    matched_opportunities: List[Dict],
    word_count: int,
    config: LinkingConfiguration
) -> Tuple[List[Dict], List[str]]:
    """
    Enforce density limits (min/max per 1000 words).

    Applies hard caps on the number of internal and external links
    based on the configured density limits. Prioritizes high-priority
    links when limits are exceeded.

    Args:
        matched_opportunities: List of matched opportunities
        word_count: Total word count of content
        config: LinkingConfiguration with density limits

    Returns:
        Tuple of (selected_opportunities, warnings)

    Example:
        >>> selected, warnings = enforce_density_limits(matched, 1500, config)
        >>> len(selected)  # Limited by density caps
        6
        >>> warnings
        ['External link density capped at 2 links (max: 2 per 1000 words)']
    """
    warnings = []

    # Calculate max allowed links based on word count
    k_words = word_count / 1000.0

    max_internal = int(config.internal_links_per_k['max'] * k_words)
    max_external = int(config.external_links_per_k['max'] * k_words)
    min_internal = int(config.internal_links_per_k['min'] * k_words)
    min_external = int(config.external_links_per_k['min'] * k_words)

    # Separate internal and external opportunities
    internal_opps = [opp for opp in matched_opportunities if not opp['is_external']]
    external_opps = [opp for opp in matched_opportunities if opp['is_external']]

    # Sort by priority and match score
    priority_order = {LinkPriority.HIGH: 0, LinkPriority.MEDIUM: 1, LinkPriority.LOW: 2}
    internal_opps.sort(key=lambda x: (priority_order.get(x['priority'], 3), -x['match_score']))
    external_opps.sort(key=lambda x: (priority_order.get(x['priority'], 3), -x['match_score']))

    # Apply hard caps
    selected_internal = internal_opps[:max_internal] if max_internal > 0 else []
    selected_external = external_opps[:max_external] if max_external > 0 else []

    # Generate warnings
    if len(internal_opps) > max_internal:
        warnings.append(
            f"Internal link density capped at {max_internal} links "
            f"(max: {config.internal_links_per_k['max']} per 1000 words)"
        )

    if len(external_opps) > max_external:
        warnings.append(
            f"External link density capped at {max_external} links "
            f"(max: {config.external_links_per_k['max']} per 1000 words)"
        )

    # Warn if below minimum
    if len(selected_internal) < min_internal:
        warnings.append(
            f"Only {len(selected_internal)} internal links inserted "
            f"(min: {min_internal} for {word_count} words)"
        )

    if len(selected_external) < min_external:
        warnings.append(
            f"Only {len(selected_external)} external links inserted "
            f"(min: {min_external} for {word_count} words)"
        )

    selected_opportunities = selected_internal + selected_external

    logger.info(
        f"Density enforcement: {len(selected_internal)} internal, "
        f"{len(selected_external)} external links selected "
        f"(word count: {word_count}, limits: {max_internal}/{max_external})"
    )

    return selected_opportunities, warnings


def insert_links_into_content(
    content: str,
    selected_opportunities: List[Dict]
) -> Tuple[str, List[InsertedLink]]:
    """
    Insert HTML links into markdown content.

    Replaces the matched anchor text with proper HTML <a> tags.
    Adds rel="noopener noreferrer" for external links.

    Args:
        content: Original markdown content
        selected_opportunities: Opportunities to insert as links

    Returns:
        Tuple of (modified_content, inserted_links_metadata)

    Example:
        >>> content = "OAuth 2.0 is an authorization framework..."
        >>> modified, links = insert_links_into_content(content, opportunities)
        >>> modified
        '<a href="/guides/oauth">OAuth 2.0</a> is an authorization framework...'
    """
    # Sort by character position (reverse order to maintain positions)
    sorted_opps = sorted(selected_opportunities, key=lambda x: x['char_index'], reverse=True)

    modified_content = content
    inserted_links = []

    for opp in sorted_opps:
        anchor_text = opp['selected_anchor']
        target_url = opp['matched_link'].target_url
        char_index = opp['char_index']
        is_external = opp['is_external']

        # Build HTML link
        rel_attr = ' rel="noopener noreferrer"' if is_external else ''
        html_link = f'<a href="{target_url}"{rel_attr}>{anchor_text}</a>'

        # Find and replace the anchor text at the specific position
        # We need to find the exact match near the char_index
        search_start = max(0, char_index - 10)
        search_end = min(len(modified_content), char_index + len(opp['topic']) + 10)
        search_area = modified_content[search_start:search_end]

        # Try to find exact match in the area
        topic_pos = search_area.find(opp['topic'])
        if topic_pos != -1:
            actual_pos = search_start + topic_pos
            topic_len = len(opp['topic'])

            # Replace the topic with the HTML link
            modified_content = (
                modified_content[:actual_pos] +
                html_link +
                modified_content[actual_pos + topic_len:]
            )

            # Record inserted link metadata
            inserted_links.append(InsertedLink(
                anchor_text=anchor_text,
                target_url=target_url,
                link_type="external" if is_external else "internal",
                position=actual_pos,
                priority=opp['priority'].value if isinstance(opp['priority'], LinkPriority) else opp['priority']
            ))
        else:
            logger.warning(f"Could not find exact match for '{opp['topic']}' at position {char_index}")

    # Reverse to get chronological order
    inserted_links.reverse()

    logger.info(f"Inserted {len(inserted_links)} links into content")
    return modified_content, inserted_links


def process_link_opportunities(
    content: str,
    word_count: int,
    link_library: List[InternalLink],
    config: LinkingConfiguration
) -> Tuple[str, LinkMetadata]:
    """
    Main orchestration function for automatic link insertion.

    This is the primary entry point for the linking system. It:
    1. Extracts link opportunities from content
    2. Matches opportunities against Link Library
    3. Enforces density limits
    4. Inserts HTML links with proper attributes
    5. Generates comprehensive metadata

    Args:
        content: Markdown content to process
        word_count: Total word count of content
        link_library: List of InternalLink objects from database
        config: LinkingConfiguration with density and enable settings

    Returns:
        Tuple of (modified_content, link_metadata)

    Example:
        >>> modified, metadata = process_link_opportunities(
        ...     content="OAuth 2.0 is an authorization framework...",
        ...     word_count=1200,
        ...     link_library=[link1, link2, link3],
        ...     config=LinkingConfiguration(...)
        ... )
        >>> metadata.internal_links_inserted
        3
        >>> metadata.density_per_k
        2.5
    """
    logger.info(
        f"Starting link processing: {word_count} words, "
        f"{len(link_library)} links in library, "
        f"internal={config.enable_internal_linking}, "
        f"external={config.enable_external_linking}"
    )

    # Check if linking is disabled
    if not config.enable_internal_linking and not config.enable_external_linking:
        logger.info("Both internal and external linking disabled, skipping")
        return content, LinkMetadata(
            warnings=["Linking disabled in configuration"]
        )

    # Step 1: Extract opportunities
    opportunities = extract_link_opportunities(content)

    if not opportunities:
        logger.info("No link opportunities found in content")
        return content, LinkMetadata(
            opportunities_found=0,
            warnings=["No link opportunities identified in content"]
        )

    # Step 2: Match against Link Library
    matched = match_link_library(
        opportunities,
        link_library,
        enable_internal=config.enable_internal_linking,
        enable_external=config.enable_external_linking
    )

    if not matched:
        logger.info("No opportunities matched in Link Library")
        return content, LinkMetadata(
            opportunities_found=len(opportunities),
            opportunities_matched=0,
            warnings=[f"{len(opportunities)} opportunities found but none matched in Link Library"]
        )

    # Step 3: Enforce density limits
    selected, warnings = enforce_density_limits(matched, word_count, config)

    if not selected:
        logger.info("No links selected after density enforcement")
        return content, LinkMetadata(
            opportunities_found=len(opportunities),
            opportunities_matched=len(matched),
            warnings=warnings + ["No links selected after applying density limits"]
        )

    # Step 4: Insert links into content
    modified_content, inserted_links = insert_links_into_content(content, selected)

    # Step 5: Calculate statistics
    internal_count = sum(1 for link in inserted_links if link.link_type == "internal")
    external_count = sum(1 for link in inserted_links if link.link_type == "external")

    k_words = word_count / 1000.0
    total_density = (internal_count + external_count) / k_words if k_words > 0 else 0
    internal_density = internal_count / k_words if k_words > 0 else 0
    external_density = external_count / k_words if k_words > 0 else 0

    # Generate metadata
    metadata = LinkMetadata(
        internal_links_inserted=internal_count,
        external_links_inserted=external_count,
        density_per_k=round(total_density, 2),
        internal_density_per_k=round(internal_density, 2),
        external_density_per_k=round(external_density, 2),
        opportunities_found=len(opportunities),
        opportunities_matched=len(matched),
        inserted_links=inserted_links,
        warnings=warnings
    )

    logger.info(
        f"Link processing complete: {internal_count} internal, {external_count} external links inserted "
        f"(density: {total_density:.2f} per 1000 words)"
    )

    return modified_content, metadata
