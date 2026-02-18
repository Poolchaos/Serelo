# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for multi-LLM provider system (Release 3.0).

Tests the expanded provider abstraction layer with Anthropic and Google:
- Mock-based unit tests for AnthropicProvider
- Mock-based unit tests for GoogleProvider
- Provider switching functionality
- Cost estimation across providers
- Error handling consistency across providers
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.llm import (
    get_llm_provider,
    LLMMessage,
    LLMResponse,
    LLMInsufficientDataError,
    LLMProviderError,
    LLMRateLimitError,
    LLMValidationError,
)
from app.core.llm.anthropic_provider import AnthropicProvider
from app.core.llm.google_provider import GoogleProvider


# ============================================================================
# Anthropic Provider Tests
# ============================================================================


@pytest.mark.asyncio
async def test_anthropic_provider_basic_generation():
    """Test successful generation with Anthropic provider (mocked)."""
    provider = AnthropicProvider(
        api_key="test-anthropic-key",
        default_model="claude-sonnet-4-6"
    )

    # Mock the Anthropic client response
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text="This is a Claude test response.")
    ]
    mock_response.model = "claude-sonnet-4-6"
    mock_response.usage = MagicMock(
        input_tokens=60,
        output_tokens=12,
    )

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        messages = [
            LLMMessage(role="system", content="You are a helpful assistant."),
            LLMMessage(role="user", content="Say hello."),
        ]

        response = await provider.generate(messages, temperature=0.7)

        # Verify response structure
        assert isinstance(response, LLMResponse)
        assert response.content == "This is a Claude test response."
        assert response.model == "claude-sonnet-4-6"
        assert response.prompt_tokens == 60
        assert response.completion_tokens == 12
        assert response.total_tokens == 72
        assert response.provider == "anthropic"

        # Verify cost estimation (Claude: $3/1M input, $15/1M output)
        expected_cost = (60 / 1_000_000) * 3.0 + (12 / 1_000_000) * 15.0
        assert abs(response.cost_estimate - expected_cost) < 0.0001

        # Verify API was called with correct parameters
        mock_create.assert_called_once()
        call_kwargs = mock_create.call_args[1]
        assert call_kwargs["model"] == "claude-sonnet-4-6"
        assert call_kwargs["temperature"] == 0.7
        assert call_kwargs["system"] == "You are a helpful assistant."
        assert len(call_kwargs["messages"]) == 1  # User message only (system separate)


@pytest.mark.asyncio
async def test_anthropic_provider_system_message_handling():
    """Test that system messages are properly separated in Anthropic format."""
    provider = AnthropicProvider(
        api_key="test-anthropic-key",
        default_model="claude-sonnet-4-6"
    )

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Response")]
    mock_response.model = "claude-sonnet-4-6"
    mock_response.usage = MagicMock(input_tokens=50, output_tokens=10)

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        messages = [
            LLMMessage(role="system", content="System prompt part 1."),
            LLMMessage(role="system", content="System prompt part 2."),
            LLMMessage(role="user", content="User message."),
        ]

        await provider.generate(messages)

        # Verify system messages were concatenated
        call_kwargs = mock_create.call_args[1]
        assert "System prompt part 1." in call_kwargs["system"]
        assert "System prompt part 2." in call_kwargs["system"]
        assert len(call_kwargs["messages"]) == 1
        assert call_kwargs["messages"][0]["role"] == "user"


@pytest.mark.asyncio
async def test_anthropic_provider_needs_input_detection():
    """Test detection of NEEDS_INPUT signal in Anthropic response."""
    provider = AnthropicProvider(
        api_key="test-anthropic-key",
        default_model="claude-sonnet-4-6"
    )

    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text="[NEEDS_INPUT] Insufficient source content to generate post.")
    ]
    mock_response.usage = MagicMock(input_tokens=100, output_tokens=50)

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        messages = [LLMMessage(role="user", content="Generate a post.")]

        with pytest.raises(LLMInsufficientDataError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "anthropic"


@pytest.mark.asyncio
async def test_anthropic_provider_rate_limit_error():
    """Test Anthropic rate limit error handling."""
    provider = AnthropicProvider(
        api_key="test-anthropic-key",
        default_model="claude-sonnet-4-6"
    )

    from anthropic import RateLimitError

    mock_response = MagicMock()
    mock_response.status_code = 429
    mock_response.headers = {"retry-after": "60"}
    mock_error = RateLimitError(
        "Rate limit exceeded",
        response=mock_response,
        body={"error": {"message": "Rate limit exceeded"}}
    )

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = mock_error

        messages = [LLMMessage(role="user", content="Test")]

        with pytest.raises(LLMRateLimitError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "anthropic"
        assert exc_info.value.retry_after == 60


@pytest.mark.asyncio
async def test_anthropic_provider_validation_error():
    """Test Anthropic validation error for empty response."""
    provider = AnthropicProvider(
        api_key="test-anthropic-key",
        default_model="claude-sonnet-4-6"
    )

    mock_response = MagicMock()
    mock_response.content = []  # Empty content blocks

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        messages = [LLMMessage(role="user", content="Test")]

        with pytest.raises(LLMValidationError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "anthropic"
        assert "missing content blocks" in exc_info.value.message.lower()


# ============================================================================
# Google Provider Tests
# ============================================================================


@pytest.mark.asyncio
async def test_google_provider_basic_generation():
    """Test successful generation with Google provider (mocked)."""
    provider = GoogleProvider(
        api_key="test-google-key",
        default_model="gemini-2.0-flash"
    )

    # Mock the Gemini response
    mock_response = MagicMock()
    mock_response.candidates = [
        MagicMock(content=MagicMock(parts=[MagicMock(text="This is a Gemini test response.")]))
    ]
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=55,
        candidates_token_count=11,
        total_token_count=66,
    )

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = AsyncMock()
        mock_model.generate_content_async.return_value = mock_response
        mock_model_class.return_value = mock_model

        messages = [
            LLMMessage(role="system", content="You are a helpful assistant."),
            LLMMessage(role="user", content="Say hello."),
        ]

        response = await provider.generate(messages, temperature=0.7)

        # Verify response structure
        assert isinstance(response, LLMResponse)
        assert response.content == "This is a Gemini test response."
        assert response.model == "gemini-2.0-flash"
        assert response.prompt_tokens == 55
        assert response.completion_tokens == 11
        assert response.total_tokens == 66
        assert response.provider == "google"

        # Verify cost estimation (Gemini 2.0 Flash: $0.10/1M input, $0.40/1M output, Feb 2026)
        expected_cost = (55 / 1_000_000) * 0.10 + (11 / 1_000_000) * 0.40
        assert abs(response.cost_estimate - expected_cost) < 0.0001


@pytest.mark.asyncio
async def test_google_provider_system_message_prepending():
    """Test that system messages are prepended to first user message for Gemini."""
    provider = GoogleProvider(
        api_key="test-google-key",
        default_model="gemini-2.0-flash"
    )

    mock_response = MagicMock()
    mock_response.candidates = [
        MagicMock(content=MagicMock(parts=[MagicMock(text="Response")]))
    ]
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=50,
        candidates_token_count=10,
        total_token_count=60,
    )

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = AsyncMock()
        mock_model.generate_content_async.return_value = mock_response
        mock_model_class.return_value = mock_model

        messages = [
            LLMMessage(role="system", content="System instructions."),
            LLMMessage(role="user", content="User query."),
        ]

        await provider.generate(messages)

        # Verify system message was prepended to user message
        call_args = mock_model.generate_content_async.call_args[0]
        assert "System instructions." in call_args[0][0]
        assert "User query." in call_args[0][0]


@pytest.mark.asyncio
async def test_google_provider_needs_input_detection():
    """Test detection of NEEDS_INPUT signal in Google response."""
    provider = GoogleProvider(
        api_key="test-google-key",
        default_model="gemini-2.0-flash"
    )

    mock_response = MagicMock()
    mock_response.candidates = [
        MagicMock(content=MagicMock(parts=[
            MagicMock(text="[NEEDS_INPUT] Cannot generate without proper content.")
        ]))
    ]
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=100,
        candidates_token_count=50,
        total_token_count=150,
    )

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = AsyncMock()
        mock_model.generate_content_async.return_value = mock_response
        mock_model_class.return_value = mock_model

        messages = [LLMMessage(role="user", content="Generate a post.")]

        with pytest.raises(LLMInsufficientDataError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "google"


@pytest.mark.asyncio
async def test_google_provider_rate_limit_error():
    """Test Google rate limit error handling."""
    provider = GoogleProvider(
        api_key="test-google-key",
        default_model="gemini-2.0-flash"
    )

    from google.api_core import exceptions as google_exceptions

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = AsyncMock()
        mock_model.generate_content_async.side_effect = google_exceptions.ResourceExhausted("Quota exceeded")
        mock_model_class.return_value = mock_model

        messages = [LLMMessage(role="user", content="Test")]

        with pytest.raises(LLMRateLimitError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "google"


@pytest.mark.asyncio
async def test_google_provider_validation_error():
    """Test Google validation error for empty response."""
    provider = GoogleProvider(
        api_key="test-google-key",
        default_model="gemini-2.0-flash"
    )

    mock_response = MagicMock()
    mock_response.candidates = []  # Empty candidates

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = AsyncMock()
        mock_model.generate_content_async.return_value = mock_response
        mock_model_class.return_value = mock_model

        messages = [LLMMessage(role="user", content="Test")]

        with pytest.raises(LLMValidationError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "google"
        assert "missing candidates" in exc_info.value.message.lower()


# ============================================================================
# Factory Tests
# ============================================================================


def test_factory_anthropic_provider():
    """Test factory creates Anthropic provider correctly."""
    with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
        provider = get_llm_provider("anthropic")
        assert isinstance(provider, AnthropicProvider)
        assert provider.provider_name == "anthropic"
        assert provider.default_model == "claude-sonnet-4-6"


def test_factory_google_provider():
    """Test factory creates Google provider correctly."""
    with patch.dict("os.environ", {"GOOGLE_API_KEY": "test-key"}):
        provider = get_llm_provider("google")
        assert isinstance(provider, GoogleProvider)
        assert provider.provider_name == "google"
        assert provider.default_model == "gemini-2.0-flash"


def test_factory_missing_anthropic_key():
    """Test factory raises error when ANTHROPIC_API_KEY missing."""
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(LLMProviderError) as exc_info:
            get_llm_provider("anthropic")

        assert "ANTHROPIC_API_KEY" in exc_info.value.message
        assert exc_info.value.provider == "anthropic"
        assert not exc_info.value.retryable


def test_factory_missing_google_key():
    """Test factory raises error when GOOGLE_API_KEY missing."""
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(LLMProviderError) as exc_info:
            get_llm_provider("google")

        assert "GOOGLE_API_KEY" in exc_info.value.message
        assert exc_info.value.provider == "google"
        assert not exc_info.value.retryable


# ============================================================================
# Cost Estimation Tests
# ============================================================================


def test_cost_estimation_comparison():
    """Test cost estimation across all providers for same token usage."""
    # Same usage: 1000 input tokens, 500 output tokens

    openai_response = LLMResponse(
        content="test",
        model="gpt-4o",
        prompt_tokens=1000,
        completion_tokens=500,
        total_tokens=1500,
        provider="openai",
    )

    anthropic_response = LLMResponse(
        content="test",
        model="claude-sonnet-4-6",
        prompt_tokens=1000,
        completion_tokens=500,
        total_tokens=1500,
        provider="anthropic",
    )

    google_response = LLMResponse(
        content="test",
        model="gemini-2.0-flash",
        prompt_tokens=1000,
        completion_tokens=500,
        total_tokens=1500,
        provider="google",
    )

    # Expected costs (per 1M tokens, Feb 2026 pricing):
    # OpenAI GPT-4o: $2.50 input + $10 output = ($2.50 * 0.001) + ($10 * 0.0005) = $0.0025 + $0.005 = $0.0075
    # Anthropic Claude: $3 input + $15 output = ($3 * 0.001) + ($15 * 0.0005) = $0.003 + $0.0075 = $0.0105
    # Google Gemini 2.0 Flash: $0.10 input + $0.40 output = ($0.10 * 0.001) + ($0.40 * 0.0005) = $0.0001 + $0.0002 = $0.0003

    assert abs(openai_response.cost_estimate - 0.0075) < 0.0001
    assert abs(anthropic_response.cost_estimate - 0.0105) < 0.0001
    assert abs(google_response.cost_estimate - 0.0003) < 0.0001

    # Verify cost ordering: Google < OpenAI < Anthropic (Feb 2026 pricing)
    assert google_response.cost_estimate < openai_response.cost_estimate < anthropic_response.cost_estimate
