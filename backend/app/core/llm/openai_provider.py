# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
OpenAI provider implementation using GPT-4o.

This module implements the BaseLLMProvider interface for OpenAI's Chat Completions API.
Uses the official openai Python SDK with async support for non-blocking Celery tasks.

Key Features:
- AsyncOpenAI client for concurrent request handling
- Automatic [NEEDS_INPUT] detection for insufficient source content
- Comprehensive error mapping (rate limits, API errors, validation issues)
- Token usage tracking for cost monitoring

Configuration (from environment variables):
- OPENAI_API_KEY: API authentication key
- OPENAI_DEFAULT_MODEL: Model identifier (default: gpt-4o-2024-05-13)
"""

import logging
from openai import AsyncOpenAI, OpenAIError, RateLimitError, APIError
from openai.types.chat import ChatCompletion

from .base import BaseLLMProvider, LLMMessage, LLMResponse
from .exceptions import (
    LLMProviderError,
    LLMRateLimitError,
    LLMInsufficientDataError,
    LLMValidationError,
)

logger = logging.getLogger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI GPT-4o provider implementation.

    Provides production-ready integration with OpenAI's Chat Completions API:
    - Async I/O for non-blocking operations
    - Retry-friendly error handling
    - Token usage tracking
    - [NEEDS_INPUT] detection

    Example:
        provider = OpenAIProvider(
            api_key=os.getenv("OPENAI_API_KEY"),
            default_model="gpt-4o-2024-05-13"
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

    def __init__(self, api_key: str, default_model: str = "gpt-4o-2024-05-13"):
        """
        Initialize OpenAI provider with API credentials.

        Args:
            api_key: OpenAI API key (from OPENAI_API_KEY env var)
            default_model: Model to use if not specified in generate()
        """
        super().__init__(
            provider_name="openai",
            api_key=api_key,
            default_model=default_model,
        )
        self.client = AsyncOpenAI(
            api_key=api_key,
            timeout=60.0,  # 60-second timeout for all requests (increased for bulk operations)
            max_retries=2,  # Allow 2 retries for transient connection errors
        )
        logger.info(
            f"OpenAI provider initialized with model: {default_model}, timeout: 60s, max_retries: 2"
        )

    async def generate(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """
        Generate completion using OpenAI Chat Completions API.

        Implements the BaseLLMProvider.generate() interface with OpenAI-specific logic:
        - Converts LLMMessage objects to OpenAI format
        - Handles API errors and rate limits
        - Detects [NEEDS_INPUT] signal for insufficient content
        - Tracks token usage for cost monitoring

        Args:
            messages: Conversation history (system, user, assistant messages)
            model: Override default model (optional)
            temperature: Sampling temperature (0.0-1.0)
                - 0.5: APPROVED for outline/section drafting
                - 0.2: APPROVED for metadata generation
            max_tokens: Maximum completion length (optional, defaults to model limit)

        Returns:
            LLMResponse with generated content and token usage

        Raises:
            LLMProviderError: API failures, invalid API key, network issues
            LLMRateLimitError: Rate limit exceeded (retryable)
            LLMInsufficientDataError: Response contains [NEEDS_INPUT] signal
            LLMValidationError: Response missing required fields
        """
        model_to_use = model or self.default_model

        # Convert messages to OpenAI format
        openai_messages = [msg.to_openai() for msg in messages]

        logger.debug(
            f"OpenAI generate request: model={model_to_use}, "
            f"temperature={temperature}, messages={len(messages)}"
        )

        try:
            # Make async API call
            completion: ChatCompletion = await self.client.chat.completions.create(
                model=model_to_use,
                messages=openai_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            # Extract response content
            if not completion.choices or len(completion.choices) == 0:
                raise LLMValidationError(
                    message="OpenAI response missing choices array",
                    provider=self.provider_name,
                )

            content = completion.choices[0].message.content
            if content is None:
                raise LLMValidationError(
                    message="OpenAI response content is None",
                    provider=self.provider_name,
                )

            # Check for [NEEDS_INPUT] signal
            if self._detect_insufficient_data(content):
                logger.warning(
                    "[NEEDS_INPUT] signal detected in OpenAI response. "
                    "Source content insufficient for generation."
                )
                raise LLMInsufficientDataError(provider=self.provider_name)

            # Extract token usage
            usage = completion.usage
            if usage is None:
                raise LLMValidationError(
                    message="OpenAI response missing usage data",
                    provider=self.provider_name,
                )

            response = LLMResponse(
                content=content,
                model=completion.model,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
                provider=self.provider_name,
            )

            logger.info(
                f"OpenAI generate success: {response.total_tokens} tokens, "
                f"cost: ${response.cost_estimate:.4f}"
            )

            return response

        except (LLMValidationError, LLMInsufficientDataError):
            # Re-raise our own validation errors without wrapping
            raise

        except RateLimitError as e:
            # Rate limit exceeded - always retryable with backoff
            logger.warning(f"OpenAI rate limit exceeded: {str(e)}")
            raise LLMRateLimitError(
                message="OpenAI rate limit exceeded. Please retry after delay.",
                provider=self.provider_name,
                retry_after=None,  # OpenAI doesn't provide retry-after header
                original_exception=e,
            )

        except APIError as e:
            # Provider-specific API errors (500, 503, etc.)
            logger.error(f"OpenAI API error: {str(e)}")
            raise LLMProviderError(
                message=f"OpenAI API error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=True,  # Transient API errors are retryable
            )

        except OpenAIError as e:
            # Generic OpenAI errors - need to distinguish connection errors from auth errors
            error_msg = str(e).lower()

            # Connection/network errors are retriable
            if "connection" in error_msg or "timeout" in error_msg or "network" in error_msg:
                logger.warning(f"OpenAI connection error (retriable): {str(e)}")
                raise LLMProviderError(
                    message=f"OpenAI connection error: {str(e)}",
                    provider=self.provider_name,
                    original_exception=e,
                    retryable=True,  # Network issues are transient
                )

            # Auth/config errors are permanent
            logger.error(f"OpenAI error: {str(e)}")
            raise LLMProviderError(
                message=f"OpenAI provider error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=False,  # Auth/config errors are not retryable
            )

        except Exception as e:
            # Unexpected errors (shouldn't happen, but catch for safety)
            logger.error(f"Unexpected error in OpenAI provider: {str(e)}")
            raise LLMProviderError(
                message=f"Unexpected error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=False,
            )
