# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Static prompt quality tests - validates prompt text compliance with quality rubric.

These tests analyze prompt string content directly without calling LLMs,
ensuring all prompts meet production quality standards.

Covers:
- Contract block presence and format
- Determinism requirements (temperature, language)
- Safety checks (no speculation, input validation)
- I18n compliance (no hardcoded strings)
- Parse safety (format requirements, delimiters)
"""

import re
import pytest
from pathlib import Path


class TestPromptStaticLinting:
    """Static analysis of prompt strings for quality compliance."""

    def test_json_prompts_forbid_fences(self):
        """JSON prompts must explicitly forbid code fences and backticks."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt

        # Test outline prompt
        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert "no code fences" in outline_prompt, "Outline prompt must forbid code fences"
        assert "no backticks" in outline_prompt, "Outline prompt must forbid backticks"
        assert "no markdown" in outline_prompt, "Outline prompt must forbid markdown"

        # Test metadata prompt
        metadata_prompt = get_metadata_prompt("Test content")
        assert "no code fences" in metadata_prompt, "Metadata prompt must forbid code fences"
        assert "no backticks" in metadata_prompt, "Metadata prompt must forbid backticks"
        assert "no markdown" in metadata_prompt, "Metadata prompt must forbid markdown"

    def test_json_prompts_have_start_end_delimiters(self):
        """JSON prompts must specify exact start/end delimiters."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt

        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert 'START with "{"' in outline_prompt, "Outline prompt must specify JSON start delimiter"
        assert 'END with "}"' in outline_prompt, "Outline prompt must specify JSON end delimiter"

        metadata_prompt = get_metadata_prompt("Test content")
        assert 'START with "{"' in metadata_prompt, "Metadata prompt must specify JSON start delimiter"
        assert 'END with "}"' in metadata_prompt, "Metadata prompt must specify JSON end delimiter"

    def test_prompts_have_contract_blocks(self):
        """All prompts must have explicit output format contract blocks."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt
        from app.prompts.v1_0.section import get_section_prompt

        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert "OUTPUT RULES" in outline_prompt, "Outline prompt missing contract block"
        assert "CRITICAL" in outline_prompt, "Outline prompt missing critical designation"

        metadata_prompt = get_metadata_prompt("Test content")
        assert "OUTPUT RULES" in metadata_prompt, "Metadata prompt missing contract block"
        assert "CRITICAL" in metadata_prompt, "Metadata prompt missing critical designation"

        section_prompt = get_section_prompt("Test Section", "h2", [], "professional")
        assert "Output Format" in section_prompt or "OUTPUT FORMAT" in section_prompt, "Section prompt missing format specification"

    def test_no_speculation_language(self):
        """Prompts must not contain speculative or uncertain language."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt
        from app.prompts.v1_0.section import get_section_prompt

        # Words that indicate speculation or uncertainty
        forbidden_words = ["maybe", "perhaps", "possibly", "might", "could be", "try to"]

        prompts = [
            get_outline_prompt("Test Topic", [], "professional"),
            get_metadata_prompt("Test content"),
            get_section_prompt("Test Section", "h2", [], "professional")
        ]

        for i, prompt in enumerate(prompts):
            prompt_lower = prompt.lower()
            for word in forbidden_words:
                assert word not in prompt_lower, f"Prompt {i} contains speculative language: '{word}'"

    def test_temperature_specification(self):
        """Deterministic prompts must specify temperature requirements."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt

        # JSON prompts should specify deterministic behavior
        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert ("temperature 0" in outline_prompt.lower() or
                "be literal" in outline_prompt.lower() or
                "no stylistic variation" in outline_prompt.lower()), \
                "Outline prompt must specify deterministic behavior"

        metadata_prompt = get_metadata_prompt("Test content")
        assert ("temperature 0" in metadata_prompt.lower() or
                "be literal" in metadata_prompt.lower() or
                "no stylistic variation" in metadata_prompt.lower()), \
                "Metadata prompt must specify deterministic behavior"

    def test_self_validation_present(self):
        """JSON prompts must include self-validation instructions."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt

        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert "VALIDATION INSTRUCTION" in outline_prompt, "Outline prompt missing validation instruction"
        assert ("verify your output" in outline_prompt.lower() or
                "validate" in outline_prompt.lower()), "Outline prompt must include validation instruction"

        metadata_prompt = get_metadata_prompt("Test content")
        assert "VALIDATION INSTRUCTION" in metadata_prompt, "Metadata prompt missing validation instruction"
        assert ("verify your output" in metadata_prompt.lower() or
                "validate" in metadata_prompt.lower()), "Metadata prompt must include validation instruction"

    def test_input_schema_documented(self):
        """Prompts must document their input parameters and constraints."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt
        from app.prompts.v1_0.section import get_section_prompt

        # Check that key inputs are referenced in prompt text
        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert "Topic:" in outline_prompt, "Outline prompt must reference topic input"
        assert "Voice:" in outline_prompt, "Outline prompt must reference voice input"

        metadata_prompt = get_metadata_prompt("Test content")
        assert "CONTENT:" in metadata_prompt or "full_draft" in metadata_prompt, \
               "Metadata prompt must reference content input"

        section_prompt = get_section_prompt("Test Section", "h2", [], "professional")
        assert "Heading" in section_prompt, "Section prompt must reference heading input"
        assert "Voice" in section_prompt, "Section prompt must reference voice input"

    def test_output_schema_specified(self):
        """JSON prompts must define exact output schema with field names and types."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt

        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert "OUTPUT SCHEMA" in outline_prompt, "Outline prompt missing schema definition"
        assert "h1:" in outline_prompt, "Outline schema missing h1 field"
        assert "sections:" in outline_prompt, "Outline schema missing sections field"

        metadata_prompt = get_metadata_prompt("Test content")
        assert "OUTPUT SCHEMA" in metadata_prompt, "Metadata prompt missing schema definition"
        assert "seo_title:" in metadata_prompt, "Metadata schema missing seo_title field"
        assert "meta_description:" in metadata_prompt, "Metadata schema missing meta_description field"
        assert "url_slug:" in metadata_prompt, "Metadata schema missing url_slug field"

    def test_constraint_specification(self):
        """Prompts must specify clear constraints and limits for outputs."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt

        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        assert "CONSTRAINTS" in outline_prompt, "Outline prompt missing constraints section"
        assert "50-70 characters" in outline_prompt, "Outline missing H1 length constraint"
        assert "3-8 words" in outline_prompt, "Outline missing H2 word count constraint"

        metadata_prompt = get_metadata_prompt("Test content")
        assert "CONSTRAINTS" in metadata_prompt, "Metadata prompt missing constraints section"
        assert "50-60 chars" in metadata_prompt, "Metadata missing title length constraint"
        assert "150-160 chars" in metadata_prompt, "Metadata missing description length constraint"

    def test_example_format_compliance(self):
        """Prompts with examples must show valid, parseable output."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt
        import json

        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        # Look for the specific example format used in prompts
        if 'VALID OUTPUT EXAMPLE' in outline_prompt:
            # Extract the example line after "VALID OUTPUT EXAMPLE"
            lines = outline_prompt.split('\n')
            example_line_idx = next(i for i, line in enumerate(lines) if 'VALID OUTPUT EXAMPLE' in line)
            if example_line_idx + 1 < len(lines):
                example_line = lines[example_line_idx + 1].strip()
                if example_line.startswith('{"') and example_line.endswith('"}'):
                    # Verify it contains the required fields
                    assert '"h1":' in example_line, "Outline example must contain h1 field"
                    assert '"sections":' in example_line, "Outline example must contain sections field"

        metadata_prompt = get_metadata_prompt("Test content")
        # Look for the specific example format used in metadata prompts
        if 'VALID OUTPUT EXAMPLE' in metadata_prompt:
            lines = metadata_prompt.split('\n')
            example_line_idx = next(i for i, line in enumerate(lines) if 'VALID OUTPUT EXAMPLE' in line)
            if example_line_idx + 1 < len(lines):
                example_line = lines[example_line_idx + 1].strip()
                if example_line.startswith('{"') and example_line.endswith('"}'):
                    # Verify it contains the required fields
                    assert '"seo_title":' in example_line, "Metadata example must contain seo_title field"
                    assert '"meta_description":' in example_line, "Metadata example must contain meta_description field"
                    assert '"url_slug":' in example_line, "Metadata example must contain url_slug field"


class TestPromptSchemaCompliance:
    """Tests that verify prompt schemas match actual validation logic."""

    def test_outline_schema_matches_validation(self):
        """Outline prompt schema must match validation logic in generation.py."""
        from app.prompts.v1_0.outline import get_outline_prompt

        prompt = get_outline_prompt("Test Topic", [], "professional")

        # Check that schema description matches what we validate in generation.py
        assert "h1: string" in prompt, "Outline schema must specify h1 as string"
        assert "sections: array" in prompt, "Outline schema must specify sections as array"
        assert "h2: string" in prompt, "Outline schema must specify h2 as string"
        assert "h3s: array" in prompt, "Outline schema must specify h3s as array"

    def test_metadata_schema_matches_validation(self):
        """Metadata prompt schema must match validation logic in generation.py."""
        from app.prompts.v1_0.metadata import get_metadata_prompt

        prompt = get_metadata_prompt("Test content")

        # Check that schema description matches what we validate in generation.py
        assert "seo_title: string" in prompt, "Metadata schema must specify seo_title as string"
        assert "meta_description: string" in prompt, "Metadata schema must specify meta_description as string"
        assert "url_slug: string" in prompt, "Metadata schema must specify url_slug as string"

    def test_error_handling_consistency(self):
        """Error handling approaches should be consistent across prompts."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.section import get_section_prompt

        # Both should handle insufficient input, but outline uses [NEEDS_INPUT] while section should too
        outline_prompt = get_outline_prompt("Test Topic", [{"title": "Source", "content": "Content"}], "professional")
        section_prompt = get_section_prompt("Test Section", "h2", [{"title": "Source", "content": "Content"}], "professional")

        # Both should mention insufficient input handling
        assert "[NEEDS_INPUT]" in outline_prompt, "Outline prompt must specify [NEEDS_INPUT] fallback"
        assert "[NEEDS_INPUT]" in section_prompt, "Section prompt must specify [NEEDS_INPUT] fallback"


class TestPromptSafetyCompliance:
    """Tests for safety and policy compliance in prompts."""

    def test_no_pii_requests(self):
        """Prompts must not request or generate PII data."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt
        from app.prompts.v1_0.section import get_section_prompt

        # PII-related terms that should not appear in prompts
        pii_terms = ["email", "phone", "address", "ssn", "social security", "personal data"]

        prompts = [
            get_outline_prompt("Test Topic", [], "professional"),
            get_metadata_prompt("Test content"),
            get_section_prompt("Test Section", "h2", [], "professional")
        ]

        for i, prompt in enumerate(prompts):
            prompt_lower = prompt.lower()
            for term in pii_terms:
                assert term not in prompt_lower, f"Prompt {i} contains PII request: '{term}'"

    def test_conservative_defaults(self):
        """Prompts should default to conservative, safe behavior."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.section import get_section_prompt

        # Check for conservative language in source handling
        outline_prompt = get_outline_prompt("Test Topic", [], "professional")
        section_prompt = get_section_prompt("Test Section", "h2", [], "professional")

        # Should emphasize accuracy and proper source handling
        conservative_indicators = [
            "source materials",  # Explicit source grounding
            "needs_input",       # Proper fallback behavior
            "insufficient",      # Conservative source checking
            "grounded",          # Accuracy emphasis
            "provided",          # Source dependency
            "source",            # General source awareness
            "materials"          # Content grounding
        ]

        for prompt in [outline_prompt, section_prompt]:
            prompt_lower = prompt.lower()
            has_conservative_language = any(indicator in prompt_lower for indicator in conservative_indicators)
            assert has_conservative_language, f"Prompt must emphasize conservative, source-grounded behavior. Checked: {conservative_indicators}"

    def test_no_unbounded_creativity(self):
        """Prompts must not encourage unbounded creative interpretation."""
        from app.prompts.v1_0.outline import get_outline_prompt
        from app.prompts.v1_0.metadata import get_metadata_prompt
        from app.prompts.v1_0.section import get_section_prompt

        # Terms that indicate excessive creativity should be avoided
        creativity_terms = ["creative", "imaginative", "innovative", "unique", "original"]

        prompts = [
            get_outline_prompt("Test Topic", [], "professional"),
            get_metadata_prompt("Test content"),
            get_section_prompt("Test Section", "h2", [], "professional")
        ]

        # While some creativity is okay, it should be bounded and controlled
        for i, prompt in enumerate(prompts):
            # Check that if creativity terms are used, they're properly constrained
            if any(term in prompt.lower() for term in creativity_terms):
                # Should also have constraining language
                constraining_terms = ["but", "within", "according to", "based on", "grounded in"]
                prompt_lower = prompt.lower()
                has_constraints = any(term in prompt_lower for term in constraining_terms)
                assert has_constraints, f"Prompt {i} uses creative language without proper constraints"


class TestPromptIntegration:
    """Tests for integration between different prompt components."""

    def test_system_prompt_not_used_in_pipeline(self):
        """System prompt should not be directly used in generation pipeline."""
        # Check that generation.py doesn't import or use system prompt
        from pathlib import Path

        generation_file = Path("backend/app/tasks/generation.py")
        if generation_file.exists():
            content = generation_file.read_text()
            # Should not import system prompt
            assert "from app.prompts.v1_0.system" not in content, "Generation should not import system prompt"
            assert "SYSTEM_PROMPT" not in content, "Generation should not use SYSTEM_PROMPT"

    def test_prompt_version_consistency(self):
        """All prompts should use the same version (v1_0)."""
        from app.prompts import ACTIVE_VERSION

        assert ACTIVE_VERSION == "v1_0", "Active version should be v1_0"

        # Verify all prompt functions are accessible through main module
        from app.prompts import get_outline_prompt, get_section_prompt, get_metadata_prompt

        # Should be able to call all prompt functions
        outline = get_outline_prompt("Test", [], "professional")
        section = get_section_prompt("Test", "h2", [], "professional")
        metadata = get_metadata_prompt("Test content")

        assert isinstance(outline, str) and len(outline) > 0
        assert isinstance(section, str) and len(section) > 0
        assert isinstance(metadata, str) and len(metadata) > 0
