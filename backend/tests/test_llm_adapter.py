# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for LLM adapter pattern (Release 0.5).

Tests the provider abstraction layer without making actual API calls:
- Mock-based unit tests for OpenAIProvider
- [NEEDS_INPUT] detection logic
- Error handling and exception translation
- Factory pattern provider instantiation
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
from app.core.llm.openai_provider import OpenAIProvider


@pytest.mark.asyncio
async def test_openai_provider_basic_generation():
    """Test successful generation with OpenAI provider (mocked)."""
    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    # Mock the OpenAI client response
    mock_completion = MagicMock()
    mock_completion.choices = [
        MagicMock(message=MagicMock(content="This is a test response."))
    ]
    mock_completion.model = "gpt-4o-2024-05-13"
    mock_completion.usage = MagicMock(
        prompt_tokens=50,
        completion_tokens=10,
        total_tokens=60,
    )

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_completion

        messages = [
            LLMMessage(role="system", content="You are a helpful assistant."),
            LLMMessage(role="user", content="Say hello."),
        ]

        response = await provider.generate(messages, temperature=0.7)

        # Verify response structure
        assert isinstance(response, LLMResponse)
        assert response.content == "This is a test response."
        assert response.model == "gpt-4o-2024-05-13"
        assert response.prompt_tokens == 50
        assert response.completion_tokens == 10
        assert response.total_tokens == 60
        assert response.provider == "openai"

        # Verify API was called with correct parameters
        mock_create.assert_called_once()
        call_kwargs = mock_create.call_args[1]
        assert call_kwargs["model"] == "gpt-4o-2024-05-13"
        assert call_kwargs["temperature"] == 0.7
        assert len(call_kwargs["messages"]) == 2


@pytest.mark.asyncio
async def test_openai_provider_needs_input_detection():
    """Test detection of NEEDS_INPUT signal in OpenAI response (insufficient source content)."""
    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    # Mock OpenAI response with NEEDS_INPUT signal
    mock_completion = MagicMock()
    mock_completion.choices = [
        MagicMock(
            message=MagicMock(content="[NEEDS_INPUT] Insufficient source content to generate post."),
            finish_reason="stop"
        )
    ]
    mock_completion.usage = MagicMock(
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150
    )

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_completion

        messages = [
            LLMMessage(role="user", content="Generate content from insufficient sources."),
        ]

        # Should raise LLMInsufficientDataError (not wrapped in LLMProviderError)
        with pytest.raises(LLMInsufficientDataError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "openai"
        assert not exc_info.value.retryable  # Should NOT be retryable


@pytest.mark.asyncio
async def test_openai_provider_rate_limit_error():
    """Test rate limit errors are properly translated to LLMRateLimitError."""
    from openai import RateLimitError as OpenAIRateLimitError
    import httpx

    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    # Create mock response for rate limit error
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 429
    mock_response.headers = {}

    # Mock rate limit exception with proper signature
    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = OpenAIRateLimitError(
            "Rate limit exceeded",
            response=mock_response,
            body=None
        )

        messages = [
            LLMMessage(role="user", content="Test message"),
        ]

        # Should raise LLMRateLimitError
        with pytest.raises(LLMRateLimitError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "openai"
        assert exc_info.value.retryable  # Rate limits ARE retryable


@pytest.mark.asyncio
async def test_openai_provider_api_error():
    """Test API errors are translated to LLMProviderError."""
    from openai import APIError as OpenAIAPIError
    import httpx

    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    # Create mock request for API error
    mock_request = MagicMock(spec=httpx.Request)
    mock_request.method = "POST"
    mock_request.url = "https://api.openai.com/v1/chat/completions"

    # Mock API error (500, 503, etc.) with proper signature
    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = OpenAIAPIError(
            "Internal server error",
            request=mock_request,
            body=None
        )

        messages = [
            LLMMessage(role="user", content="Test message"),
        ]

        # Should raise LLMProviderError
        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "openai"
        assert exc_info.value.retryable  # Transient API errors are retryable


@pytest.mark.asyncio
async def test_openai_provider_validation_error_missing_content():
    """Test validation error when response is missing content."""
    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    # Mock response with None content
    mock_completion = MagicMock()
    mock_completion.choices = [
        MagicMock(message=MagicMock(content=None))  # Invalid: content is None
    ]
    mock_completion.model = "gpt-4o-2024-05-13"
    mock_completion.usage = MagicMock(
        prompt_tokens=50,
        completion_tokens=10,
        total_tokens=60,
    )

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_completion

        messages = [
            LLMMessage(role="user", content="Test message"),
        ]

        # Should raise LLMValidationError
        with pytest.raises(LLMValidationError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "openai"
        assert "content is None" in str(exc_info.value)


@pytest.mark.asyncio
async def test_openai_provider_validation_error_missing_choices():
    """Test validation error when response is missing choices array."""
    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    # Mock response with empty choices
    mock_completion = MagicMock()
    mock_completion.choices = []  # Invalid: empty choices
    mock_completion.model = "gpt-4o-2024-05-13"
    mock_completion.usage = MagicMock(
        prompt_tokens=50,
        completion_tokens=10,
        total_tokens=60,
    )

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_completion

        messages = [
            LLMMessage(role="user", content="Test message"),
        ]

        # Should raise LLMValidationError
        with pytest.raises(LLMValidationError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "openai"
        assert "missing choices" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_openai_provider_custom_temperature():
    """Test that custom temperature settings are passed to API."""
    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    mock_completion = MagicMock()
    mock_completion.choices = [
        MagicMock(message=MagicMock(content="Test response"))
    ]
    mock_completion.model = "gpt-4o-2024-05-13"
    mock_completion.usage = MagicMock(
        prompt_tokens=50,
        completion_tokens=10,
        total_tokens=60,
    )

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_completion

        messages = [
            LLMMessage(role="user", content="Test"),
        ]

        # Test with APPROVED drafting temperature
        await provider.generate(messages, temperature=0.5)
        assert mock_create.call_args[1]["temperature"] == 0.5

        # Test with APPROVED metadata temperature
        await provider.generate(messages, temperature=0.2)
        assert mock_create.call_args[1]["temperature"] == 0.2


@pytest.mark.asyncio
async def test_openai_provider_cost_estimation():
    """Test cost estimation for GPT-4o responses."""
    provider = OpenAIProvider(
        api_key="test-api-key",
        default_model="gpt-4o-2024-05-13"
    )

    mock_completion = MagicMock()
    mock_completion.choices = [
        MagicMock(message=MagicMock(content="Test response"))
    ]
    mock_completion.model = "gpt-4o-2024-05-13"
    mock_completion.usage = MagicMock(
        prompt_tokens=1000,  # 1K input tokens
        completion_tokens=500,  # 500 output tokens
        total_tokens=1500,
    )

    with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_completion

        messages = [
            LLMMessage(role="user", content="Test"),
        ]

        response = await provider.generate(messages)

        # GPT-4o pricing: $5/1M input, $15/1M output
        # Expected: (1000/1M * $5) + (500/1M * $15) = $0.005 + $0.0075 = $0.0125
        assert response.cost_estimate == pytest.approx(0.0125, rel=1e-6)


def test_llm_message_to_openai_format():
    """Test LLMMessage conversion to OpenAI format."""
    msg = LLMMessage(role="user", content="Hello, world!")

    openai_format = msg.to_openai()

    assert openai_format == {"role": "user", "content": "Hello, world!"}


def test_llm_message_system_role():
    """Test system message format."""
    msg = LLMMessage(role="system", content="You are a helpful assistant.")

    openai_format = msg.to_openai()

    assert openai_format["role"] == "system"
    assert openai_format["content"] == "You are a helpful assistant."


def test_factory_get_openai_provider():
    """Test factory creates OpenAI provider correctly."""
    import os

    # Mock environment variables
    with patch.dict(os.environ, {
        "OPENAI_API_KEY": "test-api-key",
        "OPENAI_DEFAULT_MODEL": "gpt-4o-2024-05-13",
        "LLM_PROVIDER": "openai",
    }):
        provider = get_llm_provider()

        assert isinstance(provider, OpenAIProvider)
        assert provider.provider_name == "openai"
        assert provider.default_model == "gpt-4o-2024-05-13"


def test_factory_missing_api_key():
    """Test factory raises error when API key is missing."""
    import os

    # Mock environment without API key
    with patch.dict(os.environ, {
        "OPENAI_API_KEY": "",  # Empty key
        "LLM_PROVIDER": "openai",
    }, clear=True):
        from app.core.llm.exceptions import LLMProviderError

        with pytest.raises(LLMProviderError) as exc_info:
            get_llm_provider()

        assert "OPENAI_API_KEY" in str(exc_info.value)
        assert not exc_info.value.retryable  # Config errors not retryable


def test_factory_invalid_provider():
    """Test factory raises error for unsupported provider."""
    import os

    with patch.dict(os.environ, {
        "LLM_PROVIDER": "invalid_provider",
    }):
        from app.core.llm.exceptions import LLMProviderError

        with pytest.raises(LLMProviderError) as exc_info:
            get_llm_provider("invalid_provider")

        assert "Unknown provider" in str(exc_info.value)
        assert "invalid_provider" in str(exc_info.value)

