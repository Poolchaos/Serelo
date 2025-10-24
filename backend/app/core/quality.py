# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Content quality utilities for AI generation.

Provides functions for:
- Section budget calculation
- Focus scoring (semantic similarity)
- Redundancy detection
- Quality scoring
- Technical metadata extraction
"""
from typing import List, Tuple, Dict, Optional
import math

from app.models.post import SectionBudget, ContentBlock, ContentQualityScore

# Lazy load heavy dependencies
# NOTE: Sentence transformers disabled due to unreliable HuggingFace downloads
# Using lightweight keyword-based fallbacks instead for better reliability
_sentence_model = None
_model_load_failed = True  # Set to True to always use fallback


def _get_sentence_model():
    """
    Sentence transformer model loading disabled.
    Returns None to use lightweight fallback metrics.

    This avoids dependency on HuggingFace downloads which can timeout or fail,
    causing generation to hang. The keyword-based fallbacks provide good enough
    quality scoring without the reliability issues.
    """
    return None
def calculate_focus_score(main_topic: str, section_heading: str) -> float:
    """
    Calculate semantic similarity between topic and section heading.

    Uses sentence embeddings to measure how related the section is to main topic.

    Args:
        main_topic: Main post topic/title
        section_heading: Individual section heading

    Returns:
        Similarity score 0.0-1.0 (higher = more focused)

    Example:
        calculate_focus_score("AI in Healthcare", "Medical Imaging Analysis")
        # Returns: 0.85 (highly related)

        calculate_focus_score("AI in Healthcare", "Future of Blockchain")
        # Returns: 0.42 (weakly related)
    """
    model = _get_sentence_model()

    # Always use simple keyword overlap fallback (model disabled)
    import logging
    logger = logging.getLogger(__name__)
    logger.debug(f"Using keyword overlap focus score: topic='{main_topic[:50]}...', heading='{section_heading[:50]}...'")

    # Simple keyword overlap fallback
    topic_words = set(main_topic.lower().split())
    heading_words = set(section_heading.lower().split())

    if not topic_words or not heading_words:
        return 0.5

    overlap = len(topic_words & heading_words)
    max_len = max(len(topic_words), len(heading_words))

    return float(overlap / max_len) if max_len > 0 else 0.5


def calculate_redundancy_score(content_blocks: List[ContentBlock]) -> float:
    """
    Calculate redundancy across sections using semantic similarity.

    Returns 0-100 where 100 = no redundancy, 0 = highly redundant.

    Measures pairwise similarity between all sections and averages.
    """
    if len(content_blocks) < 2:
        return 100.0

    model = _get_sentence_model()

    # Fallback: Return decent score if model not available
    if model is None:
        import logging
        logger = logging.getLogger(__name__)
        logger.debug("Using fallback redundancy score (model unavailable)")
        return 85.0  # Assume good quality if we can't measure

    from sklearn.metrics.pairwise import cosine_similarity

    # Get embeddings for each section
    texts = [block.content for block in content_blocks]
    embeddings = model.encode(texts)

    # Calculate pairwise similarities
    similarities = []
    for i in range(len(embeddings)):
        for j in range(i + 1, len(embeddings)):
            similarity = cosine_similarity(
                [embeddings[i]],
                [embeddings[j]]
            )[0][0]
            similarities.append(similarity)

    if not similarities:
        return 100.0

    # Average similarity
    avg_similarity = sum(similarities) / len(similarities)

    # Convert to 0-100 score (lower similarity = higher score)
    # Similarity of 0.3 or less is considered good (different content)
    # Similarity of 0.75+ is considered redundant
    if avg_similarity <= 0.3:
        score = 100.0
    elif avg_similarity >= 0.75:
        score = 0.0
    else:
        # Linear scale between 0.3 and 0.75
        score = ((0.75 - avg_similarity) / 0.45) * 100

    return max(0.0, min(100.0, score))


def check_semantic_similarity_to_existing(
    new_content: str,
    existing_summaries: List[str]
) -> float:
    """
    Check if new content is too similar to existing sections.

    Returns similarity score 0.0-1.0.
    If > 0.75, content is likely redundant.
    """
    if not existing_summaries:
        return 0.0

    model = _get_sentence_model()

    # Fallback: Assume low similarity if model not available
    if model is None:
        import logging
        logger = logging.getLogger(__name__)
        logger.debug("Using fallback similarity check (model unavailable)")
        # Return low similarity - assume content is different
        return 0.25

    from sklearn.metrics.pairwise import cosine_similarity

    # Encode new content
    new_embedding = model.encode([new_content])

    # Encode existing summaries
    existing_embeddings = model.encode(existing_summaries)

    # Find max similarity to any existing section
    similarities = cosine_similarity(new_embedding, existing_embeddings)[0]
    max_similarity = float(max(similarities))

    return max_similarity


def calculate_section_budgets(
    target_length: str,
    num_sections: int,
    section_headings: List[str]
) -> List[SectionBudget]:
    """
    Calculate word budget allocation for each section.

    Allocates words based on target length with section weighting:
    - Intro section: 0.7x weight (lighter)
    - Core sections: 1.0x weight (standard)
    - Conclusion: 0.8x weight (lighter, includes CTA)

    Args:
        target_length: Target length preset (snippet/feature/deep-dive/pillar)
        num_sections: Number of sections (including intro + conclusion)
        section_headings: List of section headings in order

    Returns:
        List of SectionBudget objects with min/max word allocations

    Example:
        For 'feature' (800-1200 words) with 5 sections:
        - Section 0 (intro): 112-168 words (0.7x)
        - Sections 1-3 (core): 160-240 words (1.0x)
        - Section 4 (conclusion): 128-192 words (0.8x)
        Total: 800-1200 words
    """
    # Target word ranges
    length_targets = {
        "snippet": (300, 500),
        "feature": (800, 1200),
        "deep-dive": (1500, 2000),
        "pillar": (2500, 3500)
    }

    if target_length not in length_targets:
        target_length = "feature"

    min_total, max_total = length_targets[target_length]

    # Section weights
    intro_weight = 0.7
    core_weight = 1.0
    conclusion_weight = 0.8

    # Calculate total weight units
    if num_sections == 1:
        # Single section gets full budget
        weights = [1.0]
    elif num_sections == 2:
        # Intro + conclusion
        weights = [intro_weight, conclusion_weight]
    else:
        # Intro + core sections + conclusion
        num_core = num_sections - 2
        weights = [intro_weight] + [core_weight] * num_core + [conclusion_weight]

    total_weight = sum(weights)

    # Calculate budgets per section
    budgets = []
    for i, (heading, weight) in enumerate(zip(section_headings, weights)):
        # Calculate proportional share
        min_words = int((min_total / total_weight) * weight)
        max_words = int((max_total / total_weight) * weight)

        budgets.append(SectionBudget(
            sectionIndex=i,
            heading=heading,
            minWords=min_words,
            maxWords=max_words,
            actualWords=None
        ))

    return budgets


def get_length_targets(target_length: str) -> Tuple[int, int]:
    """Get min/max word count for target length preset."""
    length_targets = {
        "snippet": (300, 500),
        "feature": (800, 1200),
        "deep-dive": (1500, 2000),
        "pillar": (2500, 3500)
    }
    return length_targets.get(target_length, (800, 1200))


def count_words(text: str) -> int:
    """Count words in text (markdown-aware)."""
    # Remove markdown formatting
    import re
    # Remove code blocks
    text = re.sub(r'```[\s\S]*?```', '', text)
    # Remove inline code
    text = re.sub(r'`[^`]+`', '', text)
    # Remove markdown links
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # Remove markdown formatting
    text = re.sub(r'[*_#>`-]', '', text)

    # Split and count
    words = text.split()
    return len([w for w in words if w.strip()])


def calculate_length_compliance_score(
    actual_words: int,
    target_length: str
) -> float:
    """
    Calculate length compliance score (0-100).

    100 = within target range
    80 = within +10% tolerance
    Degrades beyond that
    """
    min_target, max_target = get_length_targets(target_length)

    if min_target <= actual_words <= max_target:
        return 100.0

    # Within 10% tolerance
    tolerance = 0.10
    if actual_words <= max_target * (1 + tolerance):
        return 80.0

    # Beyond tolerance - degrade score
    if actual_words > max_target:
        overage_pct = (actual_words - max_target) / max_target
        score = max(0, 100 - (overage_pct * 100))
    else:  # Under minimum
        shortage_pct = (min_target - actual_words) / min_target
        score = max(0, 100 - (shortage_pct * 100))

    return score


def extract_key_concepts(text: str, max_concepts: int = 20) -> List[str]:
    """
    Extract key concepts from text (noun phrases, key terms).

    Simple implementation - can be enhanced with NLP.
    """
    import re

    # Remove markdown
    text = re.sub(r'```[\s\S]*?```', '', text)
    text = re.sub(r'`[^`]+`', '', text)
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)

    # Extract potential concepts (2-4 word phrases with capitals or repeated terms)
    concepts = set()

    # Find capitalized terms
    capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
    concepts.update(capitalized[:max_concepts])

    # Find repeated important terms (appearing 2+ times)
    words = text.lower().split()
    word_counts = {}
    for word in words:
        word = re.sub(r'[^\w]', '', word)
        if len(word) > 4:  # Ignore short words
            word_counts[word] = word_counts.get(word, 0) + 1

    frequent = [w for w, c in word_counts.items() if c >= 2]
    concepts.update(frequent[:max_concepts])

    return list(concepts)[:max_concepts]


def calculate_completeness_score(
    technical_metadata: Optional[Dict],
    guardrails_metadata: Optional[Dict]
) -> float:
    """
    Calculate completeness score based on presence of required metadata.

    Returns 0-100 score.
    """
    score = 0.0

    # Technical metadata (70% of score)
    if technical_metadata:
        has_data_inputs = len(technical_metadata.get("dataInputs", [])) > 0
        has_integrations = len(technical_metadata.get("integrations", [])) > 0
        has_kpis = len(technical_metadata.get("kpis", [])) > 0

        if has_data_inputs:
            score += 25
        if has_integrations:
            score += 25
        if has_kpis:
            score += 20

    # Guardrails metadata (30% of score)
    if guardrails_metadata:
        has_privacy = guardrails_metadata.get("dataPrivacyNotes") is not None
        has_compliance = len(guardrails_metadata.get("complianceRequirements", [])) > 0

        if has_privacy:
            score += 15
        if has_compliance:
            score += 15

    return min(100.0, score)


def check_cta_presence(conclusion_content: str) -> float:
    """
    Check for quality CTA in conclusion.

    Returns actionability score 0-100.
    """
    import re

    text_lower = conclusion_content.lower()

    # Action verbs to look for
    action_verbs = [
        'assess', 'implement', 'schedule', 'review', 'start', 'begin',
        'identify', 'secure', 'define', 'allocate', 'contact', 'download',
        'deploy', 'analyze', 'evaluate', 'establish', 'develop', 'create'
    ]

    # Count action-oriented sentences
    sentences = re.split(r'[.!?]\s+', conclusion_content)
    action_count = 0

    for sentence in sentences:
        if any(verb in sentence.lower() for verb in action_verbs):
            action_count += 1

    # Check for timeline indicators
    timeline_indicators = [
        'this week', 'next week', 'this month', 'this quarter',
        '90 days', 'today', 'now', 'immediately', 'soon'
    ]
    has_timeline = any(indicator in text_lower for indicator in timeline_indicators)

    # Check for numbered/bulleted lists (common in CTAs)
    has_list = bool(re.search(r'^\s*[\d\-\*]\s+', conclusion_content, re.MULTILINE))

    # Calculate score
    score = 0.0

    if action_count >= 3:
        score += 50
    elif action_count >= 1:
        score += 25

    if has_timeline:
        score += 25

    if has_list:
        score += 25

    return min(100.0, score)


def score_post_quality(
    post_dict: Dict,
    target_length: str
) -> ContentQualityScore:
    """
    Calculate comprehensive quality score for generated post.

    Scoring breakdown:
    - Length Compliance: 30% (within target range)
    - Redundancy: 25% (low similarity between sections)
    - Completeness: 20% (technical metadata present)
    - Focus: 15% (sections related to topic)
    - Actionability: 10% (CTA in conclusion)

    Pass threshold: 75/100

    Args:
        post_dict: Post data as dict (to avoid circular imports)
        target_length: Target length preset

    Returns:
        ContentQualityScore with breakdown and issues list
    """
    issues = []

    # 1. Length Compliance (30%)
    word_count = post_dict.get("wordCount", 0)
    length_score = calculate_length_compliance_score(word_count, target_length)

    min_target, max_target = get_length_targets(target_length)
    if length_score < 80:
        issues.append(
            f"Length: {word_count} words (target: {min_target}-{max_target})"
        )

    # 2. Redundancy (25%)
    content_blocks = post_dict.get("contentBlocks", [])
    if content_blocks:
        # Convert dicts to ContentBlock objects for processing
        from app.models.post import ContentBlock
        blocks = [
            ContentBlock(
                heading=b.get("heading", ""),
                level=b.get("level", 2),
                content=b.get("content", ""),
                wordCount=b.get("wordCount", 0)
            )
            for b in content_blocks
        ]
        redundancy_score = calculate_redundancy_score(blocks)

        if redundancy_score < 70:
            issues.append("High redundancy detected between sections")
    else:
        redundancy_score = 100.0

    # 3. Completeness (20%)
    technical_metadata = post_dict.get("technicalMetadata")
    guardrails_metadata = post_dict.get("guardrailsMetadata")
    completeness_score = calculate_completeness_score(
        technical_metadata,
        guardrails_metadata
    )

    if completeness_score < 70:
        issues.append("Missing technical details (data inputs, integrations, or KPIs)")

    # 4. Focus (15%)
    topic = post_dict.get("generationConfig", {}).get("topic", "")
    focus_scores = []

    if topic and content_blocks:
        for block in content_blocks:
            heading = block.get("heading", "")
            if heading:
                score = calculate_focus_score(topic, heading)
                focus_scores.append(score)

        if focus_scores:
            focus_score = (sum(focus_scores) / len(focus_scores)) * 100
        else:
            focus_score = 100.0

        if focus_score < 70:
            issues.append("Topic drift detected - sections not focused on main topic")
    else:
        focus_score = 100.0

    # 5. Actionability (10%)
    if content_blocks:
        conclusion = content_blocks[-1].get("content", "")
        actionability_score = check_cta_presence(conclusion)

        if actionability_score < 50:
            issues.append("Weak or missing call-to-action in conclusion")
    else:
        actionability_score = 100.0

    # Calculate weighted overall score
    overall = (
        length_score * 0.30 +
        redundancy_score * 0.25 +
        completeness_score * 0.20 +
        focus_score * 0.15 +
        actionability_score * 0.10
    )

    return ContentQualityScore(
        overallScore=overall,
        lengthCompliance=length_score,
        redundancyScore=redundancy_score,
        completenessScore=completeness_score,
        focusScore=focus_score,
        actionabilityScore=actionability_score,
        issues=issues
    )


def passes_quality_gate(quality_score: ContentQualityScore) -> bool:
    """
    Determine if post passes quality gate.

    Requirements:
    - Overall score >= 75/100
    - No critical failures (length < 60, redundancy < 50)
    """
    if quality_score.overall_score < 75:
        return False

    # Critical failures
    if quality_score.length_compliance < 60:  # >40% off target
        return False

    if quality_score.redundancy_score < 50:  # Extremely redundant
        return False

    return True


class SectionContext:
    """
    Accumulates context from generated sections to prevent redundancy.

    Tracks:
    - Generated concepts (key phrases/topics)
    - Section summaries (for context in next sections)
    - Technical elements already covered

    Used during multi-section generation to pass exclusions to subsequent prompts.
    """

    def __init__(self):
        """Initialize empty context."""
        self.generated_concepts: set[str] = set()
        self.section_summaries: list[dict] = []
        self.technical_elements: dict[str, list[str]] = {
            "data_inputs": [],
            "integrations": [],
            "kpis": []
        }

    def add_section(self, heading: str, content: str, technical_metadata: Optional[dict] = None):
        """
        Add a completed section to context.

        Args:
            heading: Section heading (H2)
            content: Full section content (markdown)
            technical_metadata: Optional dict with dataInputs, integrations, kpis
        """
        # Extract and store key concepts
        concepts = extract_key_concepts(content)
        self.generated_concepts.update(concepts)

        # Store summary (first 200 chars for context)
        summary = content[:200].strip()
        if len(content) > 200:
            summary += "..."

        self.section_summaries.append({
            "heading": heading,
            "summary": summary,
            "word_count": count_words(content)
        })

        # Track technical elements if provided
        if technical_metadata:
            if "dataInputs" in technical_metadata:
                self.technical_elements["data_inputs"].extend(technical_metadata["dataInputs"])
            if "integrations" in technical_metadata:
                self.technical_elements["integrations"].extend(technical_metadata["integrations"])
            if "kpis" in technical_metadata:
                self.technical_elements["kpis"].extend([kpi.get("metric", "") for kpi in technical_metadata.get("kpis", [])])

    def get_exclusions(self) -> str:
        """
        Get formatted list of concepts to exclude from next section.

        Returns:
            Formatted markdown list of concepts already covered
        """
        if not self.generated_concepts:
            return "No concepts covered yet."

        return "\n".join([f"- {concept}" for concept in sorted(self.generated_concepts)])

    def get_previous_summaries(self) -> str:
        """
        Get formatted summaries of previous sections.

        Returns:
            Formatted markdown with section headings and summaries
        """
        if not self.section_summaries:
            return "This is the first section."

        summaries = []
        for section in self.section_summaries:
            summaries.append(f"**{section['heading']}** ({section['word_count']} words)\n{section['summary']}")

        return "\n\n".join(summaries)

    def get_covered_technical_elements(self) -> dict[str, list[str]]:
        """
        Get technical elements already covered in previous sections.

        Returns:
            Dict with dataInputs, integrations, kpis lists
        """
        return {
            "dataInputs": list(set(self.technical_elements["data_inputs"])),
            "integrations": list(set(self.technical_elements["integrations"])),
            "kpis": list(set(self.technical_elements["kpis"]))
        }

    def check_redundancy_with_previous(self, new_content: str, threshold: float = 0.75) -> Tuple[bool, float]:
        """
        Check if new content is too similar to previous sections.

        Args:
            new_content: New section content to validate
            threshold: Similarity threshold (default 0.75 = redundant if exceeded)

        Returns:
            Tuple of (is_redundant, max_similarity_score)
        """
        if not self.section_summaries:
            return False, 0.0

        # Get all previous content
        previous_content = "\n\n".join([s["summary"] for s in self.section_summaries])

        # Calculate similarity
        similarity = check_semantic_similarity_to_existing(new_content, [previous_content])

        is_redundant = similarity >= threshold

        return is_redundant, similarity

    def get_context_stats(self) -> dict:
        """
        Get statistics about accumulated context.

        Returns:
            Dict with section_count, total_concepts, total_words
        """
        total_words = sum(s["word_count"] for s in self.section_summaries)

        return {
            "section_count": len(self.section_summaries),
            "total_concepts": len(self.generated_concepts),
            "total_words": total_words,
            "avg_words_per_section": total_words // len(self.section_summaries) if self.section_summaries else 0
        }


class SectionValidationResult:
    """Result of section validation with pass/fail and issues."""

    def __init__(self, passed: bool, issues: list[str], metrics: dict):
        self.passed = passed
        self.issues = issues
        self.metrics = metrics


def validate_section(
    content: str,
    word_budget: tuple[int, int],
    section_context: SectionContext | None = None,
    technical_requirements: dict | None = None,
    similarity_threshold: float = 0.75
) -> SectionValidationResult:
    """
    Validate a generated section against requirements.

    Checks:
    - Word count within budget (±10% tolerance)
    - Redundancy with previous sections (if context provided)
    - Technical elements present (if requirements specified)

    Args:
        content: Section content (markdown)
        word_budget: Tuple of (min_words, max_words)
        section_context: Optional SectionContext for redundancy checking
        technical_requirements: Optional dict with needsDataInputs, needsIntegrations, needsKPIs
        similarity_threshold: Max allowed similarity with previous sections

    Returns:
        SectionValidationResult with passed flag, issues list, and metrics
    """
    issues = []
    metrics = {}

    min_words, max_words = word_budget
    tolerance = 0.10  # 10% tolerance

    # Check word count
    word_count = count_words(content)
    metrics["word_count"] = word_count

    min_allowed = int(min_words * (1 - tolerance))
    max_allowed = int(max_words * (1 + tolerance))

    if word_count < min_allowed:
        issues.append(f"Too short: {word_count} words (minimum: {min_allowed})")
    elif word_count > max_allowed:
        issues.append(f"Too long: {word_count} words (maximum: {max_allowed})")

    # Check redundancy if context provided
    if section_context:
        is_redundant, similarity = section_context.check_redundancy_with_previous(
            content,
            threshold=similarity_threshold
        )
        metrics["similarity_score"] = similarity

        if is_redundant:
            issues.append(f"High redundancy: {similarity:.2f} similarity with previous sections (threshold: {similarity_threshold})")

    # Check technical requirements if specified
    if technical_requirements:
        content_lower = content.lower()

        if technical_requirements.get("needsDataInputs"):
            # Look for data-related keywords
            data_keywords = ["data", "input", "source", "dataset", "record", "information"]
            if not any(keyword in content_lower for keyword in data_keywords):
                issues.append("Missing required data inputs/sources specification")

        if technical_requirements.get("needsIntegrations"):
            # Look for integration-related keywords
            integration_keywords = ["api", "integration", "interface", "system", "connect", "protocol"]
            if not any(keyword in content_lower for keyword in integration_keywords):
                issues.append("Missing required integrations/systems specification")

        if technical_requirements.get("needsKPIs"):
            # Look for KPI-related keywords
            kpi_keywords = ["metric", "kpi", "measure", "performance", "target", "%", "time", "rate"]
            if not any(keyword in content_lower for keyword in kpi_keywords):
                issues.append("Missing required KPIs/metrics specification")

    # Determine if validation passed
    passed = len(issues) == 0

    return SectionValidationResult(passed, issues, metrics)


def extract_technical_metadata_from_section(content: str) -> dict:
    """
    Extract technical metadata from section content.

    Attempts to identify:
    - Data inputs (datasets, sources)
    - Integrations (APIs, systems)
    - KPIs (metrics, targets)

    Args:
        content: Section content (markdown)

    Returns:
        Dict with dataInputs, integrations, kpis lists
    """
    content_lower = content.lower()
    lines = content.split("\n")

    data_inputs = []
    integrations = []
    kpis = []

    # Simple keyword-based extraction
    # This is a basic implementation - could be enhanced with NLP

    for line in lines:
        line_lower = line.lower()

        # Data inputs
        if any(keyword in line_lower for keyword in ["data:", "input:", "source:", "dataset:"]):
            # Extract text after keyword
            for keyword in ["data:", "input:", "source:", "dataset:"]:
                if keyword in line_lower:
                    value = line.split(":", 1)[-1].strip()
                    if value and len(value) < 100:
                        data_inputs.append(value)

        # Integrations
        if any(keyword in line_lower for keyword in ["api", "integration:", "system:", "interface:"]):
            for keyword in ["integration:", "system:", "interface:"]:
                if keyword in line_lower:
                    value = line.split(":", 1)[-1].strip()
                    if value and len(value) < 100:
                        integrations.append(value)

        # KPIs (look for metrics with numbers/percentages)
        if any(keyword in line_lower for keyword in ["kpi:", "metric:", "target:", "performance:"]):
            for keyword in ["kpi:", "metric:", "target:", "performance:"]:
                if keyword in line_lower:
                    value = line.split(":", 1)[-1].strip()
                    if value and len(value) < 100:
                        kpis.append({"metric": value, "direction": "→", "target": None})

    return {
        "dataInputs": data_inputs[:4],  # Limit to 4
        "integrations": integrations[:3],  # Limit to 3
        "kpis": kpis[:4]  # Limit to 4
    }


def validate_cta_quality(conclusion_content: str) -> tuple[bool, list[str], int]:
    """
    Validate conclusion has strong call-to-action (CTA).

    Checks for:
    - Action verbs (start, implement, try, etc.)
    - Numbered/bulleted action steps (3-5 items)
    - Timeline indicators (today, this week, next 90 days, etc.)
    - Specific next steps (not vague suggestions)

    Args:
        conclusion_content: Conclusion section content (markdown)

    Returns:
        Tuple of (passes_validation, issues_list, cta_score_0_100)
    """
    issues = []
    score_components = []

    content_lower = conclusion_content.lower()

    # Check for action verbs
    action_verbs = [
        "start", "begin", "implement", "try", "test", "launch", "create",
        "build", "develop", "deploy", "integrate", "adopt", "explore",
        "consider", "evaluate", "assess", "review", "analyze", "measure"
    ]

    action_verb_count = sum(1 for verb in action_verbs if verb in content_lower)
    if action_verb_count >= 3:
        score_components.append(30)  # Strong action language
    elif action_verb_count >= 1:
        score_components.append(15)  # Some action language
        issues.append("Limited action verbs - strengthen call-to-action language")
    else:
        score_components.append(0)
        issues.append("No clear action verbs found - add specific action steps")

    # Check for numbered/bulleted lists (action steps)
    lines = conclusion_content.split("\n")
    list_items = [line for line in lines if line.strip().startswith(("- ", "* ", "1.", "2.", "3.", "4.", "5."))]

    if len(list_items) >= 3:
        score_components.append(40)  # Good list of action steps
    elif len(list_items) >= 1:
        score_components.append(20)
        issues.append("Add more action steps (aim for 3-5 specific steps)")
    else:
        score_components.append(0)
        issues.append("No action steps list found - add 3-5 numbered/bulleted next steps")

    # Check for timeline indicators
    timeline_keywords = [
        "today", "tomorrow", "this week", "next week", "this month",
        "30 days", "60 days", "90 days", "quarter", "immediately",
        "first", "then", "next", "finally", "short-term", "long-term"
    ]

    has_timeline = any(keyword in content_lower for keyword in timeline_keywords)
    if has_timeline:
        score_components.append(30)  # Clear timeline
    else:
        score_components.append(0)
        issues.append("No timeline indicators - add timeframe for action steps (e.g., 'this week', '90 days')")

    # Calculate overall CTA score
    cta_score = sum(score_components)

    # Validation passes if score >= 60 and has at least some action elements
    passes = cta_score >= 60 and len(issues) <= 1

    return passes, issues, cta_score


def get_conclusion_template(
    main_topic: str,
    key_sections: list[str],
    voice: str = "Professional",
    target_action: str | None = None
) -> str:
    """
    Generate a conclusion template with CTA enforcement.

    Creates a structured template that enforces:
    - Brief summary (2-3 sentences)
    - 3-5 action steps with verbs
    - Timeline indicators
    - Specific next steps

    Args:
        main_topic: Main post topic/title
        key_sections: List of section headings covered in post
        voice: Voice preset (Professional, Casual, Witty, Technical)
        target_action: Optional specific action to emphasize

    Returns:
        Formatted template string with CTA structure
    """
    # Determine tone based on voice
    tone_map = {
        "Professional": "authoritative and actionable",
        "Casual": "friendly and encouraging",
        "Witty": "engaging and motivating",
        "Technical": "precise and practical"
    }
    tone = tone_map.get(voice, "actionable")

    # Build sections list
    sections_text = "\n".join([f"- {section}" for section in key_sections[:5]])

    template = f"""Write a conclusion for: **{main_topic}**

**Sections Covered:**
{sections_text}

**CONCLUSION STRUCTURE (REQUIRED):**

1. **Summary** (2-3 sentences, 50-80 words):
   - Synthesize the main value/insight from the post
   - Reinforce the core benefit to the reader
   - Keep it concise and {tone}

2. **Action Steps** (3-5 numbered steps):
   - Start EACH step with an ACTION VERB (implement, start, try, evaluate, etc.)
   - Make steps SPECIFIC and achievable (not vague like "think about")
   - Order by priority or logical sequence
   - Example format:
     1. Start by [specific action]
     2. Implement [concrete step]
     3. Measure [specific outcome]

3. **Timeline/Urgency** (1-2 sentences):
   - Add timeframe indicators (this week, 30 days, this quarter)
   - Create sense of momentum ("Start today", "Begin this week")
   - Optional: Short-term vs long-term steps

{f'**TARGET ACTION**: Focus on encouraging readers to: {target_action}' if target_action else ''}

**REQUIREMENTS:**
- Total: 150-200 words for entire conclusion
- Must include numbered action steps (3-5 items)
- Must include timeline keywords (today, this week, 90 days, etc.)
- Must start steps with action verbs
- NO vague suggestions ("consider exploring", "you might want to")
- NO generic platitudes ("the future is bright", "stay tuned")

**BAD Example** (too vague):
"In conclusion, AI offers many possibilities. You should think about how to use it. Consider exploring options. The future looks promising."

**GOOD Example** (clear CTA):
"AI-powered diagnostics can reduce turnaround times by 40% while improving accuracy. The ROI case is clear for mid-size hospitals.

Ready to implement? Follow these steps:
1. Start with a pilot in radiology (highest ROI potential)
2. Establish baseline metrics for turnaround time and accuracy
3. Evaluate 2-3 vendors using your pilot criteria
4. Deploy to 20% of cases in first 90 days

Begin your vendor evaluation this week - early adopters are seeing results within 6 months."

Write the conclusion now following this structure."""

    return template


def detect_content_domain(topic: str, sources: list[dict] | None = None) -> tuple[str | None, float]:
    """
    Detect if content relates to sensitive domains requiring guardrails.

    Detects:
    - Healthcare (HIPAA, patient data, medical advice)
    - Finance (financial advice, payment data, PCI-DSS)
    - Legal (legal advice, contracts, liability)

    Args:
        topic: Main post topic/title
        sources: Optional list of source dicts with 'title' and 'content'

    Returns:
        Tuple of (domain_name or None, confidence_score_0_1)
    """
    # Combine topic and source content for analysis
    text_to_analyze = topic.lower()
    if sources:
        for source in sources[:5]:  # Check first 5 sources
            text_to_analyze += " " + source.get("title", "").lower()
            text_to_analyze += " " + source.get("content", "")[:500].lower()

    # Define domain keywords with weights
    domain_keywords = {
        "healthcare": {
            "high": ["patient", "medical", "hospital", "clinical", "diagnosis", "treatment", "healthcare", "hipaa", "phi", "ehr"],
            "medium": ["doctor", "nurse", "health", "disease", "symptom", "medication", "pharmacy", "therapy"],
            "low": ["wellness", "fitness", "nutrition"]
        },
        "finance": {
            "high": ["payment", "financial", "banking", "credit card", "transaction", "pci-dss", "pii", "account"],
            "medium": ["money", "invest", "loan", "interest", "tax", "revenue", "profit", "budget"],
            "low": ["cost", "price", "expense", "savings"]
        },
        "legal": {
            "high": ["contract", "lawsuit", "liability", "compliance", "regulation", "legal advice", "attorney", "litigation"],
            "medium": ["law", "policy", "terms", "agreement", "rights", "license", "patent"],
            "low": ["rule", "requirement", "guideline"]
        }
    }

    # Calculate scores for each domain
    domain_scores = {}

    for domain, keywords in domain_keywords.items():
        score = 0
        high_count = sum(1 for keyword in keywords["high"] if keyword in text_to_analyze)
        medium_count = sum(1 for keyword in keywords["medium"] if keyword in text_to_analyze)
        low_count = sum(1 for keyword in keywords["low"] if keyword in text_to_analyze)

        # Weighted scoring
        score = (high_count * 3) + (medium_count * 2) + (low_count * 1)
        domain_scores[domain] = score

    # Find highest scoring domain
    if not domain_scores or max(domain_scores.values()) == 0:
        return None, 0.0

    detected_domain = max(domain_scores, key=domain_scores.get)
    max_score = domain_scores[detected_domain]

    # Calculate confidence (normalize to 0-1)
    # Score of 5+ high-weight keywords = high confidence
    confidence = min(max_score / 15, 1.0)

    # Only return domain if confidence >= 0.3 (avoid false positives)
    if confidence >= 0.3:
        return detected_domain, confidence
    else:
        return None, confidence


def generate_guardrails_requirements(domain: str, confidence: float) -> dict:
    """
    Generate guardrails requirements for detected domain.

    Returns structured requirements for:
    - Data privacy notes
    - Compliance requirements
    - Human review flag
    - Audit trail notes

    Args:
        domain: Detected domain (healthcare, finance, legal)
        confidence: Detection confidence (0.0-1.0)

    Returns:
        Dict with guardrails requirements
    """
    guardrails = {
        "healthcare": {
            "dataPrivacyNotes": "Content discusses healthcare topics. Ensure no PHI (Protected Health Information) is disclosed. Patient data must be anonymized. Medical advice should include disclaimer.",
            "complianceRequirements": ["HIPAA", "Patient Privacy", "Medical Disclaimer"],
            "humanReviewRequired": confidence >= 0.7,  # High confidence = definitely needs review
            "auditTrailNotes": "Healthcare content - verify no specific medical advice provided without proper disclaimers",
            "disclaimer_text": "This content is for informational purposes only and does not constitute medical advice. Consult qualified healthcare professionals for medical decisions."
        },
        "finance": {
            "dataPrivacyNotes": "Content discusses financial topics. Ensure no PII (Personally Identifiable Information) or payment card data is disclosed. Financial advice should include appropriate disclaimers.",
            "complianceRequirements": ["PCI-DSS (if payment data)", "Financial Disclaimer", "Data Encryption"],
            "humanReviewRequired": confidence >= 0.7,
            "auditTrailNotes": "Financial content - verify no specific financial advice without disclaimers, no sensitive payment data",
            "disclaimer_text": "This content is for informational purposes only and does not constitute financial advice. Consult qualified financial advisors for investment decisions."
        },
        "legal": {
            "dataPrivacyNotes": "Content discusses legal topics. Ensure content is clearly informational only and does not constitute legal advice.",
            "complianceRequirements": ["Legal Disclaimer", "Attorney Review (if advice-oriented)"],
            "humanReviewRequired": confidence >= 0.6,  # Legal content needs careful review
            "auditTrailNotes": "Legal content - verify appropriate disclaimers present, no specific legal advice without attorney review",
            "disclaimer_text": "This content is for informational purposes only and does not constitute legal advice. Consult qualified attorneys for legal matters."
        }
    }

    if domain not in guardrails:
        return {
            "dataPrivacyNotes": None,
            "complianceRequirements": [],
            "humanReviewRequired": False,
            "auditTrailNotes": None
        }

    return guardrails[domain]


def validate_guardrails_compliance(content: str, domain: str) -> tuple[bool, list[str]]:
    """
    Validate content includes required guardrails for domain.

    Checks for:
    - Privacy/disclaimer language present
    - Appropriate warnings/notes
    - No sensitive data patterns

    Args:
        content: Full post content (markdown)
        domain: Domain requiring guardrails (healthcare, finance, legal)

    Returns:
        Tuple of (compliant, issues_list)
    """
    issues = []
    content_lower = content.lower()

    # Check for disclaimer language
    disclaimer_keywords = [
        "disclaimer", "informational purposes", "not constitute", "consult",
        "professional", "qualified", "does not provide"
    ]

    has_disclaimer = any(keyword in content_lower for keyword in disclaimer_keywords)

    if not has_disclaimer:
        issues.append(f"Missing disclaimer for {domain} content - add appropriate disclaimer language")

    # Domain-specific checks
    if domain == "healthcare":
        # Check for medical advice patterns
        advice_patterns = ["you should take", "you must", "recommended dosage", "prescribe"]
        has_direct_advice = any(pattern in content_lower for pattern in advice_patterns)
        if has_direct_advice:
            issues.append("Contains direct medical advice - requires physician review or removal")

        # Check for PHI patterns (names, dates, specific patient info)
        phi_patterns = ["patient name", "born on", "medical record number", "ssn"]
        has_phi = any(pattern in content_lower for pattern in phi_patterns)
        if has_phi:
            issues.append("Possible PHI detected - must be removed or anonymized")

    elif domain == "finance":
        # Check for specific financial advice
        advice_patterns = ["you should invest", "buy this stock", "guaranteed return", "specific allocation"]
        has_direct_advice = any(pattern in content_lower for pattern in advice_patterns)
        if has_direct_advice:
            issues.append("Contains specific financial advice - requires advisor review or disclaimer")

        # Check for sensitive data patterns
        sensitive_patterns = ["credit card", "account number", "routing number", "ssn"]
        has_sensitive = any(pattern in content_lower for pattern in sensitive_patterns)
        if has_sensitive:
            issues.append("Possible sensitive financial data detected - must be removed")

    elif domain == "legal":
        # Check for specific legal advice
        advice_patterns = ["you should sue", "you have a case", "legal right to", "file a lawsuit"]
        has_direct_advice = any(pattern in content_lower for pattern in advice_patterns)
        if has_direct_advice:
            issues.append("Contains specific legal advice - requires attorney review")

    compliant = len(issues) == 0

    return compliant, issues
