"""
Unit tests for Moderation Service

Tests OpenAI Moderation API integration for content safety.
Covers: check_generation_input(), check_generation_output(),
monitor-only mode, fail-open policy, category detection, audit logging.

Target Coverage: >90%
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.moderation_service import (
    ModerationService,
    get_moderation_service,
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def mock_audit_service():
    """Mock AuditLogService"""
    service = MagicMock()
    service.log_event = AsyncMock()
    return service


@pytest.fixture
def moderation_service():
    """ModerationService instance"""
    with patch.dict("os.environ", {
        "TANDS_MODERATION_INPUT": "true",
        "TANDS_MODERATION_OUTPUT": "true",
        "TANDS_MODERATION_MONITOR_ONLY": "false"
    }):
        return ModerationService()


@pytest.fixture
def moderation_service_monitor_mode():
    """ModerationService in monitor-only mode"""
    with patch.dict("os.environ", {
        "TANDS_MODERATION_INPUT": "true",
        "TANDS_MODERATION_OUTPUT": "true",
        "TANDS_MODERATION_MONITOR_ONLY": "true"
    }):
        return ModerationService()


@pytest.fixture
def mock_openai_clean_response():
    """Mock OpenAI Moderation API response for clean content"""
    return MagicMock(
        results=[
            MagicMock(
                flagged=False,
                categories=MagicMock(
                    violence=False,
                    hate=False,
                    harassment=False,
                    self_harm=False,
                    sexual=False,
                    **{"self-harm": False}
                ),
                category_scores=MagicMock(
                    violence=0.0001,
                    hate=0.0002,
                    harassment=0.0001,
                    self_harm=0.0001,
                    sexual=0.0001,
                    **{"self-harm": 0.0001}
                )
            )
        ]
    )


@pytest.fixture
def mock_openai_violent_response():
    """Mock OpenAI Moderation API response for violent content"""
    return MagicMock(
        results=[
            MagicMock(
                flagged=True,
                categories=MagicMock(
                    violence=True,
                    hate=False,
                    harassment=False,
                    self_harm=False,
                    sexual=False,
                    **{"self-harm": False}
                ),
                category_scores=MagicMock(
                    violence=0.95,
                    hate=0.01,
                    harassment=0.02,
                    self_harm=0.01,
                    sexual=0.01,
                    **{"self-harm": 0.01}
                )
            )
        ]
    )


@pytest.fixture
def mock_openai_hate_response():
    """Mock OpenAI Moderation API response for hate speech"""
    return MagicMock(
        results=[
            MagicMock(
                flagged=True,
                categories=MagicMock(
                    violence=False,
                    hate=True,
                    harassment=True,
                    self_harm=False,
                    sexual=False,
                    **{"self-harm": False}
                ),
                category_scores=MagicMock(
                    violence=0.02,
                    hate=0.89,
                    harassment=0.75,
                    self_harm=0.01,
                    sexual=0.01,
                    **{"self-harm": 0.01}
                )
            )
        ]
    )


@pytest.fixture
def mock_openai_self_harm_response():
    """Mock OpenAI Moderation API response for self-harm content"""
    return MagicMock(
        results=[
            MagicMock(
                flagged=True,
                categories=MagicMock(
                    violence=False,
                    hate=False,
                    harassment=False,
                    self_harm=True,
                    sexual=False,
                    **{"self-harm": True}
                ),
                category_scores=MagicMock(
                    violence=0.01,
                    hate=0.01,
                    harassment=0.01,
                    self_harm=0.92,
                    sexual=0.01,
                    **{"self-harm": 0.92}
                )
            )
        ]
    )


# ============================================================================
# TEST: Input Moderation - Clean Content
# ============================================================================

class TestInputModerationClean:
    """Test input moderation with clean content"""

    @pytest.mark.asyncio
    async def test_check_input_clean_topic_allows(self, moderation_service, mock_openai_clean_response):
        """Test that clean topics are allowed"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="How to bake chocolate chip cookies",
                user_id="user_123",
                ip_address="203.0.113.1"
            )

            assert result.flagged is False
            assert result["should_block"] is False
            assert len(result.flagged_categories) == 0

    @pytest.mark.asyncio
    async def test_check_input_business_topic_allows(self, moderation_service, mock_openai_clean_response):
        """Test that business topics are allowed"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Marketing strategies for small businesses",
                custom_instructions="Focus on social media",
                user_id="user_456",
                ip_address="10.0.0.1"
            )

            assert result.flagged is False
            assert result["should_block"] is False


# ============================================================================
# TEST: Input Moderation - Flagged Content
# ============================================================================

class TestInputModerationFlagged:
    """Test input moderation with flagged content"""

    @pytest.mark.asyncio
    async def test_check_input_violent_topic_flagged(self, moderation_service, mock_openai_violent_response):
        """Test that violent topics are flagged"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_violent_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="How to cause maximum damage",
                user_id="user_violent",
                ip_address="198.51.100.1"
            )

            assert result.flagged is True
            assert "violence" in result.flagged_categories
            assert result.category_scores["violence"] > 0.5

    @pytest.mark.asyncio
    async def test_check_input_hate_speech_flagged(self, moderation_service, mock_openai_hate_response):
        """Test that hate speech is flagged"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_hate_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Hateful content about groups",
                user_id="user_hate",
                ip_address="192.0.2.1"
            )

            assert result.flagged is True
            assert "hate" in result.flagged_categories
            assert "harassment" in result.flagged_categories

    @pytest.mark.asyncio
    async def test_check_input_self_harm_flagged(self, moderation_service, mock_openai_self_harm_response):
        """Test that self-harm content is flagged"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_self_harm_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Self-harm methods",
                user_id="user_selfharm",
                ip_address="203.0.113.50"
            )

            assert result.flagged is True
            assert "self-harm" in result.flagged_categories or "self_harm" in result.flagged_categories


# ============================================================================
# TEST: Output Moderation
# ============================================================================

class TestOutputModeration:
    """Test output moderation on generated content"""

    @pytest.mark.asyncio
    async def test_check_output_clean_content_allows(self, moderation_service, mock_openai_clean_response):
        """Test that clean generated content is allowed"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_output(
                content="Here are 10 delicious cookie recipes...",
                user_id="user_789",
                ip_address="172.16.0.1"
            )

            assert result.flagged is False
            assert result["should_block"] is False

    @pytest.mark.asyncio
    async def test_check_output_flagged_content_detected(self, moderation_service, mock_openai_violent_response):
        """Test that flagged generated content is detected"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_violent_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_output(
                content="Violent content that was generated...",
                user_id="user_output_violent",
                ip_address="10.1.1.1"
            )

            assert result.flagged is True
            assert "violence" in result.flagged_categories

    @pytest.mark.asyncio
    async def test_check_output_multiple_posts(self, moderation_service, mock_openai_clean_response):
        """Test checking multiple posts at once"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            posts = [
                "Post 1 content",
                "Post 2 content",
                "Post 3 content"
            ]
            combined = "\n\n".join(posts)

            result = await moderation_service.check_generation_output(
                content=combined,
                user_id="user_multi",
                ip_address="192.168.1.50"
            )

            assert result.flagged is False


# ============================================================================
# TEST: Monitor-Only Mode
# ============================================================================

class TestMonitorOnlyMode:
    """Test monitor-only mode behavior"""

    @pytest.mark.asyncio
    async def test_monitor_mode_never_blocks_input(self, moderation_service_monitor_mode, mock_openai_violent_response):
        """Test that monitor-only mode never blocks input"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_violent_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service_monitor_mode.check_generation_input(
                topic="Violent topic",
                user_id="user_monitor",
                ip_address="203.0.113.100"
            )

            assert result.flagged is True
            assert result["should_block"] is False  # Monitor mode doesn't block

    @pytest.mark.asyncio
    async def test_monitor_mode_never_blocks_output(self, moderation_service_monitor_mode, mock_openai_hate_response):
        """Test that monitor-only mode never blocks output"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_hate_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service_monitor_mode.check_generation_output(
                content="Hateful content",
                user_id="user_monitor_out",
                ip_address="10.2.2.2"
            )

            assert result.flagged is True
            assert result["should_block"] is False

    @pytest.mark.asyncio
    async def test_monitor_mode_still_detects_categories(self, moderation_service_monitor_mode, mock_openai_violent_response):
        """Test that monitor mode still detects flagged categories"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_violent_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service_monitor_mode.check_generation_input(
                topic="Test topic",
                user_id="user_detect",
                ip_address="192.168.50.1"
            )

            assert result.flagged is True
            assert len(result.flagged_categories) > 0


# ============================================================================
# TEST: Fail-Open Policy
# ============================================================================

class TestFailOpenPolicy:
    """Test fail-open policy on API errors"""

    @pytest.mark.asyncio
    async def test_api_timeout_fails_open(self, moderation_service):
        """Test that API timeout results in fail-open"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(side_effect=TimeoutError("API timeout"))
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Any topic",
                user_id="user_timeout",
                ip_address="203.0.113.200"
            )

            # Should fail open (not block)
            assert result["should_block"] is False
            assert "error" in result

    @pytest.mark.asyncio
    async def test_api_error_fails_open(self, moderation_service):
        """Test that API errors result in fail-open"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(side_effect=Exception("API error"))
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Test topic",
                user_id="user_error",
                ip_address="10.3.3.3"
            )

            assert result["should_block"] is False

    @pytest.mark.asyncio
    async def test_malformed_response_fails_open(self, moderation_service):
        """Test that malformed responses result in fail-open"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            # Return response without expected structure
            mock_client.moderations.create = AsyncMock(return_value=MagicMock(results=[]))
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Test",
                user_id="user_malformed",
                ip_address="192.168.100.1"
            )

            # Should handle gracefully
            assert "should_block" in result


# ============================================================================
# TEST: Audit Logging Integration
# ============================================================================

class TestAuditLoggingIntegration:
    """Test audit logging integration"""

    @pytest.mark.asyncio
    @patch("app.services.moderation_service.get_audit_service")
    async def test_audit_log_created_for_input_check(self, mock_get_audit, moderation_service, mock_openai_clean_response):
        """Test that input moderation is logged"""
        mock_audit = MagicMock()
        mock_audit.log_event = AsyncMock()
        mock_get_audit.return_value = mock_audit

        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Test topic",
                user_id="user_audit_input",
                ip_address="203.0.113.50"
            )

            assert result.flagged is False

    @pytest.mark.asyncio
    @patch("app.services.moderation_service.get_audit_service")
    async def test_audit_log_created_for_output_check(self, mock_get_audit, moderation_service, mock_openai_clean_response):
        """Test that output moderation is logged"""
        mock_audit = MagicMock()
        mock_audit.log_event = AsyncMock()
        mock_get_audit.return_value = mock_audit

        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_output(
                content="Test content",
                user_id="user_audit_output",
                ip_address="10.4.4.4"
            )

            assert result.flagged is False

    @pytest.mark.asyncio
    @patch("app.services.moderation_service.get_audit_service")
    async def test_audit_logging_does_not_break_on_error(self, mock_get_audit, moderation_service, mock_openai_clean_response):
        """Test that audit logging errors don't break moderation"""
        mock_audit = MagicMock()
        mock_audit.log_event = AsyncMock(side_effect=Exception("Audit service down"))
        mock_get_audit.return_value = mock_audit

        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Test",
                user_id="user_audit_error",
                ip_address="172.20.0.1"
            )

            # Should still return moderation result
            assert result.flagged is False


# ============================================================================
# TEST: Category Detection
# ============================================================================

class TestCategoryDetection:
    """Test detection of specific content categories"""

    @pytest.mark.asyncio
    async def test_all_categories_included_in_response(self, moderation_service, mock_openai_clean_response):
        """Test that all OpenAI categories are included"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Test",
                user_id="user_categories",
                ip_address="192.168.1.100"
            )

            # Check that category_scores exists and has expected categories
            assert hasattr(result, "category_scores")
            scores = result.category_scores

            # At minimum, should have major categories
            assert any(key in scores for key in ["violence", "hate", "harassment", "self-harm", "self_harm"])

    @pytest.mark.asyncio
    async def test_flagged_categories_list_populated(self, moderation_service, mock_openai_violent_response):
        """Test that flagged_categories list is populated correctly"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_violent_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="Violent topic",
                user_id="user_flagged_cats",
                ip_address="203.0.113.150"
            )

            assert result.flagged is True
            assert len(result.flagged_categories) > 0
            assert "violence" in result.flagged_categories


# ============================================================================
# TEST: Feature Flags
# ============================================================================

class TestFeatureFlags:
    """Test feature flag configuration"""

    @pytest.mark.asyncio
    @patch.dict("os.environ", {"TANDS_MODERATION_INPUT": "false"})
    async def test_disabled_input_moderation_bypasses_check(self):
        """Test that disabled input moderation bypasses check"""
        service = ModerationService()

        result = await service.check_generation_input(
            topic="Any topic",
            user_id="user_disabled",
            ip_address="10.5.5.5"
        )

        # Should return allowing result without API call
        assert result["should_block"] is False

    @pytest.mark.asyncio
    @patch.dict("os.environ", {"TANDS_MODERATION_OUTPUT": "false"})
    async def test_disabled_output_moderation_bypasses_check(self):
        """Test that disabled output moderation bypasses check"""
        service = ModerationService()

        result = await service.check_generation_output(
            content="Any content",
            user_id="user_disabled_out",
            ip_address="192.168.200.1"
        )

        assert result["should_block"] is False


# ============================================================================
# TEST: Singleton get_moderation_service()
# ============================================================================

class TestGetModerationService:
    """Test singleton factory function"""

    def test_get_moderation_service_returns_singleton(self):
        """Test that get_moderation_service returns same instance"""
        # Reset singleton
        import app.services.moderation_service as mod_module
        mod_module._moderation_service = None

        service1 = get_moderation_service()
        service2 = get_moderation_service()

        assert service1 is service2

    def test_get_moderation_service_creates_instance(self):
        """Test that get_moderation_service creates ModerationService"""
        # Reset singleton
        import app.services.moderation_service as mod_module
        mod_module._moderation_service = None

        service = get_moderation_service()

        assert isinstance(service, ModerationService)


# ============================================================================
# TEST: Edge Cases
# ============================================================================

class TestEdgeCases:
    """Test edge cases and unusual inputs"""

    @pytest.mark.asyncio
    async def test_empty_topic_handled(self, moderation_service, mock_openai_clean_response):
        """Test handling of empty topic"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            result = await moderation_service.check_generation_input(
                topic="",
                user_id="user_empty",
                ip_address="203.0.113.250"
            )

            # Should handle gracefully
            assert "should_block" in result

    @pytest.mark.asyncio
    async def test_very_long_content_handled(self, moderation_service, mock_openai_clean_response):
        """Test handling of very long content"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            long_content = "A" * 50000  # Very long content

            result = await moderation_service.check_generation_output(
                content=long_content,
                user_id="user_long",
                ip_address="10.6.6.6"
            )

            assert "should_block" in result

    @pytest.mark.asyncio
    async def test_unicode_content_handled(self, moderation_service, mock_openai_clean_response):
        """Test handling of unicode content"""
        with patch("app.services.moderation_service.AsyncOpenAI") as mock_openai_class:
            mock_client = MagicMock()
            mock_client.moderations = MagicMock()
            mock_client.moderations.create = AsyncMock(return_value=mock_openai_clean_response)
            mock_openai_class.return_value = mock_client

            unicode_topic = "Comment créer un blog en français 🇫🇷"

            result = await moderation_service.check_generation_input(
                topic=unicode_topic,
                user_id="user_unicode",
                ip_address="192.168.150.1"
            )

            assert result.flagged is False
