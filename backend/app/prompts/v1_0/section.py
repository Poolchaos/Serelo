"""
Section drafting prompt - Stage 2 of the generation pipeline.

Generates content for individual sections with context continuity.
"""


def get_section_prompt(
    heading: str,
    heading_level: str,
    sources: list[dict],
    voice: str,
    previous_context: str | None = None,
    target_length: str = "medium",
) -> str:
    """
    Generate prompt for Stage 2: Section content drafting.

    Creates a targeted prompt for drafting a single section:
    - Provides heading and level (H2 or H3)
    - Supplies source materials for grounding
    - Includes previous section context for continuity
    - Enforces voice consistency
    - Guides word count based on target length

    Args:
        heading: Section heading text (e.g., "What is Python?")
        heading_level: Heading level ("H2" or "H3")
        sources: List of source dicts with 'title' and 'content' keys
        voice: Voice preset (Professional, Casual, Witty, Technical)
        previous_context: Content from previous sections for flow continuity
        target_length: Target length preset (snippet/feature/deep-dive/pillar)

    Returns:
        Formatted prompt string for LLM
    """
    # Map target length to word counts
    length_config = {
        "snippet": {"words": "100-150"},
        "feature": {"words": "200-300"},
        "deep-dive": {"words": "300-400"},
        "pillar": {"words": "350-500"},
    }
    config = length_config.get(target_length, length_config["feature"])
    # Format source materials (if available)
    if sources and len(sources) > 0:
        sources_text = "\n\n".join([
            f"**Source {i+1}: {src['title']}**\n{src['content']}"
            for i, src in enumerate(sources)
        ])
        sources_instruction = """2. Ground ALL content in provided source materials (no hallucinations)"""
        insufficient_check = """
**IMPORTANT**: If source materials lack sufficient information for this specific section, respond ONLY with:
```
[NEEDS_INPUT]
```"""
        sources_section = f"""**Source Materials**:
{sources_text}"""
    else:
        # Brief-first generation: No sources
        sources_instruction = """2. Use your knowledge to provide accurate, valuable information"""
        insufficient_check = ""
        sources_section = """**Source Materials**: None (use your knowledge)"""

    # Include previous context if available
    context_section = ""
    if previous_context:
        context_section = f"""
**Previous Section Context** (for flow continuity):
{previous_context}

(Write this section to flow naturally from the above content. Avoid redundancy but maintain narrative coherence.)
"""

    prompt = f"""Draft content for the following section heading:

**Heading**: {heading}
**Level**: {heading_level}
**Voice**: {voice}

{sources_section}
{context_section}
**Instructions**:
1. Write comprehensive, engaging content for this section
{sources_instruction}
3. Match the specified voice preset:
   - Professional: Formal, authoritative, third-person
   - Casual: Conversational, friendly, second-person
   - Witty: Playful, clever, light humor
   - Technical: Precise, detailed, code examples
4. Target {config["words"]} words for this section
5. Use Markdown formatting (bold, italics, lists, code blocks)
6. Include the heading as a Markdown header (## for H2, ### for H3)
{insufficient_check}

**Output Format** (Markdown):
Return ONLY the Markdown content for this section, starting with the heading. Do NOT wrap your response in code fences. Example:

## What is Python?

Python is a high-level, interpreted programming language known for its simplicity and readability...

**Key Features:**
- Simple syntax
- Extensive libraries
- Cross-platform support

Python was created by Guido van Rossum in 1991...

**Rules**:
- Start with the heading (## or ###)
- No explanatory text outside the Markdown content
- No code fences around the content (```markdown is forbidden)
- Natural, readable prose (not bullet-point lists unless appropriate)
- Cite specific facts/statistics from sources when available

Draft the section now."""

    return prompt
