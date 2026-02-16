# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Prompt templates v1.0

Initial version of generation prompts:
- System prompt: Global constitution for all tasks
- Outline prompt: Stage 1 - structural skeleton generation
- Section prompt: Stage 2 - content drafting with context continuity
- Metadata prompt: Stage 3 - SEO optimization
"""

from .system import SYSTEM_PROMPT
from .outline import get_outline_prompt
from .section import get_section_prompt
from .metadata import get_metadata_prompt
from .refinement import get_refinement_prompt

__all__ = [
    "SYSTEM_PROMPT",
    "get_outline_prompt",
    "get_section_prompt",
    "get_metadata_prompt",
]
