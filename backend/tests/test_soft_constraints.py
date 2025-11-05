# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Soft Constraints Model (Word Count Warnings).

Tests the new behavior where word count deviations are warnings,
not hard failures. Only structural issues cause job failures.
"""
import pytest
from app.tasks.generation import validate_total_constraints


class TestSoftConstraintsModel:
    """Test word count warnings vs hard constraint failures."""

    def test_word_count_below_target_creates_warning_not_failure(self):
        """Word count 30% below target should create WARNING, not fail."""
        # Arrange: Create content that's too short (600 words for 1200-word target)
        content_blocks = [
            {"heading": "Section 1", "wordCount": 200, "level": "H2"},
            {"heading": "Section 2", "wordCount": 200, "level": "H2"},
            {"heading": "Section 3", "wordCount": 200, "level": "H2"},
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="feature",  # 800-1200 words
            custom_instructions=None,
            topic="Test Topic"
        )

        # Assert
        assert is_valid is True, "Post should be VALID (not failed)"
        assert len(hard_violations) == 0, "Should have no hard violations"
        assert len(warnings) == 1, "Should have 1 warning about word count"
        assert "shorter than your" in warnings[0].lower()
        assert "600 words" in warnings[0]

    def test_word_count_above_target_creates_warning_not_failure(self):
        """Word count 30% above target should create WARNING, not fail."""
        # Arrange: Create content that's too long (1800 words for 1200-word target)
        content_blocks = [
            {"heading": "Section 1", "wordCount": 600, "level": "H2"},
            {"heading": "Section 2", "wordCount": 600, "level": "H2"},
            {"heading": "Section 3", "wordCount": 600, "level": "H2"},
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="feature",  # 800-1200 words
            custom_instructions=None,
            topic="Test Topic"
        )

        # Assert
        assert is_valid is True, "Post should be VALID (not failed)"
        assert len(hard_violations) == 0, "Should have no hard violations"
        assert len(warnings) == 1, "Should have 1 warning about word count"
        assert "longer than your" in warnings[0].lower()
        assert "1800 words" in warnings[0]

    def test_word_count_within_tolerance_no_warnings(self):
        """Word count within 20% tolerance should have no warnings."""
        # Arrange: 1000 words for 800-1200 target (well within range)
        content_blocks = [
            {"heading": "Section 1", "wordCount": 250, "level": "H2"},
            {"heading": "Section 2", "wordCount": 250, "level": "H2"},
            {"heading": "Section 3", "wordCount": 250, "level": "H2"},
            {"heading": "Section 4", "wordCount": 250, "level": "H2"},
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="feature",  # 800-1200 words
            custom_instructions=None,
            topic="Test Topic"
        )

        # Assert
        assert is_valid is True, "Post should be VALID"
        assert len(hard_violations) == 0, "Should have no hard violations"
        assert len(warnings) == 0, "Should have no warnings (within tolerance)"

    def test_too_many_sections_is_hard_failure(self):
        """Too many sections should be a HARD FAILURE (structural issue)."""
        # Arrange: 15 sections for "feature" which allows max 10
        content_blocks = [
            {"heading": f"Section {i}", "wordCount": 100, "level": "H2"}
            for i in range(15)
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="feature",  # max 10 sections
            custom_instructions=None,
            topic="Test Topic"
        )

        # Assert
        assert is_valid is False, "Post should be INVALID (hard failure)"
        assert len(hard_violations) == 1, "Should have 1 hard violation"
        assert "too many sections" in hard_violations[0].lower()
        assert "15 sections" in hard_violations[0]
        assert "10 sections" in hard_violations[0]

    def test_framework_word_count_creates_warning_not_failure(self):
        """Framework posts with wrong word count get WARNING, not failure."""
        # Arrange: Framework post with 999 words (should be 300-500)
        content_blocks = [
            {"heading": "Introduction", "wordCount": 200, "level": "H2"},
            {"heading": "Stage 1", "wordCount": 200, "level": "H2"},
            {"heading": "Stage 2", "wordCount": 200, "level": "H2"},
            {"heading": "Stage 3", "wordCount": 200, "level": "H2"},
            {"heading": "Conclusion", "wordCount": 199, "level": "H2"},
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="snippet",
            custom_instructions="Include 5-step framework",
            topic="5-Step Framework: How to X"
        )

        # Assert
        assert is_valid is True, "Framework post should be VALID (not failed)"
        assert len(hard_violations) == 0, "Should have no hard violations"
        assert len(warnings) >= 1, "Should have warning about word count"
        assert any("framework" in w.lower() for w in warnings)

    def test_framework_too_many_h2s_is_hard_failure(self):
        """Framework posts with too many H2s should be HARD FAILURE."""
        # Arrange: Framework post with 8 H2 sections (should be max 5)
        content_blocks = [
            {"heading": f"Stage {i}", "wordCount": 60, "level": "H2"}
            for i in range(8)
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="snippet",
            custom_instructions="Include 5-step framework",
            topic="5-Step Framework: How to X"
        )

        # Assert
        assert is_valid is False, "Framework post should FAIL (structural issue)"
        assert len(hard_violations) >= 1, "Should have at least 1 hard violation"
        # Check that framework H2 violation is present
        h2_violations = [v for v in hard_violations if "too many h2 sections" in v.lower()]
        assert len(h2_violations) == 1, "Should have H2 count violation"
        assert "8" in h2_violations[0]

    def test_custom_section_constraint_is_hard_failure(self):
        """User-requested section count violations are HARD FAILURES."""
        # Arrange: 8 sections when user requested "exactly 5 sections"
        content_blocks = [
            {"heading": f"Section {i}", "wordCount": 150, "level": "H2"}
            for i in range(8)
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="feature",
            custom_instructions="Structure this with exactly 5 sections covering the key areas",
            topic="Test Topic"
        )

        # Assert
        assert is_valid is False, "Should FAIL (user requested specific structure)"
        assert len(hard_violations) == 1, "Should have 1 hard violation"
        assert "maximum 5 sections" in hard_violations[0].lower()
        assert "8 sections" in hard_violations[0]

    def test_multiple_warnings_no_hard_failures(self):
        """Multiple warnings should not cause hard failure."""
        # Arrange: Too long + framework post (both warnings)
        content_blocks = [
            {"heading": "Section 1", "wordCount": 400, "level": "H2"},
            {"heading": "Section 2", "wordCount": 400, "level": "H2"},
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="snippet",  # 300-500 words
            custom_instructions="Include framework structure",
            topic="Framework: How to X"
        )

        # Assert
        assert is_valid is True, "Should be VALID despite multiple warnings"
        assert len(hard_violations) == 0, "Should have no hard violations"
        assert len(warnings) >= 1, "Should have warnings"

    def test_pillar_content_allows_long_form(self):
        """Pillar content (2500-3500 words) should work without warnings."""
        # Arrange: 3000 words for pillar content
        content_blocks = [
            {"heading": f"Section {i}", "wordCount": 300, "level": "H2"}
            for i in range(10)
        ]

        # Act
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length="pillar",  # 2500-3500 words
            custom_instructions=None,
            topic="Ultimate Guide to X"
        )

        # Assert
        assert is_valid is True, "Pillar post should be VALID"
        assert len(hard_violations) == 0, "Should have no hard violations"
        assert len(warnings) == 0, "Should have no warnings (within range)"


class TestWordCountLimitsByPlan:
    """Test per-plan word count limit enforcement."""

    def test_free_plan_word_limit(self):
        """Free plan should have 1500 word limit."""
        from app.models.billing import get_max_words_for_plan, PlanType

        # Act
        max_words = get_max_words_for_plan(PlanType.FREE)

        # Assert
        assert max_words == 1500, "Free plan should allow 1500 words max"

    def test_starter_plan_word_limit(self):
        """Starter plan should have 3000 word limit."""
        from app.models.billing import get_max_words_for_plan, PlanType

        # Act
        max_words = get_max_words_for_plan(PlanType.STARTER)

        # Assert
        assert max_words == 3000, "Starter plan should allow 3000 words max"

    def test_pro_plan_word_limit(self):
        """Pro plan should have 10000 word limit."""
        from app.models.billing import get_max_words_for_plan, PlanType

        # Act
        max_words = get_max_words_for_plan(PlanType.PRO)

        # Assert
        assert max_words == 10000, "Pro plan should allow 10000 words max"

    def test_business_plan_word_limit(self):
        """Business plan should have 10000 word limit."""
        from app.models.billing import get_max_words_for_plan, PlanType

        # Act
        max_words = get_max_words_for_plan(PlanType.BUSINESS)

        # Assert
        assert max_words == 10000, "Business plan should allow 10000 words max"

    def test_unknown_plan_defaults_to_free_limit(self):
        """Unknown plans should default to Free plan limits."""
        from app.models.billing import get_max_words_for_plan

        # Act - use invalid plan type (will default)
        max_words = get_max_words_for_plan("invalid_plan")

        # Assert
        assert max_words == 1500, "Unknown plan should default to Free limit"


@pytest.mark.asyncio
class TestBulkGenerationWithWarnings:
    """Test that bulk generation continues despite warnings."""

    async def test_bulk_generation_continues_after_warning(self):
        """Bulk generation should continue to second post after first has warning.
        
        This documents the expected behavior:
        - Post 1 completes with warnings (word count deviation)
        - Post 2 should still be queued and executed
        - Only hard violations (structural issues) stop the bulk job
        """
        # This is a documentation test for the expected behavior
        # The actual implementation ensures warnings don't fail jobs
        
        # Key assertion: warnings return is_valid=True
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=[{"heading": "Test", "wordCount": 2000, "level": "H2"}],
            target_length="feature",  # 800-1200 words
            custom_instructions=None,
            topic="Test"
        )
        
        assert is_valid is True, "Posts with warnings should be VALID"
        assert len(hard_violations) == 0, "Warnings should not be hard violations"
        assert len(warnings) > 0, "Should have word count warning"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
