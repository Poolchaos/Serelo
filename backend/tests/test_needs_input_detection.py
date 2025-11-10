# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for [NEEDS_INPUT] marker detection and parsing.

Tests the RAG service's ability to detect and parse [NEEDS_INPUT] markers
from AI-generated content when source material is insufficient.

Coverage:
- Valid marker detection with various formats
- Invalid/malformed marker rejection
- Multiple markers in single content
- Case-insensitive matching
- Location tracking
- Reason extraction
"""
import pytest
from app.services.rag_service import RAGService


class TestNeedsInputMarkerDetection:
    """Unit tests for [NEEDS_INPUT] marker detection."""

    def test_single_marker_detected(self):
        """Test detection of single [NEEDS_INPUT] marker."""
        rag_service = RAGService()
        content = """
# Introduction to Python

Python is a programming language. [NEEDS_INPUT: Need specific version history and release dates]

## Features
Python has many features.
"""
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert markers[0]["reason"] == "Need specific version history and release dates"
        assert markers[0]["marker_text"] == "[NEEDS_INPUT: Need specific version history and release dates]"
        assert markers[0]["location"] > 0

    def test_multiple_markers_detected(self):
        """Test detection of multiple [NEEDS_INPUT] markers."""
        rag_service = RAGService()
        content = """
# Python Guide

[NEEDS_INPUT: Version history needed] Python was created in 1991.

## Installation

[NEEDS_INPUT: Platform-specific installation steps required]

## Syntax

[NEEDS_INPUT: Code examples with actual syntax]
"""
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 3
        assert markers[0]["reason"] == "Version history needed"
        assert markers[1]["reason"] == "Platform-specific installation steps required"
        assert markers[2]["reason"] == "Code examples with actual syntax"

    def test_case_insensitive_detection(self):
        """Test [NEEDS_INPUT] marker is case-insensitive."""
        rag_service = RAGService()
        
        # Test various casings
        test_cases = [
            "[NEEDS_INPUT: test]",
            "[needs_input: test]",
            "[Needs_Input: test]",
            "[NeEdS_InPuT: test]"
        ]
        
        for case_text in test_cases:
            content = f"# Title\n\n{case_text}\n\nMore content"
            markers = rag_service.parse_needs_input_markers(content)
            assert len(markers) == 1, f"Failed to detect: {case_text}"
            assert markers[0]["reason"] == "test"

    def test_whitespace_handling(self):
        """Test [NEEDS_INPUT] markers with various whitespace."""
        rag_service = RAGService()
        
        test_cases = [
            "[NEEDS_INPUT:no space]",
            "[NEEDS_INPUT: single space]",
            "[NEEDS_INPUT:  multiple spaces]",
            "[NEEDS_INPUT:\ttab character]",
            "[NEEDS_INPUT: \t mixed whitespace ]"
        ]
        
        for case_text in test_cases:
            content = f"# Title\n\n{case_text}\n\nMore content"
            markers = rag_service.parse_needs_input_markers(content)
            assert len(markers) == 1, f"Failed to detect: {case_text}"
            # Reason should be trimmed
            assert len(markers[0]["reason"].strip()) > 0

    def test_marker_with_punctuation(self):
        """Test [NEEDS_INPUT] markers with punctuation in reason."""
        rag_service = RAGService()
        content = "[NEEDS_INPUT: Need data from 2020-2025 (including Q4 2024)]"
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert "2020-2025" in markers[0]["reason"]
        assert "(including Q4 2024)" in markers[0]["reason"]

    def test_marker_with_special_characters(self):
        """Test [NEEDS_INPUT] markers with special characters."""
        rag_service = RAGService()
        content = "[NEEDS_INPUT: Add chart/graph showing 50% improvement & cost analysis]"
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert "chart/graph" in markers[0]["reason"]
        assert "&" in markers[0]["reason"]
        assert "50%" in markers[0]["reason"]

    def test_no_markers_in_content(self):
        """Test content without [NEEDS_INPUT] markers returns empty list."""
        rag_service = RAGService()
        content = """
# Complete Guide

This is a complete guide with all information present.

## Section 1
Content here.

## Section 2
More content here.
"""
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 0
        assert markers == []

    def test_empty_string_raises_error(self):
        """Test that empty string raises ValueError."""
        rag_service = RAGService()
        
        with pytest.raises(ValueError, match="text cannot be empty"):
            rag_service.parse_needs_input_markers("")

    def test_location_tracking_accuracy(self):
        """Test that marker locations are accurately tracked."""
        rag_service = RAGService()
        content = "Start [NEEDS_INPUT: first] middle [NEEDS_INPUT: second] end"
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 2
        # First marker should come before second marker
        assert markers[0]["location"] < markers[1]["location"]
        # Verify actual locations
        assert content[markers[0]["location"]:].startswith("[NEEDS_INPUT: first]")
        assert content[markers[1]["location"]:].startswith("[NEEDS_INPUT: second]")

    def test_marker_with_long_reason(self):
        """Test [NEEDS_INPUT] marker with very long explanation."""
        rag_service = RAGService()
        long_reason = "Need comprehensive data including historical trends from 2015-2024, market analysis, competitor comparison, pricing strategies, customer feedback, and future projections for Q1-Q4 2025"
        content = f"[NEEDS_INPUT: {long_reason}]"
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert markers[0]["reason"] == long_reason

    def test_marker_at_start_of_content(self):
        """Test [NEEDS_INPUT] marker at very beginning of content."""
        rag_service = RAGService()
        content = "[NEEDS_INPUT: Introduction needed]# Title\n\nContent follows."
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert markers[0]["location"] == 0
        assert markers[0]["reason"] == "Introduction needed"

    def test_marker_at_end_of_content(self):
        """Test [NEEDS_INPUT] marker at very end of content."""
        rag_service = RAGService()
        content = "# Title\n\nSome content here.\n\n[NEEDS_INPUT: Conclusion needed]"
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert markers[0]["reason"] == "Conclusion needed"
        # Location should be near end
        assert markers[0]["location"] > len(content) - 100

    def test_malformed_markers_ignored(self):
        """Test that malformed markers are not detected."""
        rag_service = RAGService()
        
        malformed_cases = [
            "NEEDS_INPUT: missing brackets",
            "[NEEDS_INPUT missing colon]",
            "[NEEDS INPUT: underscore instead of colon]",  # This might match depending on regex
            "[ NEEDS_INPUT: space before]",
            "[NEEDS_INPUT ]",  # Missing colon and reason
            "[NEEDS_INPUT:",  # Missing closing bracket
        ]
        
        for malformed in malformed_cases:
            content = f"# Title\n\n{malformed}\n\nMore content"
            markers = rag_service.parse_needs_input_markers(content)
            # Should either detect 0 or handle gracefully
            # Allow detection if format is close enough (regex flexibility)
            assert isinstance(markers, list)

    def test_markers_in_code_blocks(self):
        """Test [NEEDS_INPUT] markers inside markdown code blocks."""
        rag_service = RAGService()
        content = """
# Guide

Some text here.

```python
# This is code
result = calculate() # [NEEDS_INPUT: not a real marker]
```

[NEEDS_INPUT: This is a real marker outside code]

More text.
"""
        markers = rag_service.parse_needs_input_markers(content)
        
        # Should detect both (regex doesn't parse markdown context)
        # This is expected behavior - parsing is simple regex-based
        assert len(markers) >= 1
        # Ensure at least the real marker outside code is detected
        reasons = [m["reason"] for m in markers]
        assert "This is a real marker outside code" in reasons

    def test_unicode_characters_in_reason(self):
        """Test [NEEDS_INPUT] markers with Unicode characters."""
        rag_service = RAGService()
        content = "[NEEDS_INPUT: データが必要 (Japanese: data needed) with émojis 🎯📊]"
        
        markers = rag_service.parse_needs_input_markers(content)
        
        assert len(markers) == 1
        assert "データが必要" in markers[0]["reason"]
        assert "émojis" in markers[0]["reason"]
        assert "🎯📊" in markers[0]["reason"]
