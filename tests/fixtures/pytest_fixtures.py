# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Pytest fixtures for quality system and generation testing.

Import these fixtures in test files with:
    from tests.fixtures.pytest_fixtures import *
"""
import pytest
from typing import Dict, List

from tests.fixtures.quality_fixtures import (
    get_sample_outline,
    get_sample_sources,
    get_sample_metadata,
    get_sample_technical_metadata,
    get_sample_guardrails,
    SAMPLE_SECTION_HIGH_QUALITY,
    SAMPLE_SECTION_REDUNDANT,
    SAMPLE_SECTION_TOO_SHORT,
    SAMPLE_SECTION_NO_TECHNICAL,
)

from tests.fixtures.llm_fixtures import (
    get_mock_outline_response,
    get_mock_section_response,
    get_mock_metadata_response,
    MOCK_INVALID_JSON_RESPONSE,
    MOCK_INCOMPLETE_OUTLINE_RESPONSE,
    MOCK_EMPTY_RESPONSE,
)


@pytest.fixture
def sample_outline_feature() -> Dict:
    """Get a sample outline for a feature-length post."""
    return get_sample_outline("feature")


@pytest.fixture
def sample_outline_snippet() -> Dict:
    """Get a sample outline for a snippet-length post."""
    return get_sample_outline("snippet")


@pytest.fixture
def sample_outline_deepdive() -> Dict:
    """Get a sample outline for a deep-dive post."""
    return get_sample_outline("deep-dive")


@pytest.fixture
def sample_sources() -> List[Dict]:
    """Get sample source documents for generation."""
    return get_sample_sources()


@pytest.fixture
def sample_metadata() -> Dict:
    """Get sample SEO metadata."""
    return get_sample_metadata()


@pytest.fixture
def sample_technical_metadata() -> Dict:
    """Get sample technical implementation metadata."""
    return get_sample_technical_metadata()


@pytest.fixture
def sample_guardrails_healthcare() -> Dict:
    """Get sample guardrails for healthcare domain."""
    return get_sample_guardrails("healthcare")


@pytest.fixture
def sample_guardrails_finance() -> Dict:
    """Get sample guardrails for finance domain."""
    return get_sample_guardrails("finance")


@pytest.fixture
def high_quality_section() -> str:
    """Get a high-quality section with technical details."""
    return SAMPLE_SECTION_HIGH_QUALITY


@pytest.fixture
def redundant_section() -> str:
    """Get a redundant section for testing redundancy detection."""
    return SAMPLE_SECTION_REDUNDANT


@pytest.fixture
def short_section() -> str:
    """Get a too-short section for testing validation."""
    return SAMPLE_SECTION_TOO_SHORT


@pytest.fixture
def non_technical_section() -> str:
    """Get a section without technical details."""
    return SAMPLE_SECTION_NO_TECHNICAL


@pytest.fixture
def mock_outline_response() -> Dict:
    """Get a mock LLM response for outline generation."""
    return get_mock_outline_response()


@pytest.fixture
def mock_section_intro_response() -> Dict:
    """Get a mock LLM response for intro section generation."""
    return get_mock_section_response("intro")


@pytest.fixture
def mock_section_technical_response() -> Dict:
    """Get a mock LLM response for technical section generation."""
    return get_mock_section_response("technical")


@pytest.fixture
def mock_section_conclusion_response() -> Dict:
    """Get a mock LLM response for conclusion section generation."""
    return get_mock_section_response("conclusion")


@pytest.fixture
def mock_metadata_response() -> Dict:
    """Get a mock LLM response for metadata generation."""
    return get_mock_metadata_response()


@pytest.fixture
def mock_invalid_json_response() -> str:
    """Get a mock response with JSON in code fences (invalid)."""
    return MOCK_INVALID_JSON_RESPONSE


@pytest.fixture
def mock_incomplete_outline_response() -> str:
    """Get a mock response with incomplete outline data."""
    return MOCK_INCOMPLETE_OUTLINE_RESPONSE


@pytest.fixture
def mock_empty_response() -> str:
    """Get an empty mock response for error testing."""
    return MOCK_EMPTY_RESPONSE


@pytest.fixture
def sample_post_for_scoring() -> Dict:
    """
    Get a complete sample post structure for quality scoring tests.

    Returns a post dict with content, technical metadata, and section budgets
    suitable for passing to score_post_quality().
    """
    return {
        "content": SAMPLE_SECTION_HIGH_QUALITY * 3,  # ~900 words
        "technicalMetadata": get_sample_technical_metadata(),
        "sectionBudgets": [
            {"sectionIndex": 0, "heading": "Introduction", "minWords": 120, "maxWords": 180, "actualWords": 150},
            {"sectionIndex": 1, "heading": "Technical Details", "minWords": 200, "maxWords": 300, "actualWords": 250},
            {"sectionIndex": 2, "heading": "Implementation", "minWords": 200, "maxWords": 300, "actualWords": 280},
            {"sectionIndex": 3, "heading": "Conclusion", "minWords": 120, "maxWords": 180, "actualWords": 140},
        ]
    }


@pytest.fixture
def sample_content_blocks() -> List[Dict]:
    """Get sample content blocks for redundancy testing."""
    from app.models.post import ContentBlock
    return [
        ContentBlock(
            heading="Introduction to AI",
            level=2,
            content="Artificial intelligence is transforming healthcare through advanced diagnostic capabilities.",
            word_count=10
        ),
        ContentBlock(
            heading="Deep Learning Models",
            level=2,
            content="Deep learning models use neural networks to analyze medical images with high accuracy.",
            word_count=15
        ),
        ContentBlock(
            heading="Implementation Challenges",
            level=2,
            content="Healthcare organizations face integration challenges when deploying AI diagnostic systems.",
            word_count=11
        ),
    ]
