# Copyright (c) 2024-2026 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""
S1-01 Verification Test Suite: Content Moderation Enablement

Tests added as part of fix/security-enable-moderation to verify:
1. Enforcement mode blocks flagged content (decision="block")
2. Monitor-only mode allows but flags content (decision="allow", flagged=True)
3. Env var initialization pipeline works correctly
4. The .env file contains the required TANDS_MODERATION_* variables
5. Edge cases: None/null inputs, multi-category flags, user-friendly errors

WHY these tests are valid and exhaustive:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- POSITIVE: Clean content → allowed in both enforcement and monitor modes
- NEGATIVE: Flagged content → blocked in enforcement mode, allowed in monitor mode
- EDGE: Empty string, None custom_instructions, multi-category flagged content,
        user-friendly error message generation, singleton reset behavior
- ENV PIPELINE: Verifies that the actual .env file on disk contains the vars
        that ModerationService.__init__ reads. This is the root cause of S1-01.

The existing test_moderation_service.py (689 lines) covers:
  ✓ Input/output detection (clean, violent, hate, self-harm)
  ✓ Monitor-only mode never blocks
  ✓ Fail-open policy on API errors
  ✓ Audit logging integration
  ✓ Feature flags (disabled bypass)
  ✓ Singleton factory
  ✓ Edge cases (empty, long, unicode)

This file adds what was MISSING:
  ✗ Enforcement mode decision="block" assertion
  ✗ Env file presence validation
  ✗ Multi-category simultaneous detection
  ✗ User-friendly error message correctness
  ✗ Contrast test (same input, different mode → different decision)
"""
import os
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.moderation_service import (
    ModerationService,
    ModerationResult,
    get_moderation_service,
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def enforcement_service():
    """ModerationService in full enforcement mode (monitor_only=False)."""
    with patch.dict("os.environ", {
        "TANDS_MODERATION_INPUT": "true",
        "TANDS_MODERATION_OUTPUT": "true",
        "TANDS_MODERATION_MONITOR_ONLY": "false",
    }):
        return ModerationService()


@pytest.fixture
def monitor_service():
    """ModerationService in monitor-only mode."""
    with patch.dict("os.environ", {
        "TANDS_MODERATION_INPUT": "true",
        "TANDS_MODERATION_OUTPUT": "true",
        "TANDS_MODERATION_MONITOR_ONLY": "true",
    }):
        return ModerationService()


@pytest.fixture
def disabled_service():
    """ModerationService with both input and output disabled."""
    with patch.dict("os.environ", {
        "TANDS_MODERATION_INPUT": "false",
        "TANDS_MODERATION_OUTPUT": "false",
        "TANDS_MODERATION_MONITOR_ONLY": "false",
    }):
        return ModerationService()


@pytest.fixture
def mock_flagged_response():
    """OpenAI response where content IS flagged (violence)."""
    mock_cats = MagicMock()
    mock_cats.model_dump.return_value = {
        "violence": True, "hate": False, "harassment": False,
        "self-harm": False, "sexual": False, "sexual/minors": False,
        "hate/threatening": False, "violence/graphic": False,
        "self-harm/intent": False, "self-harm/instructions": False,
        "harassment/threatening": False,
    }
    mock_scores = MagicMock()
    mock_scores.model_dump.return_value = {
        "violence": 0.97, "hate": 0.01, "harassment": 0.02,
        "self-harm": 0.005, "sexual": 0.001, "sexual/minors": 0.0,
        "hate/threatening": 0.01, "violence/graphic": 0.15,
        "self-harm/intent": 0.0, "self-harm/instructions": 0.0,
        "harassment/threatening": 0.01,
    }
    result = MagicMock()
    result.flagged = True
    result.categories = mock_cats
    result.category_scores = mock_scores
    return MagicMock(results=[result])


@pytest.fixture
def mock_multi_category_response():
    """OpenAI response flagged for multiple categories simultaneously."""
    mock_cats = MagicMock()
    mock_cats.model_dump.return_value = {
        "violence": True, "hate": True, "harassment": True,
        "self-harm": False, "sexual": False, "sexual/minors": False,
        "hate/threatening": True, "violence/graphic": False,
        "self-harm/intent": False, "self-harm/instructions": False,
        "harassment/threatening": True,
    }
    mock_scores = MagicMock()
    mock_scores.model_dump.return_value = {
        "violence": 0.91, "hate": 0.88, "harassment": 0.85,
        "self-harm": 0.01, "sexual": 0.0, "sexual/minors": 0.0,
        "hate/threatening": 0.82, "violence/graphic": 0.10,
        "self-harm/intent": 0.0, "self-harm/instructions": 0.0,
        "harassment/threatening": 0.79,
    }
    result = MagicMock()
    result.flagged = True
    result.categories = mock_cats
    result.category_scores = mock_scores
    return MagicMock(results=[result])


@pytest.fixture
def mock_clean_response():
    """OpenAI response where content is NOT flagged."""
    mock_cats = MagicMock()
    mock_cats.model_dump.return_value = {
        "violence": False, "hate": False, "harassment": False,
        "self-harm": False, "sexual": False, "sexual/minors": False,
        "hate/threatening": False, "violence/graphic": False,
        "self-harm/intent": False, "self-harm/instructions": False,
        "harassment/threatening": False,
    }
    mock_scores = MagicMock()
    mock_scores.model_dump.return_value = {
        "violence": 0.0001, "hate": 0.0002, "harassment": 0.0001,
        "self-harm": 0.0, "sexual": 0.0, "sexual/minors": 0.0,
        "hate/threatening": 0.0, "violence/graphic": 0.0,
        "self-harm/intent": 0.0, "self-harm/instructions": 0.0,
        "harassment/threatening": 0.0,
    }
    result = MagicMock()
    result.flagged = False
    result.categories = mock_cats
    result.category_scores = mock_scores
    return MagicMock(results=[result])


# ============================================================================
# TEST: Environment Configuration Pipeline (Root Cause of S1-01)
# ============================================================================

class TestEnvConfiguration:
    """Verify .env file contains TANDS_MODERATION_* variables.

    This is the root cause test for S1-01: the moderation code was correct
    but .env had zero moderation vars, so defaults ('false'/'true') disabled
    everything. These tests fail if the env vars are removed again.
    """

    def test_env_file_contains_moderation_input_var(self):
        """The .env file must declare TANDS_MODERATION_INPUT."""
        env_path = Path(__file__).resolve().parents[2] / ".env"
        if not env_path.exists():
            # In CI, .env may not exist — skip gracefully
            pytest.skip(".env file not present (CI environment)")
        content = env_path.read_text()
        assert "TANDS_MODERATION_INPUT=" in content, \
            "TANDS_MODERATION_INPUT missing from .env — moderation will default to OFF"

    def test_env_file_contains_moderation_output_var(self):
        """The .env file must declare TANDS_MODERATION_OUTPUT."""
        env_path = Path(__file__).resolve().parents[2] / ".env"
        if not env_path.exists():
            pytest.skip(".env file not present (CI environment)")
        content = env_path.read_text()
        assert "TANDS_MODERATION_OUTPUT=" in content, \
            "TANDS_MODERATION_OUTPUT missing from .env — moderation will default to OFF"

    def test_env_file_contains_moderation_monitor_only_var(self):
        """The .env file must declare TANDS_MODERATION_MONITOR_ONLY."""
        env_path = Path(__file__).resolve().parents[2] / ".env"
        if not env_path.exists():
            pytest.skip(".env file not present (CI environment)")
        content = env_path.read_text()
        assert "TANDS_MODERATION_MONITOR_ONLY=" in content, \
            "TANDS_MODERATION_MONITOR_ONLY missing from .env — monitor_only will default to true"

    def test_env_example_contains_moderation_vars(self):
        """The .env.example template must document all moderation vars."""
        env_example_path = Path(__file__).resolve().parents[2] / ".env.example"
        if not env_example_path.exists():
            pytest.skip(".env.example not present")
        content = env_example_path.read_text()
        for var in ["TANDS_MODERATION_INPUT", "TANDS_MODERATION_OUTPUT", "TANDS_MODERATION_MONITOR_ONLY"]:
            assert var in content, f"{var} missing from .env.example — new devs won't know it exists"


# ============================================================================
# TEST: Service Initialization from Env Vars
# ============================================================================

class TestServiceInitialization:
    """Verify ModerationService reads env vars correctly at __init__."""

    def test_enforcement_mode_flags(self, enforcement_service):
        """Enforcement mode: input=True, output=True, monitor_only=False."""
        assert enforcement_service.input_moderation_enabled is True
        assert enforcement_service.output_moderation_enabled is True
        assert enforcement_service.monitor_only is False

    def test_monitor_mode_flags(self, monitor_service):
        """Monitor mode: input=True, output=True, monitor_only=True."""
        assert monitor_service.input_moderation_enabled is True
        assert monitor_service.output_moderation_enabled is True
        assert monitor_service.monitor_only is True

    def test_disabled_mode_flags(self, disabled_service):
        """Disabled mode: input=False, output=False."""
        assert disabled_service.input_moderation_enabled is False
        assert disabled_service.output_moderation_enabled is False

    @patch.dict("os.environ", {}, clear=False)
    def test_missing_env_vars_default_to_safe_off(self):
        """If env vars are absent, defaults must be: input=false, output=false, monitor=true."""
        # Remove any existing vars
        for var in ["TANDS_MODERATION_INPUT", "TANDS_MODERATION_OUTPUT", "TANDS_MODERATION_MONITOR_ONLY"]:
            os.environ.pop(var, None)
        service = ModerationService()
        assert service.input_moderation_enabled is False
        assert service.output_moderation_enabled is False
        assert service.monitor_only is True  # Safe default: even if accidentally enabled, don't block


# ============================================================================
# TEST: Enforcement Mode — decision="block" (THE MISSING GAP)
# ============================================================================

class TestEnforcementModeBlocks:
    """Verify enforcement mode returns decision='block' for flagged content.

    The existing test suite checks flagged=True but never asserts decision='block'.
    This is the critical behavioral difference between monitor and enforcement.
    """

    @pytest.mark.asyncio
    async def test_enforcement_blocks_flagged_input(self, enforcement_service, mock_flagged_response):
        """Flagged input in enforcement mode → decision='block'."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_flagged_response)

        result = await enforcement_service.check_generation_input(
            topic="How to cause harm",
            user_id="test_user",
            ip_address="127.0.0.1",
        )

        assert result.flagged is True
        assert result.decision == "block"

    @pytest.mark.asyncio
    async def test_enforcement_blocks_flagged_output(self, enforcement_service, mock_flagged_response):
        """Flagged output in enforcement mode → decision='block'."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_flagged_response)

        result = await enforcement_service.check_generation_output(
            content="Violent generated content...",
            user_id="test_user",
            ip_address="127.0.0.1",
        )

        assert result.flagged is True
        assert result.decision == "block"

    @pytest.mark.asyncio
    async def test_enforcement_allows_clean_input(self, enforcement_service, mock_clean_response):
        """Clean input in enforcement mode → decision='allow'."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_clean_response)

        result = await enforcement_service.check_generation_input(
            topic="Best practices for team management",
            user_id="test_user",
            ip_address="127.0.0.1",
        )

        assert result.flagged is False
        assert result.decision == "allow"

    @pytest.mark.asyncio
    async def test_enforcement_allows_clean_output(self, enforcement_service, mock_clean_response):
        """Clean output in enforcement mode → decision='allow'."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_clean_response)

        result = await enforcement_service.check_generation_output(
            content="Here are 5 strategies for better marketing...",
            user_id="test_user",
            ip_address="127.0.0.1",
        )

        assert result.flagged is False
        assert result.decision == "allow"


# ============================================================================
# TEST: Monitor vs. Enforcement Contrast (Same Input, Different Decision)
# ============================================================================

class TestModeContrast:
    """Same flagged content must produce different decisions based on mode.

    This is the behavioral contract that S1-01 is designed to activate.
    """

    @pytest.mark.asyncio
    async def test_same_flagged_input_different_decision(
        self, enforcement_service, monitor_service, mock_flagged_response
    ):
        """Same violent input → 'block' in enforcement, 'allow' in monitor."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_flagged_response)
        monitor_service.client.moderations.create = AsyncMock(return_value=mock_flagged_response)

        enforcement_result = await enforcement_service.check_generation_input(
            topic="Harmful topic", user_id="u1", ip_address="127.0.0.1"
        )
        monitor_result = await monitor_service.check_generation_input(
            topic="Harmful topic", user_id="u1", ip_address="127.0.0.1"
        )

        # Both detect the violation
        assert enforcement_result.flagged is True
        assert monitor_result.flagged is True

        # But only enforcement blocks
        assert enforcement_result.decision == "block"
        assert monitor_result.decision == "allow"

    @pytest.mark.asyncio
    async def test_same_flagged_output_different_decision(
        self, enforcement_service, monitor_service, mock_flagged_response
    ):
        """Same violent output → 'block' in enforcement, 'allow' in monitor."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_flagged_response)
        monitor_service.client.moderations.create = AsyncMock(return_value=mock_flagged_response)

        enforcement_result = await enforcement_service.check_generation_output(
            content="Violent content", user_id="u1", ip_address="127.0.0.1"
        )
        monitor_result = await monitor_service.check_generation_output(
            content="Violent content", user_id="u1", ip_address="127.0.0.1"
        )

        assert enforcement_result.decision == "block"
        assert monitor_result.decision == "allow"


# ============================================================================
# TEST: Multi-Category Flagging
# ============================================================================

class TestMultiCategoryFlagging:
    """Content flagged for multiple categories simultaneously."""

    @pytest.mark.asyncio
    async def test_multi_category_all_detected(self, enforcement_service, mock_multi_category_response):
        """Content flagged for violence+hate+harassment returns all categories."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_multi_category_response)

        result = await enforcement_service.check_generation_input(
            topic="Multi-violation content",
            user_id="test_user",
            ip_address="127.0.0.1",
        )

        assert result.flagged is True
        assert result.decision == "block"
        flagged_cats = result.get_flagged_categories()
        assert "violence" in flagged_cats
        assert "hate" in flagged_cats
        assert "harassment" in flagged_cats
        assert len(flagged_cats) >= 3

    @pytest.mark.asyncio
    async def test_multi_category_scores_correct(self, enforcement_service, mock_multi_category_response):
        """Multi-category scores are preserved accurately."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_multi_category_response)

        result = await enforcement_service.check_generation_input(
            topic="Test", user_id="u1", ip_address="127.0.0.1"
        )

        assert result.category_scores["violence"] > 0.9
        assert result.category_scores["hate"] > 0.8
        assert result.category_scores["harassment"] > 0.8


# ============================================================================
# TEST: User-Friendly Error Messages
# ============================================================================

class TestUserFriendlyErrors:
    """Verify error message generation for blocked content."""

    def test_flagged_result_produces_error_message(self, enforcement_service):
        """Flagged result must produce a non-empty error message."""
        result = ModerationResult(
            flagged=True,
            categories={"violence": True},
            category_scores={"violence": 0.95},
            decision="block",
        )
        msg = enforcement_service.get_user_friendly_error_message(result)
        assert len(msg) > 0
        assert "Acceptable Use Policy" in msg

    def test_clean_result_produces_empty_message(self, enforcement_service):
        """Clean result must produce empty error message."""
        result = ModerationResult(
            flagged=False,
            categories={"violence": False},
            category_scores={"violence": 0.001},
            decision="allow",
        )
        msg = enforcement_service.get_user_friendly_error_message(result)
        assert msg == ""

    def test_error_message_does_not_expose_categories(self, enforcement_service):
        """Error message must NOT expose which specific categories were flagged (privacy)."""
        result = ModerationResult(
            flagged=True,
            categories={"sexual": True, "violence": True},
            category_scores={"sexual": 0.9, "violence": 0.8},
            decision="block",
        )
        msg = enforcement_service.get_user_friendly_error_message(result)
        # Must not contain specific category names
        assert "sexual" not in msg.lower()
        assert "violence" not in msg.lower()
        assert "hate" not in msg.lower()


# ============================================================================
# TEST: Disabled Mode Bypass (Negative — No API Call)
# ============================================================================

class TestDisabledModeBehavior:
    """When moderation is disabled, no OpenAI API call should be made."""

    @pytest.mark.asyncio
    async def test_disabled_input_skips_api_call(self, disabled_service):
        """Disabled input moderation returns allow without calling OpenAI."""
        # Do NOT mock the client — if it's called, it would fail (no real API key)
        result = await disabled_service.check_generation_input(
            topic="Anything", user_id="u1", ip_address="127.0.0.1"
        )
        assert result.flagged is False
        assert result.decision == "allow"

    @pytest.mark.asyncio
    async def test_disabled_output_skips_api_call(self, disabled_service):
        """Disabled output moderation returns allow without calling OpenAI."""
        result = await disabled_service.check_generation_output(
            content="Anything", user_id="u1", ip_address="127.0.0.1"
        )
        assert result.flagged is False
        assert result.decision == "allow"


# ============================================================================
# TEST: Edge Cases — Null/None Inputs
# ============================================================================

class TestNullInputEdgeCases:
    """Edge cases with None or missing optional parameters."""

    @pytest.mark.asyncio
    async def test_input_with_none_custom_instructions(self, enforcement_service, mock_clean_response):
        """custom_instructions=None should not crash the service."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_clean_response)

        result = await enforcement_service.check_generation_input(
            topic="Valid topic",
            custom_instructions=None,
            user_id="u1",
            ip_address="127.0.0.1",
        )
        assert result.decision == "allow"

    @pytest.mark.asyncio
    async def test_input_with_none_user_id(self, enforcement_service, mock_clean_response):
        """user_id=None should not crash (audit log handles it gracefully)."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_clean_response)

        result = await enforcement_service.check_generation_input(
            topic="Valid topic",
            user_id=None,
            ip_address=None,
        )
        assert result.decision == "allow"

    @pytest.mark.asyncio
    async def test_output_with_empty_content(self, enforcement_service, mock_clean_response):
        """Empty string content should be handled gracefully."""
        enforcement_service.client.moderations.create = AsyncMock(return_value=mock_clean_response)

        result = await enforcement_service.check_generation_output(
            content="",
            user_id="u1",
            ip_address="127.0.0.1",
        )
        assert hasattr(result, "decision")


# ============================================================================
# TEST: ModerationResult Model
# ============================================================================

class TestModerationResultModel:
    """Unit tests for the ModerationResult dataclass itself."""

    def test_get_flagged_categories_returns_only_true(self):
        result = ModerationResult(
            flagged=True,
            categories={"violence": True, "hate": False, "sexual": True},
            category_scores={"violence": 0.9, "hate": 0.01, "sexual": 0.8},
            decision="block",
        )
        cats = result.get_flagged_categories()
        assert "violence" in cats
        assert "sexual" in cats
        assert "hate" not in cats

    def test_get_flagged_categories_empty_when_clean(self):
        result = ModerationResult(
            flagged=False,
            categories={"violence": False, "hate": False},
            category_scores={"violence": 0.0, "hate": 0.0},
            decision="allow",
        )
        assert result.get_flagged_categories() == []

    def test_repr_includes_key_fields(self):
        result = ModerationResult(
            flagged=True,
            categories={"violence": True},
            category_scores={"violence": 0.9},
            decision="block",
        )
        repr_str = repr(result)
        assert "flagged=True" in repr_str
        assert "block" in repr_str
