# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for Advanced Voice Presets feature.

Tests voice validation, plan gating, and voice availability logic.
"""

import pytest
from app.core.voices import (
    VoicePreset,
    get_all_voices,
    get_free_voices,
    get_starter_voices,
    get_available_voices,
    requires_upgrade,
    is_valid_voice,
    VOICE_METADATA,
)
from app.schemas.billing import PlanType


class TestVoiceConstants:
    """Test voice preset constants and metadata."""

    def test_all_voices_count(self):
        """Should have exactly 11 voice presets."""
        all_voices = get_all_voices()
        assert len(all_voices) == 11

    def test_free_voices_count(self):
        """Should have exactly 4 free voices."""
        free_voices = get_free_voices()
        assert len(free_voices) == 4

    def test_starter_voices_count(self):
        """Should have exactly 7 Starter+ exclusive voices."""
        starter_voices = get_starter_voices()
        assert len(starter_voices) == 7

    def test_free_voices_subset(self):
        """Free voices should be a subset of all voices."""
        free_voices = get_free_voices()
        all_voices = get_all_voices()
        assert all(voice in all_voices for voice in free_voices)

    def test_starter_voices_subset(self):
        """Starter voices should be a subset of all voices."""
        starter_voices = get_starter_voices()
        all_voices = get_all_voices()
        assert all(voice in all_voices for voice in starter_voices)

    def test_no_overlap_free_starter(self):
        """Free and Starter voices should not overlap."""
        free_voices = set(get_free_voices())
        starter_voices = set(get_starter_voices())
        assert len(free_voices & starter_voices) == 0

    def test_expected_free_voices(self):
        """Should include the 4 expected free voices."""
        free_voices = get_free_voices()
        expected = ["Professional", "Casual", "Witty", "Technical"]
        assert set(free_voices) == set(expected)

    def test_expected_starter_voices(self):
        """Should include the 7 expected Starter+ voices."""
        starter_voices = get_starter_voices()
        expected = [
            "Gen Z",
            "Academic",
            "Corporate",
            "Storytelling",
            "Humorous",
            "Inspirational",
            "Conversational",
        ]
        assert set(starter_voices) == set(expected)

    def test_all_voices_have_metadata(self):
        """Every voice should have complete metadata."""
        all_voices = get_all_voices()
        for voice in all_voices:
            # Find enum value
            voice_enum = None
            for preset in VoicePreset:
                if preset.value == voice:
                    voice_enum = preset
                    break
            
            assert voice_enum is not None, f"Voice '{voice}' not found in VoicePreset enum"
            assert voice_enum in VOICE_METADATA, f"Voice '{voice}' missing metadata"
            
            metadata = VOICE_METADATA[voice_enum]
            assert "name" in metadata
            assert "description" in metadata
            assert "plan_required" in metadata
            assert "target_audience" in metadata
            assert "example_use" in metadata

    def test_metadata_plan_requirements(self):
        """Free voices should require FREE plan, Starter voices should require STARTER."""
        free_voices = get_free_voices()
        starter_voices = get_starter_voices()
        
        for voice in free_voices:
            voice_enum = VoicePreset(voice)
            assert VOICE_METADATA[voice_enum]["plan_required"] == PlanType.FREE
        
        for voice in starter_voices:
            voice_enum = VoicePreset(voice)
            assert VOICE_METADATA[voice_enum]["plan_required"] == PlanType.STARTER


class TestVoiceValidation:
    """Test voice validation logic."""

    def test_valid_voices(self):
        """All defined voices should be valid."""
        all_voices = get_all_voices()
        for voice in all_voices:
            assert is_valid_voice(voice) is True

    def test_invalid_voice(self):
        """Non-existent voices should be invalid."""
        assert is_valid_voice("InvalidVoice") is False
        assert is_valid_voice("Random") is False
        assert is_valid_voice("") is False
        assert is_valid_voice(None) is False

    def test_case_sensitive_validation(self):
        """Voice validation should be case-sensitive."""
        assert is_valid_voice("Professional") is True
        assert is_valid_voice("professional") is False
        assert is_valid_voice("PROFESSIONAL") is False

    def test_whitespace_handling(self):
        """Voice validation should handle whitespace correctly."""
        assert is_valid_voice(" Professional") is False
        assert is_valid_voice("Professional ") is False
        assert is_valid_voice(" Professional ") is False


class TestPlanGating:
    """Test plan-based voice access control."""

    def test_free_plan_available_voices(self):
        """Free plan should only get 4 voices."""
        available = get_available_voices(PlanType.FREE)
        assert len(available) == 4
        assert set(available) == set(get_free_voices())

    def test_starter_plan_available_voices(self):
        """Starter plan should get all 11 voices."""
        available = get_available_voices(PlanType.STARTER)
        assert len(available) == 11
        assert set(available) == set(get_all_voices())

    def test_pro_plan_available_voices(self):
        """Pro plan should get all 11 voices."""
        available = get_available_voices(PlanType.PRO)
        assert len(available) == 11
        assert set(available) == set(get_all_voices())

    def test_free_voices_no_upgrade_required(self):
        """Free plan users should not need upgrade for free voices."""
        free_voices = get_free_voices()
        for voice in free_voices:
            assert requires_upgrade(voice, PlanType.FREE) is False

    def test_starter_voices_require_upgrade_for_free(self):
        """Free plan users should need upgrade for Starter+ voices."""
        starter_voices = get_starter_voices()
        for voice in starter_voices:
            assert requires_upgrade(voice, PlanType.FREE) is True

    def test_starter_voices_no_upgrade_for_starter(self):
        """Starter plan users should not need upgrade for any voice."""
        all_voices = get_all_voices()
        for voice in all_voices:
            assert requires_upgrade(voice, PlanType.STARTER) is False

    def test_starter_voices_no_upgrade_for_pro(self):
        """Pro plan users should not need upgrade for any voice."""
        all_voices = get_all_voices()
        for voice in all_voices:
            assert requires_upgrade(voice, PlanType.PRO) is False

    def test_invalid_voice_upgrade_check(self):
        """Invalid voices should return False for upgrade requirement."""
        # Invalid voices should return False (not require upgrade)
        # because they'll be caught by validation first
        assert requires_upgrade("InvalidVoice", PlanType.FREE) is False


class TestVoicePresetEnum:
    """Test VoicePreset enum."""

    def test_enum_values(self):
        """Enum values should match expected voice names."""
        expected_values = [
            "Professional",
            "Casual",
            "Witty",
            "Technical",
            "Gen Z",
            "Academic",
            "Corporate",
            "Storytelling",
            "Humorous",
            "Inspirational",
            "Conversational",
        ]
        actual_values = [preset.value for preset in VoicePreset]
        assert set(actual_values) == set(expected_values)

    def test_enum_count(self):
        """Should have exactly 11 enum members."""
        assert len(list(VoicePreset)) == 11

    def test_enum_unique_values(self):
        """All enum values should be unique."""
        values = [preset.value for preset in VoicePreset]
        assert len(values) == len(set(values))


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_none_voice_validation(self):
        """Should handle None voice gracefully."""
        assert is_valid_voice(None) is False

    def test_empty_string_validation(self):
        """Should handle empty string gracefully."""
        assert is_valid_voice("") is False

    def test_none_voice_upgrade_check(self):
        """Should handle None voice in upgrade check."""
        assert requires_upgrade(None, PlanType.FREE) is False

    def test_empty_string_upgrade_check(self):
        """Should handle empty string in upgrade check."""
        assert requires_upgrade("", PlanType.FREE) is False

    def test_get_available_voices_with_none_plan(self):
        """Should handle None plan gracefully (default to FREE)."""
        # Implementation should default to FREE or return empty list
        available = get_available_voices(None)
        # Either returns free voices or empty list (both valid)
        assert isinstance(available, list)


class TestIntegrationScenarios:
    """Test realistic integration scenarios."""

    def test_free_user_workflow(self):
        """Simulate a free user's voice selection workflow."""
        user_plan = PlanType.FREE
        available_voices = get_available_voices(user_plan)
        
        # User can access Professional
        assert "Professional" in available_voices
        assert is_valid_voice("Professional")
        assert not requires_upgrade("Professional", user_plan)
        
        # User cannot access Gen Z
        assert "Gen Z" not in available_voices
        assert is_valid_voice("Gen Z")  # Valid voice, but...
        assert requires_upgrade("Gen Z", user_plan)  # ...requires upgrade

    def test_starter_user_workflow(self):
        """Simulate a Starter user's voice selection workflow."""
        user_plan = PlanType.STARTER
        available_voices = get_available_voices(user_plan)
        
        # User can access all free voices
        for voice in get_free_voices():
            assert voice in available_voices
            assert is_valid_voice(voice)
            assert not requires_upgrade(voice, user_plan)
        
        # User can also access all Starter+ voices
        for voice in get_starter_voices():
            assert voice in available_voices
            assert is_valid_voice(voice)
            assert not requires_upgrade(voice, user_plan)

    def test_upgrade_flow(self):
        """Simulate a user upgrading from Free to Starter."""
        # Before upgrade - Free plan
        free_available = get_available_voices(PlanType.FREE)
        assert len(free_available) == 4
        assert requires_upgrade("Gen Z", PlanType.FREE) is True
        
        # After upgrade - Starter plan
        starter_available = get_available_voices(PlanType.STARTER)
        assert len(starter_available) == 11
        assert requires_upgrade("Gen Z", PlanType.STARTER) is False

    def test_voice_selection_validation(self):
        """Simulate validating a user's voice selection."""
        user_plan = PlanType.FREE
        selected_voice = "Corporate"
        
        # Validation steps
        is_valid = is_valid_voice(selected_voice)
        needs_upgrade = requires_upgrade(selected_voice, user_plan)
        
        assert is_valid is True
        assert needs_upgrade is True
        # Application should show upgrade prompt

    def test_bulk_generation_voice_validation(self):
        """Simulate validating voices in a bulk CSV upload."""
        user_plan = PlanType.FREE
        csv_voices = ["Professional", "Casual", "Gen Z", "InvalidVoice", "Witty"]
        
        validation_results = []
        for voice in csv_voices:
            result = {
                "voice": voice,
                "is_valid": is_valid_voice(voice),
                "needs_upgrade": requires_upgrade(voice, user_plan),
            }
            validation_results.append(result)
        
        # Professional - valid, no upgrade
        assert validation_results[0]["is_valid"] is True
        assert validation_results[0]["needs_upgrade"] is False
        
        # Casual - valid, no upgrade
        assert validation_results[1]["is_valid"] is True
        assert validation_results[1]["needs_upgrade"] is False
        
        # Gen Z - valid, but needs upgrade
        assert validation_results[2]["is_valid"] is True
        assert validation_results[2]["needs_upgrade"] is True
        
        # InvalidVoice - invalid
        assert validation_results[3]["is_valid"] is False
        
        # Witty - valid, no upgrade
        assert validation_results[4]["is_valid"] is True
        assert validation_results[4]["needs_upgrade"] is False
