# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Abstract base classes for LLM provider abstraction.

This module defines the provider-agnostic interface that all LLM integrations
must implement. The adapter pattern ensures:
- Consistent API across different providers (OpenAI, Anthropic, Google, etc.)
- Easy testing with mock providers
- Seamless provider switching without business logic changes
- Centralized prompt/response handling
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal


@dataclass
class LLMMessage:
    """
    Standardized message format for all LLM providers.

    Maps to provider-specific formats:
    - OpenAI: {"role": "user", "content": "..."}
    - Anthropic: {"role": "user", "content": [{"type": "text", "text": "..."}]}

    Attributes:
        role: Message author (system, user, assistant)
        content: Message text content
    """

    role: Literal["system", "user", "assistant"]
    content: str

    def to_openai(self) -> dict:
        """Convert to OpenAI Chat Completion format."""
        return {"role": self.role, "content": self.content}

    def to_anthropic(self) -> dict:
        """Convert to Anthropic Messages API format."""
        # Anthropic doesn't support system role in messages array
        # (must be passed as separate parameter)
        if self.role == "system":
            raise ValueError("System messages must be passed separately in Anthropic API")
        return {
            "role": self.role,
            "content": [{"type": "text", "text": self.content}]
        }


@dataclass
class LLMResponse:
    """
    Standardized response format from all LLM providers.

    Provides uniform interface regardless of provider:
    - Consistent field names
    - Normalized token counting
    - Provider metadata for debugging

    Attributes:
        content: Generated text from the LLM
        model: Model identifier (e.g., "gpt-4o-2024-05-13")
        prompt_tokens: Tokens consumed by input messages
        completion_tokens: Tokens generated in response
        total_tokens: prompt_tokens + completion_tokens
        provider: Provider name for logging/debugging
    """

    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    provider: str

    @property
    def cost_estimate(self) -> float:
        """
        Estimate API cost based on token usage.

        Uses rough pricing (accurate as of Jan 2025):
        - GPT-4o: $5/1M input tokens, $15/1M output tokens
        - Claude 3.5 Sonnet: $3/1M input, $15/1M output
        - Gemini 1.5 Pro: $1.25/1M input (<128k context), $7/1M output

        Returns:
            Estimated cost in USD
        """
        if "gpt-4o" in self.model.lower():
            input_cost = (self.prompt_tokens / 1_000_000) * 5.0
            output_cost = (self.completion_tokens / 1_000_000) * 15.0
            return input_cost + output_cost
        elif "claude-3-5-sonnet" in self.model.lower():
            input_cost = (self.prompt_tokens / 1_000_000) * 3.0
            output_cost = (self.completion_tokens / 1_000_000) * 15.0
            return input_cost + output_cost
        elif "gemini-1.5-pro" in self.model.lower():
            input_cost = (self.prompt_tokens / 1_000_000) * 1.25
            output_cost = (self.completion_tokens / 1_000_000) * 7.0
            return input_cost + output_cost
        else:
            # Unknown model, use GPT-4o pricing as default
            input_cost = (self.prompt_tokens / 1_000_000) * 5.0
            output_cost = (self.completion_tokens / 1_000_000) * 15.0
            return input_cost + output_cost


class BaseLLMProvider(ABC):
    """
    Abstract base class for all LLM provider implementations.

    Enforces consistent interface across providers:
    - All providers implement generate() method
    - Standardized message/response formats
    - Uniform error handling

    Subclasses:
        - OpenAIProvider: GPT-4o integration
        - AnthropicProvider: Claude integration (future)
        - GoogleProvider: Gemini integration (future)
    """

    def __init__(self, provider_name: str, api_key: str, default_model: str):
        """
        Initialize provider with credentials and configuration.

        Args:
            provider_name: Identifier for logging (e.g., "openai", "anthropic")
            api_key: Provider API key from environment variables
            default_model: Model identifier to use if not specified in generate()
        """
        self.provider_name = provider_name
        self.api_key = api_key
        self.default_model = default_model

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """
        Generate completion from the LLM.

        This is the core method that all providers must implement.
        Handles API calls, response parsing, and error translation.

        Args:
            messages: Conversation history (system, user, assistant messages)
            model: Override default model (optional)
            temperature: Sampling temperature (0.0-1.0)
                - 0.0: Deterministic (max probability tokens)
                - 0.5: Balanced creativity/consistency (APPROVED for drafting)
                - 0.2: High consistency (APPROVED for metadata)
                - 1.0: Maximum creativity
            max_tokens: Maximum completion length (provider-specific limits)

        Returns:
            LLMResponse with generated content and token usage

        Raises:
            LLMProviderError: API failures, authentication issues
            LLMRateLimitError: Rate limit exceeded
            LLMInsufficientDataError: Response contains [NEEDS_INPUT] signal
            LLMValidationError: Response format issues
        """
        pass

    def _detect_insufficient_data(self, content: str) -> bool:
        """
        Check if LLM response indicates insufficient source content.

        LLMs are instructed to return [NEEDS_INPUT] signal when they
        determine source material is inadequate for generation.

        Args:
            content: LLM response text

        Returns:
            True if [NEEDS_INPUT] signal detected
        """
        return "[NEEDS_INPUT]" in content
