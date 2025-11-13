# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Google Gemini provider implementation.

This module implements the BaseLLMProvider interface for Google's Gemini API.
Uses the official google-generativeai Python SDK with async support.

Key Features:
- Async client for concurrent request handling
- Automatic [NEEDS_INPUT] detection for insufficient source content
- Comprehensive error mapping (rate limits, API errors, validation issues)
- Token usage tracking for cost monitoring

Configuration (from environment variables):
- GOOGLE_API_KEY: API authentication key
- GOOGLE_DEFAULT_MODEL: Model identifier (default: gemini-1.5-pro)

Gemini 1.5 Pro Characteristics:
- Context window: 2M tokens (largest available)
- Output limit: 8k tokens
- Pricing: $1.25/1M input tokens (<128k), $7/1M output tokens
- Best for: Very long documents, multi-document analysis, RAG applications
"""

import logging
import google.generativeai as genai
from google.generativeai.types import GenerateContentResponse
from google.api_core import exceptions as google_exceptions

from .base import BaseLLMProvider, LLMMessage, LLMResponse
from .exceptions import (
    LLMProviderError,
    LLMRateLimitError,
    LLMInsufficientDataError,
    LLMValidationError,
)

logger = logging.getLogger(__name__)


class GoogleProvider(BaseLLMProvider):
    """
    Google Gemini 1.5 Pro provider implementation.

    Provides production-ready integration with Google's Gemini API:
    - Async I/O for non-blocking operations
    - Retry-friendly error handling
    - Token usage tracking
    - [NEEDS_INPUT] detection

    Example:
        provider = GoogleProvider(
            api_key=os.getenv("GOOGLE_API_KEY"),
            default_model="gemini-1.5-pro"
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
        default_model: str = "gemini-1.5-pro",
    ):
        """
        Initialize Google provider with API credentials.

        Args:
            api_key: Google API key (from GOOGLE_API_KEY env var)
            default_model: Model to use if not specified in generate()
        """
        super().__init__(
            provider_name="google",
            api_key=api_key,
            default_model=default_model,
        )

        # Configure the SDK with API key
        genai.configure(api_key=api_key)

        logger.info(
            f"Google provider initialized with model: {default_model}"
        )

    async def generate(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """
        Generate completion using Google Gemini API.

        Implements the BaseLLMProvider.generate() interface with Gemini-specific logic:
        - Converts system messages to prompt context
        - Converts conversation to Gemini chat format
        - Handles API errors and rate limits
        - Detects [NEEDS_INPUT] signal for insufficient content
        - Tracks token usage for cost monitoring

        Args:
            messages: Conversation history (system, user, assistant messages)
            model: Override default model (optional)
            temperature: Sampling temperature (0.0-1.0)
                - 0.5: APPROVED for outline/section drafting
                - 0.2: APPROVED for metadata generation
            max_tokens: Maximum completion length (optional)

        Returns:
            LLMResponse with generated content and token usage

        Raises:
            LLMProviderError: API failures, invalid API key, network issues
            LLMRateLimitError: Rate limit exceeded (retryable)
            LLMInsufficientDataError: Response contains [NEEDS_INPUT] signal
            LLMValidationError: Response missing required fields
        """
        model_to_use = model or self.default_model

        # Gemini handles system messages differently - prepend to first user message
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
                # Convert to Gemini format
                gemini_role = "user" if msg.role == "user" else "model"
                conversation_messages.append({
                    "role": gemini_role,
                    "parts": [msg.content]
                })

        # If we have system content, prepend it to the first user message
        if system_content and conversation_messages:
            if conversation_messages[0]["role"] == "user":
                conversation_messages[0]["parts"][0] = (
                    f"{system_content}\n\n{conversation_messages[0]['parts'][0]}"
                )

        logger.debug(
            f"Google generate request: model={model_to_use}, "
            f"temperature={temperature}, messages={len(conversation_messages)}"
        )

        try:
            # Create model instance
            model_instance = genai.GenerativeModel(model_to_use)

            # Configure generation parameters
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }

            # Gemini expects conversation as list of content parts
            # For single-turn, we can use generate_content
            # For multi-turn, we need to use start_chat
            if len(conversation_messages) == 1:
                # Single-turn generation
                response: GenerateContentResponse = await model_instance.generate_content_async(
                    conversation_messages[0]["parts"],
                    generation_config=generation_config,
                )
            else:
                # Multi-turn conversation
                chat = model_instance.start_chat(
                    history=conversation_messages[:-1]
                )
                response: GenerateContentResponse = await chat.send_message_async(
                    conversation_messages[-1]["parts"][0],
                    generation_config=generation_config,
                )

            # Extract response content
            if not response.candidates or len(response.candidates) == 0:
                raise LLMValidationError(
                    message="Google response missing candidates",
                    provider=self.provider_name,
                )

            candidate = response.candidates[0]
            if not candidate.content or not candidate.content.parts:
                raise LLMValidationError(
                    message="Google response missing content parts",
                    provider=self.provider_name,
                )

            content = candidate.content.parts[0].text
            if content is None or content == "":
                raise LLMValidationError(
                    message="Google response text content is empty",
                    provider=self.provider_name,
                )

            # Check for [NEEDS_INPUT] signal
            if self._detect_insufficient_data(content):
                logger.warning(
                    "[NEEDS_INPUT] signal detected in Google response. "
                    "Source content insufficient for generation."
                )
                raise LLMInsufficientDataError(provider=self.provider_name)

            # Extract token usage
            usage_metadata = response.usage_metadata
            if usage_metadata is None:
                raise LLMValidationError(
                    message="Google response missing usage metadata",
                    provider=self.provider_name,
                )

            llm_response = LLMResponse(
                content=content,
                model=model_to_use,
                prompt_tokens=usage_metadata.prompt_token_count,
                completion_tokens=usage_metadata.candidates_token_count,
                total_tokens=usage_metadata.total_token_count,
                provider=self.provider_name,
            )

            logger.info(
                f"Google generate success: {llm_response.total_tokens} tokens, "
                f"cost: ${llm_response.cost_estimate:.4f}"
            )

            return llm_response

        except (LLMValidationError, LLMInsufficientDataError):
            # Re-raise our own validation errors without wrapping
            raise

        except google_exceptions.ResourceExhausted as e:
            # Rate limit or quota exceeded
            logger.warning(f"Google rate limit/quota exceeded: {str(e)}")
            raise LLMRateLimitError(
                message="Google rate limit or quota exceeded. Please retry after delay.",
                provider=self.provider_name,
                retry_after=None,  # Google doesn't provide retry-after header
                original_exception=e,
            )

        except google_exceptions.GoogleAPIError as e:
            # Generic Google API errors
            error_msg = str(e).lower()

            # Connection/network errors are retriable
            if (
                "connection" in error_msg
                or "timeout" in error_msg
                or "network" in error_msg
                or "unavailable" in error_msg
            ):
                logger.warning(f"Google connection error (retriable): {str(e)}")
                raise LLMProviderError(
                    message=f"Google connection error: {str(e)}",
                    provider=self.provider_name,
                    original_exception=e,
                    retryable=True,  # Network issues are transient
                )

            # Auth/config errors are permanent
            logger.error(f"Google API error: {str(e)}")
            raise LLMProviderError(
                message=f"Google provider error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=False,  # Auth/config errors are not retryable
            )

        except Exception as e:
            # Unexpected errors (shouldn't happen, but catch for safety)
            logger.error(f"Unexpected error in Google provider: {str(e)}")
            raise LLMProviderError(
                message=f"Unexpected error: {str(e)}",
                provider=self.provider_name,
                original_exception=e,
                retryable=False,
            )
