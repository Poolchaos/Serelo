# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for multi-LLM provider support (Release 3.0).

Tests the expanded provider abstraction layer with Anthropic and Google:
- Mock-based unit tests for AnthropicProvider
- Mock-based unit tests for GoogleProvider
- Provider factory selection logic
- Error handling and exception translation across all providers
- Cost estimation for each provider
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


# ======================================================================================
# Anthropic Claude Provider Tests
# ======================================================================================


@pytest.mark.asyncio
async def test_anthropic_provider_basic_generation():
    """Test successful generation with Anthropic provider (mocked)."""
    provider = AnthropicProvider(
        api_key="test-api-key",
        default_model="claude-3-5-sonnet-20241022"
    )

    # Mock the Anthropic client response
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="This is a Claude response.")]
    mock_response.model = "claude-3-5-sonnet-20241022"
    mock_response.usage = MagicMock(
        input_tokens=50,
        output_tokens=10,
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
        assert response.content == "This is a Claude response."
        assert response.model == "claude-3-5-sonnet-20241022"
        assert response.prompt_tokens == 50
        assert response.completion_tokens == 10
        assert response.total_tokens == 60
        assert response.provider == "anthropic"

        # Verify API was called with correct parameters
        mock_create.assert_called_once()
        call_kwargs = mock_create.call_args[1]
        assert call_kwargs["model"] == "claude-3-5-sonnet-20241022"
        assert call_kwargs["temperature"] == 0.7
        assert call_kwargs["system"] == "You are a helpful assistant."
        assert len(call_kwargs["messages"]) == 1  # Only user message in conversation


@pytest.mark.asyncio
async def test_anthropic_provider_needs_input_detection():
    """Test detection of NEEDS_INPUT signal in Anthropic response."""
    provider = AnthropicProvider(
        api_key="test-api-key",
        default_model="claude-3-5-sonnet-20241022"
    )

    # Mock Anthropic response with NEEDS_INPUT signal
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text="[NEEDS_INPUT] Insufficient source content to generate post.")
    ]
    mock_response.usage = MagicMock(
        input_tokens=100,
        output_tokens=50,
    )

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        messages = [
            LLMMessage(role="user", content="Generate a post about Python."),
        ]

        # Should raise LLMInsufficientDataError
        with pytest.raises(LLMInsufficientDataError) as exc_info:
            await provider.generate(messages, temperature=0.5)

        assert exc_info.value.provider == "anthropic"


@pytest.mark.asyncio
async def test_anthropic_provider_rate_limit_error():
    """Test Anthropic rate limit error handling."""
    provider = AnthropicProvider(
        api_key="test-api-key",
        default_model="claude-3-5-sonnet-20241022"
    )

    # Mock rate limit error with required parameters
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
        assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_anthropic_cost_estimation():
    """Test cost estimation for Anthropic Claude."""
    provider = AnthropicProvider(
        api_key="test-api-key",
        default_model="claude-3-5-sonnet-20241022"
    )

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Test response.")]
    mock_response.model = "claude-3-5-sonnet-20241022"
    mock_response.usage = MagicMock(
        input_tokens=1000,  # 1000 tokens
        output_tokens=2000,  # 2000 tokens
    )

    with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        messages = [LLMMessage(role="user", content="Test")]
        response = await provider.generate(messages)

        # Claude 3.5 Sonnet: $3/1M input, $15/1M output
        # Expected: (1000/1M * 3) + (2000/1M * 15) = 0.003 + 0.03 = 0.033
        assert abs(response.cost_estimate - 0.033) < 0.0001


# ======================================================================================
# Google Gemini Provider Tests
# ======================================================================================


@pytest.mark.asyncio
async def test_google_provider_basic_generation():
    """Test successful generation with Google provider (mocked)."""
    provider = GoogleProvider(
        api_key="test-api-key",
        default_model="gemini-1.5-pro"
    )

    # Mock the Google client response
    mock_response = MagicMock()
    mock_candidate = MagicMock()
    mock_content = MagicMock()
    mock_part = MagicMock()
    mock_part.text = "This is a Gemini response."
    mock_content.parts = [mock_part]
    mock_candidate.content = mock_content
    mock_response.candidates = [mock_candidate]
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=50,
        candidates_token_count=10,
        total_token_count=60,
    )

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = MagicMock()
        mock_model_class.return_value = mock_model
        mock_model.generate_content_async = AsyncMock(return_value=mock_response)

        messages = [
            LLMMessage(role="system", content="You are a helpful assistant."),
            LLMMessage(role="user", content="Say hello."),
        ]

        response = await provider.generate(messages, temperature=0.7)

        # Verify response structure
        assert isinstance(response, LLMResponse)
        assert response.content == "This is a Gemini response."
        assert response.model == "gemini-1.5-pro"
        assert response.prompt_tokens == 50
        assert response.completion_tokens == 10
        assert response.total_tokens == 60
        assert response.provider == "google"


@pytest.mark.asyncio
async def test_google_provider_needs_input_detection():
    """Test detection of NEEDS_INPUT signal in Google response."""
    provider = GoogleProvider(
        api_key="test-api-key",
        default_model="gemini-1.5-pro"
    )

    # Mock Google response with NEEDS_INPUT signal
    mock_response = MagicMock()
    mock_candidate = MagicMock()
    mock_content = MagicMock()
    mock_part = MagicMock()
    mock_part.text = "[NEEDS_INPUT] Insufficient source content."
    mock_content.parts = [mock_part]
    mock_candidate.content = mock_content
    mock_response.candidates = [mock_candidate]
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=100,
        candidates_token_count=50,
        total_token_count=150,
    )

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = MagicMock()
        mock_model_class.return_value = mock_model
        mock_model.generate_content_async = AsyncMock(return_value=mock_response)

        messages = [LLMMessage(role="user", content="Generate a post.")]

        with pytest.raises(LLMInsufficientDataError) as exc_info:
            await provider.generate(messages)

        assert exc_info.value.provider == "google"


@pytest.mark.asyncio
async def test_google_cost_estimation():
    """Test cost estimation for Google Gemini."""
    provider = GoogleProvider(
        api_key="test-api-key",
        default_model="gemini-1.5-pro"
    )

    mock_response = MagicMock()
    mock_candidate = MagicMock()
    mock_content = MagicMock()
    mock_part = MagicMock()
    mock_part.text = "Test response."
    mock_content.parts = [mock_part]
    mock_candidate.content = mock_content
    mock_response.candidates = [mock_candidate]
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=1000,
        candidates_token_count=2000,
        total_token_count=3000,
    )

    with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
        mock_model = MagicMock()
        mock_model_class.return_value = mock_model
        mock_model.generate_content_async = AsyncMock(return_value=mock_response)

        messages = [LLMMessage(role="user", content="Test")]
        response = await provider.generate(messages)

        # Gemini 1.5 Pro: $1.25/1M input, $7/1M output
        # Expected: (1000/1M * 1.25) + (2000/1M * 7) = 0.00125 + 0.014 = 0.01525
        assert abs(response.cost_estimate - 0.01525) < 0.0001


# ======================================================================================
# Factory Pattern Tests
# ======================================================================================


def test_factory_creates_anthropic_provider():
    """Test factory creates Anthropic provider when specified."""
    with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
        provider = get_llm_provider("anthropic")
        assert isinstance(provider, AnthropicProvider)
        assert provider.provider_name == "anthropic"
        assert provider.default_model == "claude-3-5-sonnet-20241022"


def test_factory_creates_google_provider():
    """Test factory creates Google provider when specified."""
    with patch.dict("os.environ", {"GOOGLE_API_KEY": "test-key"}):
        provider = get_llm_provider("google")
        assert isinstance(provider, GoogleProvider)
        assert provider.provider_name == "google"
        assert provider.default_model == "gemini-1.5-pro"


def test_factory_respects_env_default_model():
    """Test factory uses environment variable for default model."""
    with patch.dict("os.environ", {
        "ANTHROPIC_API_KEY": "test-key",
        "ANTHROPIC_DEFAULT_MODEL": "claude-3-opus-20240229"
    }):
        provider = get_llm_provider("anthropic")
        assert provider.default_model == "claude-3-opus-20240229"


def test_factory_raises_on_missing_api_key():
    """Test factory raises error when API key is missing."""
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(LLMProviderError) as exc_info:
            get_llm_provider("anthropic")
        
        assert "ANTHROPIC_API_KEY" in str(exc_info.value)
        assert exc_info.value.retryable is False


# ======================================================================================
# Message Format Conversion Tests
# ======================================================================================


def test_anthropic_message_conversion():
    """Test LLMMessage conversion to Anthropic format."""
    msg = LLMMessage(role="user", content="Hello world")
    
    anthropic_msg = msg.to_anthropic()
    
    assert anthropic_msg["role"] == "user"
    assert anthropic_msg["content"] == [{"type": "text", "text": "Hello world"}]


def test_anthropic_system_message_raises():
    """Test that system messages raise error for Anthropic (handled separately)."""
    msg = LLMMessage(role="system", content="System prompt")
    
    with pytest.raises(ValueError, match="System messages must be passed separately"):
        msg.to_anthropic()


# ======================================================================================
# Provider Comparison Tests
# ======================================================================================


@pytest.mark.asyncio
async def test_all_providers_return_consistent_format():
    """Test that all providers return consistent LLMResponse format."""
    providers_to_test = []
    
    # OpenAI
    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        from app.core.llm.openai_provider import OpenAIProvider
        openai_provider = OpenAIProvider(api_key="test-key")
        providers_to_test.append(("openai", openai_provider))
    
    # Anthropic
    anthropic_provider = AnthropicProvider(api_key="test-key")
    providers_to_test.append(("anthropic", anthropic_provider))
    
    # Google
    google_provider = GoogleProvider(api_key="test-key")
    providers_to_test.append(("google", google_provider))
    
    for provider_name, provider in providers_to_test:
        # Mock appropriate response for each provider
        if provider_name == "openai":
            mock_completion = MagicMock()
            mock_completion.choices = [MagicMock(message=MagicMock(content="Test"))]
            mock_completion.model = "gpt-4o"
            mock_completion.usage = MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
            
            with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock:
                mock.return_value = mock_completion
                response = await provider.generate([LLMMessage(role="user", content="Test")])
        
        elif provider_name == "anthropic":
            mock_response = MagicMock()
            mock_response.content = [MagicMock(text="Test")]
            mock_response.model = "claude-3-5-sonnet"
            mock_response.usage = MagicMock(input_tokens=10, output_tokens=5)
            
            with patch.object(provider.client.messages, "create", new_callable=AsyncMock) as mock:
                mock.return_value = mock_response
                response = await provider.generate([LLMMessage(role="user", content="Test")])
        
        else:  # google
            mock_response = MagicMock()
            mock_candidate = MagicMock()
            mock_content = MagicMock()
            mock_part = MagicMock()
            mock_part.text = "Test"
            mock_content.parts = [mock_part]
            mock_candidate.content = mock_content
            mock_response.candidates = [mock_candidate]
            mock_response.usage_metadata = MagicMock(
                prompt_token_count=10,
                candidates_token_count=5,
                total_token_count=15
            )
            
            with patch("app.core.llm.google_provider.genai.GenerativeModel") as mock_model_class:
                mock_model = MagicMock()
                mock_model_class.return_value = mock_model
                mock_model.generate_content_async = AsyncMock(return_value=mock_response)
                response = await provider.generate([LLMMessage(role="user", content="Test")])
        
        # All providers should return same fields
        assert isinstance(response, LLMResponse)
        assert hasattr(response, "content")
        assert hasattr(response, "model")
        assert hasattr(response, "prompt_tokens")
        assert hasattr(response, "completion_tokens")
        assert hasattr(response, "total_tokens")
        assert hasattr(response, "provider")
        assert hasattr(response, "cost_estimate")
        assert response.provider == provider_name
