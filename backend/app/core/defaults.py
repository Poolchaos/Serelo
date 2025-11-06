# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Default configuration values for content generation."""

# Channel-based default word counts
CHANNEL_DEFAULTS = {
    "blog": 1200,
    "linkedin": 300,
    "twitter": 200,
    "facebook": 250,
    "instagram": 150,
}

# Legacy length preset mappings (for backward compatibility)
LENGTH_PRESET_DEFAULTS = {
    "snippet": 400,     # Mid-point of 300-500
    "feature": 1000,    # Mid-point of 800-1200
    "deep-dive": 1750,  # Mid-point of 1500-2000
    "pillar": 3000,     # Mid-point of 2500-3500
    "medium": 1000,     # Alias for feature
    "long": 1750,       # Alias for deep-dive
    "short": 400,       # Alias for snippet
}


def get_default_word_count(
    channel: str = "blog",
    target_length: str = None,
    project_default: int = None
) -> int:
    """
    Get default target word count based on priority:
    1. Project-specific default (future feature)
    2. Legacy target_length preset (backward compatibility)
    3. Channel-based default

    Args:
        channel: Content channel (blog, linkedin, twitter, etc.)
        target_length: Legacy length preset (snippet, feature, deep-dive, pillar)
        project_default: User's project-specific default word count (future)

    Returns:
        Default word count for content generation
    """
    # Priority 1: Project-specific default (not yet implemented)
    if project_default and isinstance(project_default, int) and project_default > 0:
        return project_default

    # Priority 2: Legacy length preset (backward compatibility)
    if target_length and target_length in LENGTH_PRESET_DEFAULTS:
        return LENGTH_PRESET_DEFAULTS[target_length]

    # Priority 3: Channel-based default
    return CHANNEL_DEFAULTS.get(channel, CHANNEL_DEFAULTS["blog"])


def get_word_count_range(target_word_count: int, tolerance: float = 0.20) -> tuple[int, int]:
    """
    Calculate acceptable word count range with tolerance.

    Args:
        target_word_count: Target word count
        tolerance: Acceptable deviation (default 20%)

    Returns:
        Tuple of (min_words, max_words)
    """
    min_words = int(target_word_count * (1 - tolerance))
    max_words = int(target_word_count * (1 + tolerance))
    return (min_words, max_words)
