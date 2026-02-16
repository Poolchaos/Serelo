# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Prompt version management and active prompt accessors.

This module provides:
- Version control for prompt templates
- Centralized access to active prompts
- Easy rollback/experimentation with prompt versions

Directory Structure:
    prompts/
        v1_0/  <- Current active version
            system.py
            outline.py
            section.py
            metadata.py
        v1_1/  <- Future iterations
            ...
        __init__.py  <- This file

Usage:
    from app.prompts import get_system_prompt, get_outline_prompt

    system = get_system_prompt()
    outline = get_outline_prompt(topic, sources, voice)
"""

# Active version configuration
ACTIVE_VERSION = "v1_0"

# Import from active version
if ACTIVE_VERSION == "v1_0":
    from .v1_0.system import SYSTEM_PROMPT
    from .v1_0.outline import get_outline_prompt
    from .v1_0.section import get_section_prompt
    from .v1_0.metadata import get_metadata_prompt
    from .v1_0.refinement import get_refinement_prompt
# Future versions can be added here:
# elif ACTIVE_VERSION == "v1_1":
#     from .v1_1.system import SYSTEM_PROMPT
#     from .v1_1.outline import get_outline_prompt
#     ...


def get_system_prompt() -> str:
    """
    Get the active system prompt (global "constitution").

    Returns:
        System prompt string for all generation tasks
    """
    return SYSTEM_PROMPT


def get_active_version() -> str:
    """
    Get the currently active prompt version.

    Returns:
        Version identifier (e.g., "v1_0")
    """
    return ACTIVE_VERSION


__all__ = [
    "ACTIVE_VERSION",
    "get_system_prompt",
    "get_outline_prompt",
    "get_section_prompt",
    "get_metadata_prompt",
    "get_refinement_prompt",
    "get_active_version",
]
