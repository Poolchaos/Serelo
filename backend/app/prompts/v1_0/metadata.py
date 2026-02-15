# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Metadata generation prompt - Stage 3 of the generation pipeline.

Creates SEO-optimized metadata (title, meta description, URL slug) from draft content.
"""


def get_metadata_prompt(full_draft: str) -> str:
    """
    Generate prompt for Stage 3: SEO metadata generation.

    Creates a prompt for extracting/generating metadata from completed draft:
    - SEO title (50-60 characters, keyword-optimized)
    - Meta description (150-160 characters, compelling)
    - URL slug (lowercase, hyphenated, 3-8 words)

    Uses temperature=0.2 (APPROVED) for deterministic, consistent results.

    Args:
        full_draft: Complete Markdown content of the post

    Returns:
        Formatted prompt string for LLM
    """
    # Truncate draft if extremely long (to stay within token limits)
    if len(full_draft) > 8000:
        full_draft = full_draft[:8000] + "\n\n[... content truncated for brevity ...]"

    prompt = f"""You are a structured-output generator. Your ONLY job is to return valid JSON.

OUTPUT RULES (CRITICAL):
- Return JSON only; no explanations, no markdown, no code fences, no backticks
- Your reply must START with "{{" and END with "}}"
- Keys exactly as specified; do not add or rename keys
- Use null for unknown scalars
- Do not include trailing commas; ensure valid UTF-8
- Be literal; temperature 0; no stylistic variation

TASK: Generate SEO metadata for this blog post content.

CONTENT:
{full_draft}

OUTPUT SCHEMA (return exactly these keys):
- seo_title: string (50-60 chars, max 70, includes primary keyword, title case)
- meta_description: string (150-160 chars, max 165, enticing, ends with period)
- url_slug: string (3-8 words, lowercase-hyphenated, keyword-rich, no special chars)
- focus_keyword: string (1-4 words, the single most important keyword/phrase the post targets)

CONSTRAINTS:
- SEO Title: Click-worthy but accurate, primary keyword present
- Meta Description: Highlights value proposition, calls to action
- URL Slug: Readable, concise, SEO-friendly (only a-z, 0-9, hyphens)
- Focus Keyword: The primary keyword/phrase the entire article is optimized for. Must appear in the title and meta description.

VALIDATION INSTRUCTION:
Before responding, verify your output against the schema requirements. If invalid, regenerate silently.

VALID OUTPUT EXAMPLE (no code fences):
{{"seo_title":"How to Learn Python: Complete Beginner Guide","meta_description":"Master Python programming with our step-by-step guide. Learn syntax, libraries, and best practices. Perfect for beginners starting today.","url_slug":"how-to-learn-python-beginners-guide","focus_keyword":"learn Python"}}

Your response must be pure JSON starting with {{ and ending with }}. Generate now."""

    return prompt
