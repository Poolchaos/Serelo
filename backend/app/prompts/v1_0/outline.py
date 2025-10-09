"""
Outline generation prompt - Stage 1 of the generation pipeline.

Creates the structural skeleton (H1, H2s, optional H3s) that guides section drafting.
"""


def get_outline_prompt(
    topic: str,
    sources: list[dict],
    voice: str,
) -> str:
    """
    Generate prompt for Stage 1: Outline generation.

    Creates a comprehensive prompt that:
    - Provides topic and source context
    - Specifies voice preset
    - Requests structured JSON output
    - Enforces maximum 10 H2 sections (APPROVED cost control)

    Args:
        topic: User-specified post topic/title
        sources: List of source dicts with 'title' and 'content' keys
        voice: Voice preset (Professional, Casual, Witty, Technical)

    Returns:
        Formatted prompt string for LLM
    """
    # Format source materials for context
    sources_text = "\n\n".join([
        f"**Source {i+1}: {src['title']}**\n{src['content']}"
        for i, src in enumerate(sources)
    ])

    prompt = f"""Generate a detailed outline for a blog post on the following topic:

**Topic**: {topic}

**Voice**: {voice}

**Source Materials**:
{sources_text}

**Instructions**:
1. Analyze the provided source materials carefully
2. Create a comprehensive outline with:
   - One H1 title (engaging, SEO-friendly, 50-70 characters)
   - 3-10 H2 sections (MAXIMUM 10 due to cost controls)
   - Optional H3 subsections under H2s if needed for complex topics
3. Ensure outline flows logically and covers key points from sources
4. Adapt tone/style to match the specified voice preset

**IMPORTANT**: If source materials are insufficient (too short, irrelevant to topic, lacking depth), respond ONLY with:
```
[NEEDS_INPUT]
```

**Output Format** (valid JSON):
```json
{{
  "h1": "Main Title Here",
  "sections": [
    {{
      "h2": "First Section Heading",
      "h3s": ["Optional Subsection 1", "Optional Subsection 2"]
    }},
    {{
      "h2": "Second Section Heading",
      "h3s": []
    }}
  ]
}}
```

**Rules**:
- Maximum 10 H2 sections (enforce strictly)
- H2 headings should be 3-8 words
- H3 headings should be 2-6 words
- Headings should be descriptive, not clickbait
- No markdown formatting in JSON (plain text only)

Generate the outline now."""

    return prompt
