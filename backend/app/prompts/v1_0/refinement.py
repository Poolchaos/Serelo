# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Refinement prompt - SEO-driven content refinement.

When auto-SEO analysis detects quality issues (score < 80), this prompt
instructs the LLM to refine the content to address specific SEO deficiencies
while preserving the original structure and meaning.

Applied as an optional post-generation refinement pass (up to 2 attempts).
"""

from typing import List


def get_refinement_prompt(
    content: str,
    title: str,
    target_keyword: str,
    overall_score: float,
    readability_score: float,
    keyword_score: float,
    keyword_density: float,
    reading_level: str,
    recommendations: List[str],
    warnings: List[str],
    voice: str = "Professional",
) -> str:
    """
    Build a targeted refinement prompt based on specific SEO issues.

    The prompt instructs the LLM to fix only the flagged issues while
    preserving the content's structure, facts, and overall meaning.

    Args:
        content: Full markdown content to refine
        title: Post title
        target_keyword: The focus keyword for SEO
        overall_score: Current overall SEO score (0-100)
        readability_score: Current readability score (0-100)
        keyword_score: Current keyword score (0-100)
        keyword_density: Current keyword density percentage
        reading_level: Current reading level string
        recommendations: List of recommendation strings from SEO analysis
        warnings: List of warning strings from SEO analysis
        voice: Voice preset to maintain during refinement

    Returns:
        Refinement prompt string
    """
    # Build specific issue descriptions
    issues = []

    if readability_score < 75:
        issues.append(
            f"**Readability ({readability_score:.0f}/100 — {reading_level})**: "
            f"The content is difficult to read. Improve it by:"
            f"\n     a) Breaking sentences longer than 25 words into two shorter sentences."
            f"\n     b) Using active voice: 'The team built X' not 'X was built by the team'"
            f"\n     c) One idea per sentence. No semicolons joining two thoughts."
            f"\n     d) Keep paragraphs to 2-4 sentences maximum."
            f"\n     Note: Domain-specific terms (e.g. 'implementation', 'infrastructure') are acceptable "
            f"when they add precision. Focus on sentence structure, not vocabulary."
        )

    if keyword_density > 4.0:
        issues.append(
            f"**Keyword Stuffing ({keyword_density:.2f}% density)**: "
            f"The keyword \"{target_keyword}\" appears too frequently. "
            f"Reduce usage to 1-3% density by replacing some instances with synonyms, "
            f"related terms, or pronouns. The content should read naturally — not like it was "
            f"written for a search engine."
        )
    elif keyword_density < 0.5 and keyword_score < 70:
        issues.append(
            f"**Low Keyword Presence ({keyword_density:.2f}% density)**: "
            f"The keyword \"{target_keyword}\" doesn't appear enough. "
            f"Naturally incorporate it 2-4 more times, especially in the first paragraph "
            f"and at least one subheading. Target 1-2% density."
        )

    # Add any additional recommendations from the analyzer
    if recommendations:
        for rec in recommendations[:3]:  # Limit to top 3
            issues.append(f"**Recommendation**: {rec}")

    if warnings:
        for warn in warnings[:2]:  # Limit to top 2
            issues.append(f"**Warning**: {warn}")

    issues_text = "\n".join(f"  {i+1}. {issue}" for i, issue in enumerate(issues))

    return f"""You are refining an existing blog post to improve its SEO quality score. The content has been analyzed and scored {overall_score:.0f}/100, which is below our quality threshold of 80.

**TITLE**: {title}
**FOCUS KEYWORD**: {target_keyword}
**VOICE**: {voice}

**ISSUES TO FIX**:
{issues_text}

**CRITICAL RULES FOR REFINEMENT**:
1. **Preserve Structure**: Keep ALL headings (H1, H2, H3) exactly as they are. Do not add, remove, or rename sections.
2. **Preserve Facts**: Do NOT change any facts, statistics, examples, or claims. Only rephrase for clarity and readability.
3. **Preserve Length**: The refined version should be within ±5% of the original word count. Do not significantly shorten or pad the content.
4. **Natural Flow**: All changes must read naturally. The refinement should be invisible to readers — it should feel like the original was simply well-written.
5. **Maintain Voice**: Keep the {voice} tone throughout. Do not shift register.
6. **Markdown Format**: Return ONLY the refined Markdown content. No explanations, comments, or metadata — just the article.
7. **No Code Fences**: Do NOT wrap your response in ``` or ```markdown. Return raw Markdown directly.

**ORIGINAL CONTENT TO REFINE**:

{content}"""
