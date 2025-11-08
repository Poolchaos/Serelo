# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for RAG (Retrieval-Augmented Generation) service."""
import pytest
from bson import ObjectId
from datetime import datetime

from app.services.rag_service import rag_service


class TestGetSourceContext:
    """Tests for get_source_context method."""

    @pytest.mark.asyncio
    async def test_get_source_context_with_valid_sources(self, test_db):
        """Test retrieving and combining valid parsed sources."""
        # Given: Insert test sources into DB
        source1_id = ObjectId()
        source2_id = ObjectId()

        await test_db.sources.insert_many([
            {
                "_id": source1_id,
                "projectId": ObjectId(),
                "userId": ObjectId(),
                "filename": "guide.pdf",
                "fileType": "pdf",
                "fileSize": 1024,
                "s3Key": "test/guide.pdf",
                "status": "parsed",
                "parsedText": "This is the content of the first source document.",
                "wordCount": 9,
                "createdAt": datetime.utcnow()
            },
            {
                "_id": source2_id,
                "projectId": ObjectId(),
                "userId": ObjectId(),
                "filename": "manual.docx",
                "fileType": "docx",
                "fileSize": 2048,
                "s3Key": "test/manual.docx",
                "status": "parsed",
                "parsedText": "This is the content of the second source document.",
                "wordCount": 9,
                "createdAt": datetime.utcnow()
            }
        ])

        # When: Get source context
        result = await rag_service.get_source_context(
            source_ids=[str(source1_id), str(source2_id)],
            topic="test topic",
            max_tokens=8000
        )

        # Then: Verify combined text includes both sources with separators
        assert result is not None
        assert len(result["sources"]) == 2
        assert "guide.pdf" in result["combined_text"]
        assert "manual.docx" in result["combined_text"]
        assert "SOURCE 1:" in result["combined_text"]
        assert "SOURCE 2:" in result["combined_text"]
        assert result["token_count"] > 0
        assert not result["truncated"]
        assert "guide.pdf" in result["source_filenames"]
        assert "manual.docx" in result["source_filenames"]

    @pytest.mark.asyncio
    async def test_get_source_context_with_empty_source_ids(self, test_db):
        """Test that empty source_ids raises ValueError."""
        with pytest.raises(ValueError, match="source_ids cannot be empty"):
            await rag_service.get_source_context(
                source_ids=[],
                topic="test topic",
                max_tokens=8000
            )

    @pytest.mark.asyncio
    async def test_get_source_context_with_invalid_ids(self, test_db):
        """Test handling of non-existent source IDs."""
        # When: Request non-existent source IDs
        result = await rag_service.get_source_context(
            source_ids=[str(ObjectId()), str(ObjectId())],
            topic="test topic",
            max_tokens=8000
        )

        # Then: Should return empty result
        assert result["sources"] == []
        assert result["combined_text"] == ""
        assert result["token_count"] == 0
        assert not result["truncated"]
        assert result["source_filenames"] == []

    @pytest.mark.asyncio
    async def test_get_source_context_with_unparsed_sources(self, test_db):
        """Test that only parsed sources are retrieved."""
        # Given: Insert sources with different statuses
        parsed_id = ObjectId()
        unparsed_id = ObjectId()

        await test_db.sources.insert_many([
            {
                "_id": parsed_id,
                "projectId": ObjectId(),
                "userId": ObjectId(),
                "filename": "parsed.pdf",
                "fileType": "pdf",
                "fileSize": 1024,
                "s3Key": "test/parsed.pdf",
                "status": "parsed",
                "parsedText": "This source is parsed.",
                "wordCount": 4,
                "createdAt": datetime.utcnow()
            },
            {
                "_id": unparsed_id,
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
            }
        ])

        # When: Request both source IDs
        result = await rag_service.get_source_context(
            source_ids=[str(parsed_id), str(unparsed_id)],
            topic="test topic",
            max_tokens=8000
        )

        # Then: Only parsed source should be included
        assert len(result["sources"]) == 1
        assert result["sources"][0]["filename"] == "parsed.pdf"
        assert "This source is parsed." in result["combined_text"]

    @pytest.mark.asyncio
    async def test_get_source_context_token_truncation(self, test_db):
        """Test that large sources are truncated to max_tokens."""
        # Given: Insert source with large content
        source_id = ObjectId()
        large_text = "word " * 10000  # ~40,000 characters, ~10,000 tokens

        await test_db.sources.insert_one({
            "_id": source_id,
            "projectId": ObjectId(),
            "userId": ObjectId(),
            "filename": "large.pdf",
            "fileType": "pdf",
            "fileSize": len(large_text),
            "s3Key": "test/large.pdf",
            "status": "parsed",
            "parsedText": large_text,
            "wordCount": 10000,
            "createdAt": datetime.utcnow()
        })

        # When: Get source context with small max_tokens
        result = await rag_service.get_source_context(
            source_ids=[str(source_id)],
            topic="test topic",
            max_tokens=100  # Very small limit
        )

        # Then: Content should be truncated
        assert result["truncated"]
        assert result["token_count"] == 100
        assert "[...CONTENT TRUNCATED...]" in result["combined_text"]


class TestCheckSourceCoverage:
    """Tests for check_source_coverage method."""

    @pytest.mark.asyncio
    async def test_check_source_coverage_full_coverage(self):
        """Test checking coverage when all topics are present."""
        source_text = "This document discusses artificial intelligence, machine learning, and neural networks."
        required_topics = ["artificial intelligence", "machine learning", "neural networks"]

        result = await rag_service.check_source_coverage(source_text, required_topics)

        assert result["coverage_score"] == 1.0
        assert len(result["covered_topics"]) == 3
        assert len(result["missing_topics"]) == 0

    @pytest.mark.asyncio
    async def test_check_source_coverage_partial_coverage(self):
        """Test checking coverage when some topics are missing."""
        source_text = "This document discusses artificial intelligence and machine learning."
        required_topics = ["artificial intelligence", "machine learning", "neural networks"]

        result = await rag_service.check_source_coverage(source_text, required_topics)

        assert result["coverage_score"] == pytest.approx(0.666, abs=0.01)
        assert len(result["covered_topics"]) == 2
        assert "neural networks" in result["missing_topics"]

    @pytest.mark.asyncio
    async def test_check_source_coverage_no_coverage(self):
        """Test checking coverage when no topics are present."""
        source_text = "This document discusses completely unrelated content."
        required_topics = ["artificial intelligence", "machine learning"]

        result = await rag_service.check_source_coverage(source_text, required_topics)

        assert result["coverage_score"] == 0.0
        assert len(result["covered_topics"]) == 0
        assert len(result["missing_topics"]) == 2

    @pytest.mark.asyncio
    async def test_check_source_coverage_case_insensitive(self):
        """Test that coverage checking is case-insensitive."""
        source_text = "This document discusses ARTIFICIAL INTELLIGENCE."
        required_topics = ["artificial intelligence"]

        result = await rag_service.check_source_coverage(source_text, required_topics)

        assert result["coverage_score"] == 1.0
        assert "artificial intelligence" in result["covered_topics"]

    @pytest.mark.asyncio
    async def test_check_source_coverage_empty_source(self):
        """Test that empty source_text raises ValueError."""
        with pytest.raises(ValueError, match="source_text cannot be empty"):
            await rag_service.check_source_coverage("", ["topic"])

    @pytest.mark.asyncio
    async def test_check_source_coverage_invalid_topics(self):
        """Test that invalid required_topics raises ValueError."""
        with pytest.raises(ValueError, match="required_topics must be a non-empty list"):
            await rag_service.check_source_coverage("some text", [])


class TestParseNeedsInputMarkers:
    """Tests for parse_needs_input_markers method."""

    def test_parse_single_marker(self):
        """Test parsing a single [NEEDS_INPUT] marker."""
        text = "Some content. [NEEDS_INPUT: Missing statistics about user adoption] More content."

        markers = rag_service.parse_needs_input_markers(text)

        assert len(markers) == 1
        assert markers[0]["reason"] == "Missing statistics about user adoption"
        assert markers[0]["marker_text"] == "[NEEDS_INPUT: Missing statistics about user adoption]"
        assert markers[0]["location"] > 0

    def test_parse_multiple_markers(self):
        """Test parsing multiple [NEEDS_INPUT] markers."""
        text = """
        Section 1: [NEEDS_INPUT: Missing data about pricing]
        Section 2: [NEEDS_INPUT: Need customer testimonials]
        Section 3: Some complete content.
        """

        markers = rag_service.parse_needs_input_markers(text)

        assert len(markers) == 2
        assert any("pricing" in m["reason"] for m in markers)
        assert any("testimonials" in m["reason"] for m in markers)

    def test_parse_case_insensitive(self):
        """Test that marker parsing is case-insensitive."""
        text = "Content with [needs_input: lowercase marker] and [NEEDS_INPUT: uppercase marker]."

        markers = rag_service.parse_needs_input_markers(text)

        assert len(markers) == 2

    def test_parse_with_extra_whitespace(self):
        """Test parsing markers with varying whitespace."""
        text = "Content with [NEEDS_INPUT:    lots of spaces   ] marker."

        markers = rag_service.parse_needs_input_markers(text)

        assert len(markers) == 1
        assert markers[0]["reason"] == "lots of spaces"

    def test_parse_no_markers(self):
        """Test parsing text with no markers."""
        text = "This is complete content with no markers."

        markers = rag_service.parse_needs_input_markers(text)

        assert len(markers) == 0

    def test_parse_empty_text_raises_error(self):
        """Test that empty text raises ValueError."""
        with pytest.raises(ValueError, match="text cannot be empty"):
            rag_service.parse_needs_input_markers("")


class TestExtractSectionFromLocation:
    """Tests for extract_section_from_location method."""

    def test_extract_h2_section(self):
        """Test extracting H2 section heading."""
        markdown = """
# Main Title

## Introduction

Some intro text here.

## Features

More content with [NEEDS_INPUT: missing data].
"""
        # Location points to text under "Features"
        location = markdown.index("[NEEDS_INPUT")

        section = rag_service.extract_section_from_location(markdown, location)

        assert section == "Features"

    def test_extract_h3_section(self):
        """Test extracting H3 section heading."""
        markdown = """
## Main Section

### Subsection One

Some content here.

### Subsection Two

Content with marker at this location.
"""
        location = markdown.index("marker at")

        section = rag_service.extract_section_from_location(markdown, location)

        assert section == "Subsection Two"

    def test_extract_closest_heading(self):
        """Test that the closest (most recent) heading is returned."""
        markdown = """
## Section A

### Subsection A1

### Subsection A2

Text at this location.
"""
        location = markdown.index("Text at this")

        section = rag_service.extract_section_from_location(markdown, location)

        # Should return the closest heading (A2, not A or A1)
        assert section == "Subsection A2"

    def test_extract_no_heading_found(self):
        """Test when no heading exists before location."""
        markdown = "Some text without any headings."
        location = 10

        section = rag_service.extract_section_from_location(markdown, location)

        assert section is None

    def test_extract_invalid_location_raises_error(self):
        """Test that invalid location raises ValueError."""
        markdown = "Some text"

        with pytest.raises(ValueError, match="location .* out of bounds"):
            rag_service.extract_section_from_location(markdown, 1000)

    def test_extract_empty_markdown_raises_error(self):
        """Test that empty markdown raises ValueError."""
        with pytest.raises(ValueError, match="markdown cannot be empty"):
            rag_service.extract_section_from_location("", 0)

    def test_extract_negative_location_raises_error(self):
        """Test that negative location raises ValueError."""
        with pytest.raises(ValueError, match="location .* out of bounds"):
            rag_service.extract_section_from_location("Some text", -1)
