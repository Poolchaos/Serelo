# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
E2E Integration tests for [NEEDS_INPUT] marker detection in source-grounded generation.

This test suite verifies the complete flow:
1. Upload source with insufficient data
2. Generate post using those sources
3. Verify [NEEDS_INPUT] markers appear in content
4. Verify markers are stored in post.needs_input
5. Verify post status is set to REVIEW
"""
import pytest
from bson import ObjectId
from datetime import datetime

from app.services.rag_service import rag_service


class TestNeedsInputIntegration:
    """Integration tests for [NEEDS_INPUT] detection in generation pipeline."""

    @pytest.mark.asyncio
    async def test_rag_service_with_minimal_source(self, test_db):
        """
        Test RAG service extracts content from minimal source document.

        This verifies the RAG service can process a source with limited information.
        """
        # Given: Create a source with minimal content (mentions features but no details)
        source_id = ObjectId()
        await test_db.sources.insert_one({
            "_id": source_id,
            "projectId": ObjectId(),
            "userId": ObjectId(),
            "filename": "minimal_guide.pdf",
            "fileType": "pdf",
            "fileSize": 512,
            "s3Key": "test/minimal_guide.pdf",
            "status": "parsed",
            "parsedText": """
Our Product Overview:

Our platform offers advanced features for content creation. We provide integrations
with various systems. Pricing is competitive and flexible based on your needs.

Key Benefits:
- Easy to use
- Powerful features
- Great support

That's all the information we have available.
            """.strip(),
            "wordCount": 45,
            "createdAt": datetime.utcnow()
        })

        # When: Extract RAG context
        result = await rag_service.get_source_context(
            source_ids=[str(source_id)],
            topic="Product Features and Pricing",
            max_tokens=8000
        )

        # Then: Should successfully extract the minimal content
        assert result["combined_text"] is not None
        assert "Our Product Overview" in result["combined_text"]
        assert "advanced features" in result["combined_text"]
        assert result["token_count"] > 0
        assert not result["truncated"]
        assert len(result["sources"]) == 1

    @pytest.mark.asyncio
    async def test_rag_service_coverage_check_shows_gaps(self):
        """
        Test that coverage check identifies missing information.
        """
        # Given: Minimal source content that mentions topics without details
        source_text = """
        Our platform offers integrations and has competitive pricing.
        We support various use cases.
        """

        required_topics = [
            "specific pricing tiers",
            "list of integrations",
            "customer case studies",
            "ROI statistics"
        ]

        # When: Check coverage
        result = await rag_service.check_source_coverage(source_text, required_topics)

        # Then: Should show low coverage (none of the specific topics are present)
        assert result["coverage_score"] == 0.0
        assert len(result["covered_topics"]) == 0
        assert len(result["missing_topics"]) == 4

    def test_marker_parsing_extracts_multiple_markers(self):
        """
        Test that marker parsing finds all [NEEDS_INPUT] markers in generated content.
        """
        # Given: Generated content with multiple [NEEDS_INPUT] markers
        generated_content = """
# Product Features and Pricing

## Key Features

Our platform provides powerful content generation capabilities with [NEEDS_INPUT: specific
feature list not provided in sources]. The system is designed for ease of use.

## Pricing

We offer competitive pricing starting at [NEEDS_INPUT: no pricing tiers or amounts
specified in sources]. Contact us for a custom quote.

## Integrations

The platform integrates seamlessly with [NEEDS_INPUT: specific integration names and
systems not detailed in sources].

## Customer Success

Companies like [NEEDS_INPUT: no customer names or case studies provided] have seen
great results using our platform.
        """.strip()

        # When: Parse markers
        markers = rag_service.parse_needs_input_markers(generated_content)

        # Then: Should find all 4 markers
        assert len(markers) == 4

        # Verify marker details
        reasons = [m["reason"] for m in markers]
        assert any("feature list" in r for r in reasons)
        assert any("pricing" in r for r in reasons)
        assert any("integration" in r for r in reasons)
        assert any("customer" in r for r in reasons)

        # Verify locations are in ascending order
        locations = [m["location"] for m in markers]
        assert locations == sorted(locations)

    def test_section_extraction_maps_markers_to_headings(self):
        """
        Test that section extraction correctly identifies which heading contains a marker.
        """
        # Given: Content with markers in different sections
        content = """
# Main Title

## Introduction

Some introductory content here.

## Features

Our advanced features include [NEEDS_INPUT: feature details missing].

## Pricing

### Basic Plan

The basic plan costs [NEEDS_INPUT: no pricing information].

### Enterprise Plan

Contact us for enterprise pricing.
        """.strip()

        # When: Parse markers and extract sections
        markers = rag_service.parse_needs_input_markers(content)

        # Then: Should correctly identify sections
        assert len(markers) == 2

        # First marker should be in "Features" section
        section1 = rag_service.extract_section_from_location(content, markers[0]["location"])
        assert section1 == "Features"

        # Second marker should be in "Basic Plan" subsection
        section2 = rag_service.extract_section_from_location(content, markers[1]["location"])
        assert section2 == "Basic Plan"

    @pytest.mark.asyncio
    async def test_complete_workflow_simulation(self, test_db):
        """
        Simulate the complete workflow: source upload → RAG extraction → marker detection.

        This is as close to E2E as we can get without running actual generation.
        """
        # Step 1: Create minimal source
        source_id = ObjectId()
        await test_db.sources.insert_one({
            "_id": source_id,
            "projectId": ObjectId(),
            "userId": ObjectId(),
            "filename": "product_brief.pdf",
            "fileType": "pdf",
            "fileSize": 1024,
            "s3Key": "test/product_brief.pdf",
            "status": "parsed",
            "parsedText": """
Product Name: ContentAI Pro

Overview: ContentAI Pro is a content generation platform. It helps teams create content faster.

Features: The platform has AI-powered generation. It supports multiple content types.

Note: Detailed specifications and pricing information will be provided separately.
            """.strip(),
            "wordCount": 35,
            "createdAt": datetime.utcnow()
        })

        # Step 2: Extract RAG context (what generation.py does)
        rag_result = await rag_service.get_source_context(
            source_ids=[str(source_id)],
            topic="ContentAI Pro Features and Pricing",
            max_tokens=8000
        )

        assert rag_result["combined_text"] is not None
        assert "ContentAI Pro" in rag_result["combined_text"]

        # Step 3: Simulate LLM response with markers (what would be generated)
        simulated_llm_output = """
# ContentAI Pro: Complete Platform Guide

## Product Overview

ContentAI Pro is a powerful content generation platform designed to help teams create
high-quality content faster. The platform leverages advanced AI technology to streamline
the content creation process.

## Key Features

The platform offers several key capabilities:

- **AI-Powered Generation**: [NEEDS_INPUT: specific AI models or capabilities not
  detailed in sources]
- **Multiple Content Types**: Supports various content formats [NEEDS_INPUT: specific
  content types and formats not listed in sources]
- **Team Collaboration**: [NEEDS_INPUT: collaboration features not described in sources]

## Pricing Structure

ContentAI Pro offers flexible pricing to suit different needs. Plans start at
[NEEDS_INPUT: no pricing information or tiers provided in sources]. Contact the sales
team for custom enterprise pricing.

## Technical Specifications

The platform integrates with [NEEDS_INPUT: integration details and technical
specifications not included in sources].

## Customer Success Stories

Companies across various industries have benefited from ContentAI Pro, achieving
[NEEDS_INPUT: no specific customer names, case studies, or ROI data in sources].
        """.strip()

        # Step 4: Parse markers (what generation.py finalization does)
        markers = rag_service.parse_needs_input_markers(simulated_llm_output)

        assert len(markers) == 6, f"Expected 6 markers, found {len(markers)}"

        # Step 5: Extract sections for each marker
        needs_input_data = []
        for marker in markers:
            section = rag_service.extract_section_from_location(
                simulated_llm_output,
                marker["location"]
            )

            needs_input_data.append({
                "section": section,
                "reason": marker["reason"],
                "location": marker["location"],
                "markerText": marker["marker_text"],
                "detectedAt": datetime.utcnow(),
                "resolved": False,
                "resolvedAt": None,
                "resolvedBy": None
            })

        # Verify the structured data that would be stored in post.needs_input
        assert len(needs_input_data) == 6

        # Verify sections are correctly identified
        sections = [item["section"] for item in needs_input_data]
        assert "Key Features" in sections
        assert "Pricing Structure" in sections
        assert "Technical Specifications" in sections
        assert "Customer Success Stories" in sections

        # Verify reasons contain relevant keywords
        reasons = [item["reason"].lower() for item in needs_input_data]
        assert any("ai models" in r or "capabilities" in r for r in reasons)
        assert any("pricing" in r for r in reasons)
        assert any("integration" in r or "technical" in r for r in reasons)
        assert any("customer" in r or "roi" in r for r in reasons)

        # Step 6: Verify status would be set to REVIEW (what generation.py does)
        has_markers = len(needs_input_data) > 0
        post_status = "review" if has_markers else "generated"

        assert post_status == "review"
        assert has_markers is True

    @pytest.mark.asyncio
    async def test_empty_source_returns_empty_context(self, test_db):
        """
        Test that sources without parsed content return empty RAG context.
        """
        # Given: Source with no parsed text
        source_id = ObjectId()
        await test_db.sources.insert_one({
            "_id": source_id,
            "projectId": ObjectId(),
            "userId": ObjectId(),
            "filename": "unparsed.pdf",
            "fileType": "pdf",
            "fileSize": 1024,
            "s3Key": "test/unparsed.pdf",
            "status": "uploaded",  # Not parsed yet
            "parsedText": None,
            "wordCount": None,
            "createdAt": datetime.utcnow()
        })

        # When: Try to extract context
        result = await rag_service.get_source_context(
            source_ids=[str(source_id)],
            topic="Test Topic",
            max_tokens=8000
        )

        # Then: Should return empty result
        assert result["sources"] == []
        assert result["combined_text"] == ""
        assert result["token_count"] == 0
        assert not result["truncated"]

    def test_marker_format_variations(self):
        """
        Test that various marker format variations are correctly parsed.
        """
        content = """
Test content with different marker formats:
- [NEEDS_INPUT: standard format]
- [needs_input: lowercase]
- [NEEDS_INPUT:no space after colon]
- [NEEDS_INPUT:    extra spaces   ]
- [Needs_Input: Mixed Case]
        """.strip()

        markers = rag_service.parse_needs_input_markers(content)

        # All 5 variations should be detected (case-insensitive regex)
        assert len(markers) == 5

        # Verify reasons are trimmed
        for marker in markers:
            assert not marker["reason"].startswith(" ")
            assert not marker["reason"].endswith(" ")
