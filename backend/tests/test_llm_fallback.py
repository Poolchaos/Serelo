# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Comprehensive test suite for LLM fallback service.

Tests:
- Primary provider success (no fallback needed)
- Primary failure → fallback success
- All providers fail → proper error raised
- Rate limit retry with exponential backoff
- Circuit breaker logic
- Provider selection strategies
- Cost estimation and comparison
- Fallback metrics tracking

Run:
    pytest backend/tests/test_llm_fallback.py -v
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from app.services.llm_fallback_service import (
    LLMFallbackService,
    ProviderHealthStatus,
    FallbackAttempt,
    get_fallback_service,
)
from app.core.llm import LLMMessage, LLMResponse
from app.core.llm.exceptions import (
    LLMProviderError,
    LLMRateLimitError,
    LLMInsufficientDataError,
    LLMValidationError,
)
from app.core.llm.config import get_llm_config, LLMProviderConfig
from app.core.llm.strategy import ProviderSelector, ProviderRecommendation


# Test Fixtures
@pytest.fixture
def mock_response():
    """Create a mock LLM response."""
    return LLMResponse(
        content="Generated content",
        model="gpt-4o-2024-05-13",
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150,
        provider="openai",
    )


@pytest.fixture
def test_messages():
    """Create test messages."""
    return [
        LLMMessage(role="system", content="You are a writer."),
        LLMMessage(role="user", content="Write an intro."),
    ]


@pytest.fixture
def fallback_service():
    """Create a fresh fallback service for each test."""
    service = LLMFallbackService(
        fallback_chain=["openai", "anthropic", "google"],
        max_retries_per_provider=3,
        circuit_break_threshold=3,
    )
    return service


# ========================================
# Primary Provider Success Tests
# ========================================


@pytest.mark.asyncio
async def test_primary_provider_success(fallback_service, test_messages, mock_response):
    """
    Test: Primary provider succeeds without needing fallback.

    Expected: Returns response from primary provider, no fallback attempts.
    """
    # Mock get_llm_provider to return a provider that succeeds
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        mock_provider = MagicMock()
        mock_provider.generate = AsyncMock(return_value=mock_response)
        mock_get_provider.return_value = mock_provider

        # Execute
        response = await fallback_service.generate_with_fallback(
            messages=test_messages,
            temperature=0.5,
        )

        # Assertions
        assert response == mock_response
        assert response.provider == "openai"
        assert fallback_service.total_requests == 1
        assert fallback_service.primary_success_count == 1
        assert fallback_service.fallback_success_count == 0
        assert fallback_service.total_failure_count == 0

        # Should only call primary provider
        assert mock_get_provider.call_count == 1
        mock_get_provider.assert_called_with("openai")


# ========================================
# Fallback Logic Tests
# ========================================


@pytest.mark.asyncio
async def test_primary_fails_fallback_succeeds(fallback_service, test_messages, mock_response):
    """
    Test: Primary provider fails, fallback to secondary provider succeeds.

    Expected: Returns response from Anthropic, logs fallback attempt.
    """
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        # Primary (OpenAI) fails
        openai_provider = MagicMock()
        openai_provider.generate = AsyncMock(
            side_effect=LLMProviderError(
                message="API error",
                provider="openai",
                retryable=False,
            )
        )

        # Fallback (Anthropic) succeeds
        anthropic_provider = MagicMock()
        anthropic_response = LLMResponse(
            content="Fallback content",
            model="claude-3-5-sonnet-20241022",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
            provider="anthropic",
        )
        anthropic_provider.generate = AsyncMock(return_value=anthropic_response)

        # Mock provider selection
        def get_provider_side_effect(provider_name):
            if provider_name == "openai":
                return openai_provider
            elif provider_name == "anthropic":
                return anthropic_provider
            return None

        mock_get_provider.side_effect = get_provider_side_effect

        # Execute
        response = await fallback_service.generate_with_fallback(
            messages=test_messages,
            temperature=0.5,
        )

        # Assertions
        assert response == anthropic_response
        assert response.provider == "anthropic"
        assert fallback_service.total_requests == 1
        assert fallback_service.primary_success_count == 0
        assert fallback_service.fallback_success_count == 1
        assert fallback_service.total_failure_count == 0

        # Should call OpenAI then Anthropic
        assert mock_get_provider.call_count == 2


@pytest.mark.asyncio
async def test_all_providers_fail(fallback_service, test_messages):
    """
    Test: All providers in fallback chain fail.

    Expected: Raises error from primary provider, logs all attempts.
    """
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        # All providers fail
        primary_error = LLMProviderError(
            message="Primary API error",
            provider="openai",
            retryable=False,
        )

        mock_provider = MagicMock()
        mock_provider.generate = AsyncMock(side_effect=primary_error)
        mock_get_provider.return_value = mock_provider

        # Execute
        with pytest.raises(LLMProviderError) as exc_info:
            await fallback_service.generate_with_fallback(
                messages=test_messages,
                temperature=0.5,
            )

        # Assertions
        assert exc_info.value == primary_error
        assert fallback_service.total_requests == 1
        assert fallback_service.primary_success_count == 0
        assert fallback_service.fallback_success_count == 0
        assert fallback_service.total_failure_count == 1

        # Should try all 3 providers
        assert mock_get_provider.call_count == 3


# ========================================
# Rate Limit Retry Tests
# ========================================


@pytest.mark.asyncio
async def test_rate_limit_retry_succeeds(fallback_service, test_messages, mock_response):
    """
    Test: Rate limit on attempt 1, success on retry attempt 2.

    Expected: Retries with exponential backoff, succeeds without fallback.
    """
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        with patch("asyncio.sleep") as mock_sleep:  # Mock sleep to speed up test
            mock_provider = MagicMock()

            # First call fails with rate limit, second succeeds
            mock_provider.generate = AsyncMock(
                side_effect=[
                    LLMRateLimitError(
                        message="Rate limit exceeded",
                        provider="openai",
                        retry_after=None,
                    ),
                    mock_response,
                ]
            )
            mock_get_provider.return_value = mock_provider

            # Execute
            response = await fallback_service.generate_with_fallback(
                messages=test_messages,
                temperature=0.5,
            )

            # Assertions
            assert response == mock_response
            assert fallback_service.primary_success_count == 1
            assert mock_provider.generate.call_count == 2

            # Should sleep 2 seconds (2^1) before retry
            mock_sleep.assert_called_once_with(2)


@pytest.mark.asyncio
async def test_rate_limit_all_retries_exhausted(fallback_service, test_messages, mock_response):
    """
    Test: Rate limited on all retry attempts, fallback succeeds.

    Expected: Exhausts retries with exponential backoff, tries next provider.
    """
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        with patch("asyncio.sleep") as mock_sleep:
            # Primary provider rate limited on all attempts
            openai_provider = MagicMock()
            openai_provider.generate = AsyncMock(
                side_effect=LLMRateLimitError(
                    message="Rate limit exceeded",
                    provider="openai",
                    retry_after=None,
                )
            )

            # Fallback provider succeeds
            anthropic_provider = MagicMock()
            anthropic_response = LLMResponse(
                content="Fallback content",
                model="claude-3-5-sonnet-20241022",
                prompt_tokens=100,
                completion_tokens=50,
                total_tokens=150,
                provider="anthropic",
            )
            anthropic_provider.generate = AsyncMock(return_value=anthropic_response)

            def get_provider_side_effect(provider_name):
                if provider_name == "openai":
                    return openai_provider
                elif provider_name == "anthropic":
                    return anthropic_provider
                return None

            mock_get_provider.side_effect = get_provider_side_effect

            # Execute
            response = await fallback_service.generate_with_fallback(
                messages=test_messages,
                temperature=0.5,
            )

            # Assertions
            assert response.provider == "anthropic"
            assert fallback_service.fallback_success_count == 1

            # Should retry primary 3 times with exponential backoff
            assert openai_provider.generate.call_count == 3
            assert mock_sleep.call_count == 2  # Sleep before attempt 2 and 3
            # Sleep durations: 2, 4 seconds
            assert mock_sleep.call_args_list[0][0][0] == 2
            assert mock_sleep.call_args_list[1][0][0] == 4


# ========================================
# Circuit Breaker Tests
# ========================================


def test_provider_health_record_success():
    """Test: Recording successful request resets health status."""
    health = ProviderHealthStatus(provider_name="openai")
    health.failure_count = 5
    health.circuit_open = True

    health.record_success()

    assert health.failure_count == 0
    assert health.circuit_open is False
    assert health.last_success_time is not None


def test_provider_health_record_failure_opens_circuit():
    """Test: Recording 3 failures opens circuit breaker."""
    health = ProviderHealthStatus(provider_name="openai")

    # Record 3 failures
    health.record_failure(circuit_break_threshold=3)
    assert health.failure_count == 1
    assert health.circuit_open is False

    health.record_failure(circuit_break_threshold=3)
    assert health.failure_count == 2
    assert health.circuit_open is False

    health.record_failure(circuit_break_threshold=3)
    assert health.failure_count == 3
    assert health.circuit_open is True
    assert health.circuit_open_until is not None


def test_provider_health_circuit_reopens_after_cooldown():
    """Test: Circuit breaker reopens after 5-minute cooldown."""
    health = ProviderHealthStatus(provider_name="openai")
    health.failure_count = 3
    health.circuit_open = True
    health.circuit_open_until = datetime.utcnow() - timedelta(minutes=1)  # Expired

    assert health.is_available() is True  # Circuit reopened
    assert health.circuit_open is False  # Reset on check
    assert health.failure_count == 0  # Reset for fresh start


@pytest.mark.asyncio
async def test_circuit_breaker_skips_failing_provider(fallback_service, test_messages):
    """
    Test: Circuit breaker opens after repeated failures.

    Expected: After 3 failures, provider's circuit breaker opens.
    """
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        # Simulate 3 failures to open circuit
        mock_provider = MagicMock()
        mock_provider.generate = AsyncMock(
            side_effect=LLMProviderError(
                message="API error",
                provider="openai",
                retryable=False,
            )
        )
        mock_get_provider.return_value = mock_provider

        for _ in range(3):
            with pytest.raises(LLMProviderError):
                await fallback_service.generate_with_fallback(
                    messages=test_messages,
                    temperature=0.5,
                )

        # Circuit should be open for OpenAI
        assert fallback_service.provider_health["openai"].circuit_open is True
        assert fallback_service.provider_health["openai"].failure_count == 3
        
        # All 3 providers should have circuit breakers open (all failed 3 times each)
        for provider_name in ["openai", "anthropic", "google"]:
            health = fallback_service.provider_health[provider_name]
            assert health.circuit_open is True, f"{provider_name} circuit should be open"
            assert health.circuit_open_until is not None


# ========================================
# Special Error Handling Tests
# ========================================


@pytest.mark.asyncio
async def test_insufficient_data_error_no_fallback(fallback_service, test_messages):
    """
    Test: [NEEDS_INPUT] signal stops fallback chain.

    Expected: Raises LLMInsufficientDataError immediately, doesn't try other providers.
    """
    with patch("app.services.llm_fallback_service.get_llm_provider") as mock_get_provider:
        mock_provider = MagicMock()
        mock_provider.generate = AsyncMock(
            side_effect=LLMInsufficientDataError(provider="openai")
        )
        mock_get_provider.return_value = mock_provider

        # Execute
        with pytest.raises(LLMInsufficientDataError):
            await fallback_service.generate_with_fallback(
                messages=test_messages,
                temperature=0.5,
            )

        # Should only call primary provider (no fallback for data issues)
        assert mock_get_provider.call_count == 1


# ========================================
# Metrics and Stats Tests
# ========================================


def test_fallback_stats_tracking(fallback_service):
    """Test: Fallback stats are accurately tracked."""
    fallback_service.total_requests = 10
    fallback_service.primary_success_count = 7
    fallback_service.fallback_success_count = 2
    fallback_service.total_failure_count = 1

    stats = fallback_service.get_fallback_stats()

    assert stats["total_requests"] == 10
    assert stats["primary_success_count"] == 7
    assert stats["fallback_success_count"] == 2
    assert stats["total_failure_count"] == 1
    assert stats["primary_success_rate"] == "70.0%"


def test_reset_stats(fallback_service):
    """Test: Resetting stats clears all metrics."""
    fallback_service.total_requests = 10
    fallback_service.primary_success_count = 7
    fallback_service.provider_health["openai"].failure_count = 5

    fallback_service.reset_stats()

    assert fallback_service.total_requests == 0
    assert fallback_service.primary_success_count == 0
    assert fallback_service.fallback_success_count == 0
    assert fallback_service.total_failure_count == 0
    assert fallback_service.provider_health["openai"].failure_count == 0


# ========================================
# Configuration Tests
# ========================================


def test_get_llm_config_defaults():
    """Test: Config loads with sensible defaults when no env vars set."""
    with patch.dict("os.environ", {}, clear=True):
        config = get_llm_config()

        assert config.fallback_chain == ["openai", "anthropic", "google"]
        assert config.cost_optimization_mode == "balanced"
        assert config.use_gemini_for_long_context is True
        assert config.long_context_threshold == 50000


def test_get_llm_config_custom():
    """Test: Config respects environment variables."""
    with patch.dict(
        "os.environ",
        {
            "LLM_PROVIDER_FALLBACK_CHAIN": "anthropic,google",
            "LLM_COST_OPTIMIZATION_MODE": "aggressive",
            "LLM_USE_GEMINI_FOR_LONG_CONTEXT": "false",
            "LLM_LONG_CONTEXT_THRESHOLD": "100000",
        },
    ):
        config = get_llm_config()

        assert config.fallback_chain == ["anthropic", "google"]
        assert config.cost_optimization_mode == "aggressive"
        assert config.use_gemini_for_long_context is False
        assert config.long_context_threshold == 100000


def test_config_optimal_provider_selection():
    """Test: Config selects optimal provider based on use case."""
    config = LLMProviderConfig(
        fallback_chain=["openai", "anthropic", "google"],
        cost_optimization_mode="balanced",
        use_gemini_for_long_context=True,
        long_context_threshold=50000,
        openai_model="",
        anthropic_model="",
        google_model="",
    )

    # Metadata: Use OpenAI (speed)
    assert config.get_optimal_provider("metadata", 200) == "openai"

    # Long document: Use Gemini (cost)
    assert config.get_optimal_provider("long_document", 100000) == "google"

    # General: Use OpenAI (quality)
    assert config.get_optimal_provider("general", 2000) == "openai"


def test_config_cost_estimation():
    """Test: Config accurately estimates costs."""
    config = get_llm_config()

    # GPT-4o: $5/1M input, $15/1M output
    openai_cost = config.estimate_cost("openai", 1000, 500)
    assert abs(openai_cost - 0.0125) < 0.0001  # $0.005 + $0.0075

    # Claude: $3/1M input, $15/1M output
    anthropic_cost = config.estimate_cost("anthropic", 1000, 500)
    assert abs(anthropic_cost - 0.0105) < 0.0001  # $0.003 + $0.0075

    # Gemini: $1.25/1M input, $7/1M output
    google_cost = config.estimate_cost("google", 1000, 500)
    assert abs(google_cost - 0.00475) < 0.0001  # $0.00125 + $0.0035


# ========================================
# Provider Selector Tests
# ========================================


def test_provider_selector_metadata():
    """Test: Selector chooses OpenAI for metadata (speed priority)."""
    selector = ProviderSelector()
    provider = selector.select_provider("metadata", 200)
    assert provider == "openai"


def test_provider_selector_long_context():
    """Test: Selector chooses Gemini for long context (cost priority)."""
    selector = ProviderSelector()
    provider = selector.select_provider("long_document", 100000)
    assert provider == "google"


def test_provider_recommendation():
    """Test: Recommendation includes reasoning and cost analysis."""
    selector = ProviderSelector()
    rec = selector.get_provider_recommendation("long_document", 100000, 5000)

    assert rec.provider == "google"
    assert "Gemini" in rec.reason or "cost" in rec.reason.lower()
    assert rec.estimated_cost > 0
    assert rec.cost_savings is not None  # Should show savings vs OpenAI


def test_monthly_cost_estimation():
    """Test: Monthly cost estimation across providers."""
    selector = ProviderSelector()
    costs = selector.estimate_monthly_cost(
        use_case="section",
        requests_per_month=10000,
        avg_input_tokens=2000,
        avg_output_tokens=1000,
    )

    assert "openai" in costs
    assert "anthropic" in costs
    assert "google" in costs
    assert costs["google"] < costs["anthropic"] < costs["openai"]  # Cost order


def test_strategy_comparison():
    """Test: Compare cost optimization strategies."""
    selector = ProviderSelector()
    comparison = selector.compare_strategies(
        use_case="section",
        requests_per_month=10000,
        avg_input_tokens=2000,
        avg_output_tokens=1000,
    )

    assert "disabled" in comparison
    assert "balanced" in comparison
    assert "aggressive" in comparison

    # Disabled mode uses primary (OpenAI)
    assert comparison["disabled"]["provider"] == "openai"

    # Balanced mode optimizes selectively
    assert comparison["balanced"]["provider"] in ["openai", "anthropic", "google"]

    # Aggressive mode uses cheapest (Anthropic for medium content)
    assert comparison["aggressive"]["provider"] == "anthropic"
