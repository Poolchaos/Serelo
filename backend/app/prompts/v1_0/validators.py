# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Validation functions for generated content, especially framework posts.

These validators ensure that generated content adheres to constraints:
- Word count limits
- Framework structure (stages, KPIs, etc.)
- Required elements (CTA, Buy vs Build, HITL, etc.)
- Forbidden elements (vendor names, buzzwords, repetitive phrases)
"""

import re
from typing import Dict, List, Tuple, Optional
from .gold_standard import FRAMEWORK_CONSTRAINTS, is_framework_topic


def count_words(text: str) -> int:
    """
    Count words in text, excluding markdown syntax.

    Args:
        text: Markdown text to count words in

    Returns:
        int: Word count
    """
    # Remove markdown syntax
    text = re.sub(r'#+\s', '', text)  # Remove heading markers
    text = re.sub(r'\*\*', '', text)  # Remove bold
    text = re.sub(r'\*', '', text)    # Remove italics
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # Convert links to text
    text = re.sub(r'`[^`]+`', '', text)  # Remove inline code
    text = re.sub(r'```[^```]+```', '', text, flags=re.DOTALL)  # Remove code blocks

    # Count words
    words = text.split()
    return len(words)


def validate_word_count(text: str, min_words: int, max_words: int) -> Tuple[bool, str]:
    """
    Validate that text is within word count limits.

    Args:
        text: Generated content
        min_words: Minimum word count
        max_words: Maximum word count

    Returns:
        Tuple of (is_valid, error_message)
    """
    word_count = count_words(text)

    if word_count < min_words:
        return False, f"Content too short: {word_count} words (minimum: {min_words})"

    if word_count > max_words:
        return False, f"Content too long: {word_count} words (maximum: {max_words})"

    return True, ""


def validate_framework_structure(content: str) -> Tuple[bool, str]:
    """
    Validate that framework post has correct structure.

    Checks for:
    - 5 stages
    - Each stage has 2 sentences (what to do + what can go wrong)
    - Each stage has exactly 1 KPI

    Args:
        content: Generated markdown content

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Extract stage sections (lines starting with **1., **2., etc.)
    stage_pattern = r'\*\*(\d+)\.\s+([^*]+)\*\*\s*\n([^\n]+(?:\n[^\n]+)*?)(?=\n\*\*\d+\.|$)'
    stages = re.findall(stage_pattern, content, re.MULTILINE)

    if len(stages) != 5:
        return False, f"Expected 5 stages, found {len(stages)}"

    # Validate each stage
    for stage_num, stage_title, stage_content in stages:
        # Check for KPI
        kpi_pattern = r'\*\s+\*\*KPI:\*\*'
        kpis = re.findall(kpi_pattern, stage_content)
        if len(kpis) != 1:
            return False, f"Stage {stage_num} must have exactly 1 KPI (found {len(kpis)})"

        # Check sentence count (approximately - split by periods)
        sentences = [s.strip() for s in stage_content.split('.') if s.strip() and 'KPI' not in s]
        if len(sentences) < 2:
            return False, f"Stage {stage_num} should have at least 2 sentences (what to do + what can go wrong)"

    return True, ""


def validate_required_elements(content: str, topic: str, custom_instructions: str | None = None) -> Tuple[bool, List[str]]:
    """
    Validate that all required elements are present.

    For framework posts:
    - Hook (contrasting statement)
    - Buy vs Build in Stage 3 ONLY
    - Human-in-the-loop in Stage 4
    - Audit trail in Stage 4
    - Compliance in Stage 4
    - ROI in Stage 5
    - Governance in Stage 5
    - CTA at the end

    Args:
        content: Generated markdown content
        topic: The topic being written about
        custom_instructions: Optional user-provided Additional Instructions

    Returns:
        Tuple of (is_valid, list_of_missing_elements)
    """
    if not is_framework_topic(topic, custom_instructions):
        return True, []  # Only validate frameworks

    missing = []
    content_lower = content.lower()

    # Check for CTA
    if not re.search(r'run\s+this\s+framework|try\s+this\s+framework|apply\s+this\s+framework', content_lower):
        missing.append("CTA (call-to-action)")

    # Check for Buy vs Build in Stage 3
    stage_3_pattern = r'\*\*3\.\s+[^*]+\*\*.*?(?=\*\*4\.|$)'
    stage_3_match = re.search(stage_3_pattern, content, re.DOTALL)
    if stage_3_match:
        stage_3_content = stage_3_match.group(0).lower()
        if 'buy' not in stage_3_content and 'build' not in stage_3_content:
            missing.append("Buy vs Build note in Stage 3")

    # Check for Stage 4 required elements
    stage_4_pattern = r'\*\*4\.\s+[^*]+\*\*.*?(?=\*\*5\.|$)'
    stage_4_match = re.search(stage_4_pattern, content, re.DOTALL)
    if stage_4_match:
        stage_4_content = stage_4_match.group(0).lower()
        if 'human-in-the-loop' not in stage_4_content and 'hitl' not in stage_4_content:
            missing.append("Human-in-the-loop (HITL) in Stage 4")
        if 'audit' not in stage_4_content:
            missing.append("Audit trail in Stage 4")
        if 'compliance' not in stage_4_content and 'regulatory' not in stage_4_content:
            missing.append("Compliance mention in Stage 4")

    # Check for Stage 5 required elements
    stage_5_pattern = r'\*\*5\.\s+[^*]+\*\*.*?$'
    stage_5_match = re.search(stage_5_pattern, content, re.DOTALL)
    if stage_5_match:
        stage_5_content = stage_5_match.group(0).lower()
        if 'roi' not in stage_5_content and 'return on investment' not in stage_5_content:
            missing.append("ROI assessment in Stage 5")
        if 'governance' not in stage_5_content:
            missing.append("Governance in Stage 5")

    is_valid = len(missing) == 0
    return is_valid, missing


def validate_forbidden_elements(content: str) -> Tuple[bool, List[str]]:
    """
    Check for forbidden vendor names, buzzwords, and repetitive phrases.

    Args:
        content: Generated markdown content

    Returns:
        Tuple of (is_valid, list_of_violations)
    """
    violations = []
    content_lower = content.lower()

    # Check for vendor names
    for vendor in FRAMEWORK_CONSTRAINTS["forbidden_elements"]["vendor_names"]:
        if vendor.lower() in content_lower:
            violations.append(f"Vendor name found: {vendor}")

    # Check for buzzwords
    for buzzword in FRAMEWORK_CONSTRAINTS["forbidden_elements"]["buzzwords"]:
        if buzzword.lower() in content_lower:
            violations.append(f"Buzzword found: {buzzword}")

    # Check for repetitive phrases
    for phrase in FRAMEWORK_CONSTRAINTS["forbidden_elements"]["repetitive_phrases"]:
        count = content_lower.count(phrase.lower())
        if count > 1:
            violations.append(f"Repetitive phrase used {count} times: '{phrase}'")

    is_valid = len(violations) == 0
    return is_valid, violations


def validate_kpi_uniqueness(content: str) -> Tuple[bool, str]:
    """
    Validate that each stage has a unique KPI.

    Args:
        content: Generated markdown content

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Extract all KPIs
    kpi_pattern = r'\*\*KPI:\*\*\s*([^\n]+)'
    kpis = re.findall(kpi_pattern, content)

    # Check for duplicates
    seen_kpis = {}
    for i, kpi in enumerate(kpis, 1):
        kpi_normalized = kpi.lower().strip()
        if kpi_normalized in seen_kpis:
            return False, f"Duplicate KPI found in stages {seen_kpis[kpi_normalized]} and {i}: '{kpi}'"
        seen_kpis[kpi_normalized] = i

    return True, ""


def validate_framework_post(content: str, topic: str, custom_instructions: str | None = None) -> Dict[str, any]:
    """
    Comprehensive validation for framework-style posts.

    Args:
        content: Generated markdown content
        topic: The topic being written about
        custom_instructions: Optional user-provided Additional Instructions

    Returns:
        Dict with validation results:
        {
            "is_valid": bool,
            "word_count": int,
            "errors": List[str],
            "warnings": List[str]
        }
    """
    errors = []
    warnings = []

    # Only validate if this is a framework topic
    if not is_framework_topic(topic, custom_instructions):
        return {
            "is_valid": True,
            "word_count": count_words(content),
            "errors": [],
            "warnings": ["Not a framework topic - skipping framework validation"]
        }

    # Word count validation
    word_count = count_words(content)
    min_words = FRAMEWORK_CONSTRAINTS["word_limit"]["min"]
    max_words = FRAMEWORK_CONSTRAINTS["word_limit"]["max"]

    is_valid, error = validate_word_count(content, min_words, max_words)
    if not is_valid:
        errors.append(error)

    # Structure validation
    is_valid, error = validate_framework_structure(content)
    if not is_valid:
        errors.append(error)

    # Required elements validation
    is_valid, missing = validate_required_elements(content, topic)
    if not is_valid:
        errors.extend([f"Missing required element: {elem}" for elem in missing])

    # Forbidden elements validation
    is_valid, violations = validate_forbidden_elements(content)
    if not is_valid:
        warnings.extend(violations)  # Warnings, not hard errors

    # KPI uniqueness validation
    is_valid, error = validate_kpi_uniqueness(content)
    if not is_valid:
        errors.append(error)

    return {
        "is_valid": len(errors) == 0,
        "word_count": word_count,
        "errors": errors,
        "warnings": warnings
    }


def generate_validation_report(validation_result: Dict[str, any]) -> str:
    """
    Generate a human-readable validation report.

    Args:
        validation_result: Result from validate_framework_post()

    Returns:
        Formatted string report
    """
    report = []
    report.append("=" * 60)
    report.append("CONTENT VALIDATION REPORT")
    report.append("=" * 60)

    if validation_result["is_valid"]:
        report.append("✅ VALIDATION PASSED")
    else:
        report.append("❌ VALIDATION FAILED")

    report.append(f"\nWord Count: {validation_result['word_count']}")

    if validation_result["errors"]:
        report.append("\n🚨 ERRORS:")
        for error in validation_result["errors"]:
            report.append(f"  - {error}")

    if validation_result["warnings"]:
        report.append("\n⚠️  WARNINGS:")
        for warning in validation_result["warnings"]:
            report.append(f"  - {warning}")

    report.append("=" * 60)
    return "\n".join(report)
