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

    prompt = f"""Generate SEO-optimized metadata for the following blog post:

**Full Draft Content**:
```markdown
{full_draft}
```

**Instructions**:
1. Analyze the content to understand the main topic, key points, and target audience
2. Generate three metadata fields optimized for search engines:
   - **SEO Title**: 50-60 characters, compelling, includes primary keyword
   - **Meta Description**: 150-160 characters, enticing, calls to action
   - **URL Slug**: 3-8 words, lowercase, hyphenated, keyword-rich

**Quality Standards**:
- **SEO Title**: Should be click-worthy but accurate. Include primary keyword naturally. Use title case.
- **Meta Description**: Should entice clicks from search results. Highlight key benefit/value. End with period.
- **URL Slug**: Should be readable, concise, and keyword-focused. Use only lowercase letters, numbers, and hyphens.

**Character Limits** (STRICT):
- SEO Title: 50-60 characters (hard limit: 70)
- Meta Description: 150-160 characters (hard limit: 165)
- URL Slug: 20-60 characters

**Output Format** (valid JSON):
```json
{{
  "seo_title": "How to Learn Python: A Beginner's Complete Guide",
  "meta_description": "Master Python programming with our step-by-step guide. Learn syntax, libraries, and best practices. Perfect for beginners. Start coding today!",
  "url_slug": "how-to-learn-python-beginners-guide"
}}
```

**Rules**:
- Return ONLY valid JSON (no explanatory text)
- All fields are required (no empty strings)
- Respect character limits strictly
- URL slug: only lowercase, hyphens, no special characters
- No markdown formatting in JSON values

Generate the metadata now."""

    return prompt
