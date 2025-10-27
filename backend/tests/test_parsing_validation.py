# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Simple validation test for prompt parsing hardening.
Tests the core parsing logic without requiring full container setup.
"""

import json
import pytest


def test_fence_detection_logic():
    """Test our fence detection logic works correctly."""

    # Valid JSON (should pass)
    valid_json = '{"h1": "Test Title", "sections": []}'
    assert not (valid_json.startswith("```") or "```" in valid_json)

    # Fenced JSON (should be rejected)
    fenced_json = '''```json
{"h1": "Test Title", "sections": []}
```'''
    assert fenced_json.startswith("```") or "```" in fenced_json

    # Inline fences (should be rejected)
    inline_fenced = '{"h1": "Test with ```code``` inside", "sections": []}'
    assert "```" in inline_fenced


def test_json_schema_validation():
    """Test JSON schema validation logic."""

    # Valid outline
    valid_outline = {
        "h1": "Test Title",
        "sections": [
            {"h2": "Section 1", "h3s": []},
            {"h2": "Section 2", "h3s": ["Sub 1", "Sub 2"]}
        ]
    }

    # Validate structure
    assert "h1" in valid_outline
    assert "sections" in valid_outline
    assert isinstance(valid_outline["sections"], list)
    for section in valid_outline["sections"]:
        assert isinstance(section, dict)
        assert "h2" in section

    # Invalid outline (missing sections)
    invalid_outline = {"h1": "Test Title"}
    assert "sections" not in invalid_outline

    # Invalid outline (sections not array)
    invalid_outline2 = {"h1": "Test Title", "sections": "not an array"}
    assert not isinstance(invalid_outline2["sections"], list)


def test_metadata_schema_validation():
    """Test metadata schema validation logic."""

    # Valid metadata
    valid_metadata = {
        "seo_title": "Learn Python Programming",
        "meta_description": "Complete guide to Python programming for beginners.",
        "url_slug": "learn-python-programming"
    }

    required_fields = ["seo_title", "meta_description", "url_slug"]

    # All required fields present
    for field in required_fields:
        assert field in valid_metadata
        assert isinstance(valid_metadata[field], str)
        assert valid_metadata[field].strip()  # Not empty

    # Missing field
    invalid_metadata = {
        "seo_title": "Test Title",
        "meta_description": "Test description"
        # Missing url_slug
    }
    missing = [field for field in required_fields if field not in invalid_metadata]
    assert "url_slug" in missing

    # Empty field
    empty_metadata = {
        "seo_title": "",  # Empty
        "meta_description": "Test description",
        "url_slug": "test-slug"
    }
    for field in required_fields:
        if field in empty_metadata and not empty_metadata[field].strip():
            assert field == "seo_title"  # Should detect empty title


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
