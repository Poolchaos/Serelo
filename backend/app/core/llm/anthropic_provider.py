# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Anthropic Claude provider implementation.

This module implements the BaseLLMProvider interface for Anthropic's Messages API.
Uses the official anthropic Python SDK with async support for non-blocking Celery tasks.

Key Features:
- AsyncAnthropic client for concurrent request handling
- Automatic [NEEDS_INPUT] detection for insufficient source content
- Comprehensive error mapping (rate limits, API errors, validation issues)
- Token usage tracking for cost monitoring

Configuration (from environment variables):
- ANTHROPIC_API_KEY: API authentication key
- ANTHROPIC_DEFAULT_MODEL: Model identifier (default: claude-sonnet-4-6)

Claude Sonnet 4.6 Characteristics:
- Context window: 200k tokens (1M with beta header)
- Output limit: 64k tokens
- Pricing: $3/1M input tokens, $15/1M output tokens
- Best for: Long-form content, nuanced writing, complex analysis, coding
"""

import logging
from anthropic import AsyncAnthropic, APIError, RateLimitError, APIStatusError

from .base import BaseLLMProvider, LLMMessage, LLMResponse
from .exceptions import (
    LLMProviderError,
    LLMRateLimitError,
    LLMInsufficientDataError,
    LLMValidationError,
)

logger = logging.getLogger(__name__)


class AnthropicProvider(BaseLLMProvider):
    """
    Anthropic Claude Sonnet 4.6 provider implementation.

    Provides production-ready integration with Anthropic's Messages API:
    - Async I/O for non-blocking operations
    - Retry-friendly error handling
    - Token usage tracking
    - [NEEDS_INPUT] detection

    Example:
        provider = AnthropicProvider(
            api_key=os.getenv("ANTHROPIC_API_KEY"),
            default_model="claude-sonnet-4-6"
        )

        messages = [
            LLMMessage(role="system", content="You are a technical writer."),
            LLMMessage(role="user", content="Write an intro about Python.")
        ]

        response = await provider.generate(
            messages,
            temperature=0.5,  # APPROVED: balanced creativity for drafting
        )

        print(f"Generated {response.total_tokens} tokens")
        print(f"Cost: ${response.cost_estimate:.4f}")
    """

    def __init__(
        self,
        api_key: str,
        default_model: str = "claude-sonnet-4-6",
    ):
        """
        Initialize Anthropic provider with API credentials.

        Args:
            api_key: Anthropic API key (from ANTHROPIC_API_KEY env var)
            default_model: Model to use if not specified in generate()
        """
        super().__init__(
            provider_name="anthropic",
            api_key=api_key,
            default_model=default_model,
        )
        self.client = AsyncAnthropic(
            api_key=api_key,
            timeout=60.0,  # 60-second timeout for all requests
            max_retries=2,  # Allow 2 retries for transient connection errors
        )
        logger.info(
            f"Anthropic provider initialized with model: {default_model}, "
            f"timeout: 60s, max_retries: 2"
        )

    async def generate(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """
        Generate completion using Anthropic Messages API.

        Implements the BaseLLMProvider.generate() interface with Anthropic-specific logic:
        - Separates system messages from conversation messages
        - Converts LLMMessage objects to Anthropic format
        - Handles API errors and rate limits
        - Detects [NEEDS_INPUT] signal for insufficient content
        - Tracks token usage for cost monitoring

        Args:
            messages: Conversation history (system, user, assistant messages)
            model: Override default model (optional)
            temperature: Sampling temperature (0.0-1.0)
                - 0.5: APPROVED for outline/section drafting
                - 0.2: APPROVED for metadata generation
            max_tokens: Maximum completion length (default: 4096)

        Returns:
            LLMResponse with generated content and token usage

        Raises:
            LLMProviderError: API failures, invalid API key, network issues
            LLMRateLimitError: Rate limit exceeded (retryable)
            LLMInsufficientDataError: Response contains [NEEDS_INPUT] signal
            LLMValidationError: Response missing required fields
        """
        model_to_use = model or self.default_model
        max_tokens_to_use = max_tokens or 4096  # Anthropic requires max_tokens

        # Anthropic API requires system messages to be separate from conversation
        system_content = None
        conversation_messages = []

        for msg in messages:
            if msg.role == "system":
                # Concatenate multiple system messages
                if system_content is None:
                    system_content = msg.content
                else:
                    system_content += "\n\n" + msg.content
            else:
                # Convert user/assistant messages to Anthropic format
                conversation_messages.append(msg.to_anthropic())

        logger.debug(
            f"Anthropic generate request: model={model_to_use}, "
            f"temperature={temperature}, messages={len(conversation_messages)}, "
            f"system={bool(system_content)}"
        )

        try:
            # Make async API call
            # Anthropic Messages API returns a Message object
            response = await self.client.messages.create(
                model=model_to_use,
                max_tokens=max_tokens_to_use,
                temperature=temperature,
                system=system_content if system_content else None,
                messages=conversation_messages,
            )

            # Extract response content
            if not response.content or len(response.content) == 0:
                raise LLMValidationError(
                    message="Anthropic response missing content blocks",
                    provider=self.provider_name,
                )

            # Claude returns content as list of content blocks
            # For text generation, we expect a single text block
            content_block = response.content[0]
            if not hasattr(content_block, "text"):
                raise LLMValidationError(
                    message="Anthropic response content block is not text type",
                    provider=self.provider_name,
                )

            content = content_block.text
            if content is None or content == "":
                raise LLMValidationError(
                    message="Anthropic response text content is empty",
                    provider=self.provider_name,
                )

            # Check for [NEEDS_INPUT] signal
            if self._detect_insufficient_data(content):
                logger.warning(
                    "[NEEDS_INPUT] signal detected in Anthropic response. "
                    "Source content insufficient for generation."
                )
                raise LLMInsufficientDataError(provider=self.provider_name)

            # Extract token usage
            usage = response.usage
            if usage is None:
                raise LLMValidationError(
                    message="Anthropic response missing usage data",
                    provider=self.provider_name,
                )

            llm_response = LLMResponse(
                content=content,
                model=response.model,
                prompt_tokens=usage.input_tokens,
                completion_tokens=usage.output_tokens,
                total_tokens=usage.input_tokens + usage.output_tokens,
                provider=self.provider_name,
            )

            logger.info(
                f"Anthropic generate success: {llm_response.total_tokens} tokens, "
                f"cost: ${llm_response.cost_estimate:.4f}"
            )

            return llm_response

        except (LLMValidationError, LLMInsufficientDataError):
            # Re-raise our own validation errors without wrapping
            raise

        except RateLimitError as e:
            # Rate limit exceeded - always retryable with backoff
            logger.warning(f"Anthropic rate limit exceeded: {str(e)}")

            # Anthropic provides retry-after in some cases
            retry_after = None
            if hasattr(e, "response") and e.response:
                retry_after = e.response.headers.get("retry-after")

            raise LLMRateLimitError(
                message="Anthropic rate limit exceeded. Please retry after delay.",
                provider=self.provider_name,
                retry_after=int(retry_after) if retry_after else None,
                original_exception=e,
            )

        except APIStatusError as e:
            # HTTP status errors (4xx, 5xx)
            status_code = e.status_code if hasattr(e, "status_code") else None

            # 4xx errors (except 429) are typically not retryable
            # 5xx errors are typically retryable
            retryable = status_code >= 500 if status_code else False

            logger.error(
                f"Anthropic API status error {status_code}: {str(e)}"
            )
            raise LLMProviderError(
                message=f"Anthropic API error ({status_code}): {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=retryable,
            )

        except APIError as e:
            # Generic Anthropic API errors
            error_msg = str(e).lower()

            # Connection/network errors are retriable
            if (
                "connection" in error_msg
                or "timeout" in error_msg
                or "network" in error_msg
            ):
                logger.warning(f"Anthropic connection error (retriable): {str(e)}")
                raise LLMProviderError(
                    message=f"Anthropic connection error: {str(e)}",
                    provider=self.provider_name,
                    original_exception=e,
                    retryable=True,  # Network issues are transient
                )

            # Auth/config errors are permanent
            logger.error(f"Anthropic API error: {str(e)}")
            raise LLMProviderError(
                message=f"Anthropic provider error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=False,  # Auth/config errors are not retryable
            )

        except Exception as e:
            # Unexpected errors (shouldn't happen, but catch for safety)
            logger.error(f"Unexpected error in Anthropic provider: {str(e)}")
            raise LLMProviderError(
                message=f"Unexpected error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=False,
            )
