# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Factory pattern for LLM provider instantiation.

Provides centralized provider creation with:
- Environment-based configuration
- Provider registry for extensibility
- Type-safe provider selection
- Multi-provider fallback support (NEW)

Usage:
    from app.core.llm import get_llm_provider

    # Get configured provider (reads from env vars)
    provider = get_llm_provider()

    # Or specify provider explicitly
    openai_provider = get_llm_provider("openai")

    # NEW: Get fallback-enabled wrapper with automatic provider switching
    from app.core.llm import get_llm_with_fallback
    response = await get_llm_with_fallback(messages, temperature=0.5)
"""

import os
import logging
from typing import Literal, TYPE_CHECKING

from .base import BaseLLMProvider, LLMMessage, LLMResponse
from .openai_provider import OpenAIProvider
from .anthropic_provider import AnthropicProvider
from .google_provider import GoogleProvider
from .exceptions import LLMProviderError

if TYPE_CHECKING:
    from app.services.llm_fallback_service import LLMFallbackService

logger = logging.getLogger(__name__)

# Type alias for supported providers
ProviderName = Literal["openai", "anthropic", "google"]


def get_llm_provider(
    provider_name: ProviderName | None = None,
) -> BaseLLMProvider:
    """
    Factory function to instantiate LLM providers.

    Creates provider instances with configuration from environment variables:
    - OPENAI_API_KEY: OpenAI API key
    - OPENAI_DEFAULT_MODEL: Model identifier (default: gpt-4o)
    - LLM_PROVIDER: Default provider to use (default: openai)

    Args:
        provider_name: Provider to instantiate ("openai", etc.)
                      If None, reads from LLM_PROVIDER env var

    Returns:
        Instantiated provider implementing BaseLLMProvider interface

    Raises:
        LLMProviderError: Invalid provider name or missing configuration

    Example:
        # Use default provider from environment
        provider = get_llm_provider()

        # Explicitly use OpenAI
        openai = get_llm_provider("openai")

        # Generate completion
        response = await provider.generate(messages, temperature=0.5)
    """
    # Determine which provider to use
    provider = provider_name or os.getenv("LLM_PROVIDER", "openai")

    logger.debug(f"Factory creating LLM provider: {provider}")

    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise LLMProviderError(
                message="OPENAI_API_KEY environment variable not set",
                provider="openai",
                retryable=False,
            )

        default_model = os.getenv(
            "OPENAI_DEFAULT_MODEL",
            "gpt-4o",  # GPT-4o latest alias ($2.50/$10 per MTok as of Feb 2026)
        )

        return OpenAIProvider(api_key=api_key, default_model=default_model)

    elif provider == "anthropic":
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise LLMProviderError(
                message="ANTHROPIC_API_KEY environment variable not set",
                provider="anthropic",
                retryable=False,
            )

        default_model = os.getenv(
            "ANTHROPIC_DEFAULT_MODEL",
            "claude-sonnet-4-6",  # Claude Sonnet 4.6 ($3/$15 per MTok as of Feb 2026)
        )

        return AnthropicProvider(api_key=api_key, default_model=default_model)

    elif provider == "google":
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise LLMProviderError(
                message="GOOGLE_API_KEY environment variable not set",
                provider="google",
                retryable=False,
            )

        default_model = os.getenv(
            "GOOGLE_DEFAULT_MODEL",
            "gemini-2.0-flash",  # Gemini 2.0 Flash ($0.10/$0.40 per MTok as of Feb 2026)
        )

        return GoogleProvider(api_key=api_key, default_model=default_model)

    else:
        raise LLMProviderError(
            message=f"Unknown provider: {provider}. Supported: openai, anthropic, google",
            provider=provider,
            retryable=False,
        )


def get_llm_with_fallback() -> 'LLMFallbackService':
    """
    Get LLM fallback service with automatic multi-provider switching.

    NEW: This is the recommended way to use LLM generation in production.
    Automatically falls back to alternative providers on failures.

    Returns:
        LLMFallbackService with configured fallback chain

    Raises:
        LLMProviderError: Configuration errors (missing API keys)

    Example:
        from app.core.llm import get_llm_with_fallback, LLMMessage

        # Automatic fallback on failures
        service = get_llm_with_fallback()
        response = await service.generate_with_fallback(
            messages=[
                LLMMessage(role="system", content="You are a writer."),
                LLMMessage(role="user", content="Write intro.")
            ],
            temperature=0.5,
        )

        # Check fallback stats
        stats = service.get_fallback_stats()
        print(f"Primary success rate: {stats['primary_success_rate']}")
    """
    # Import here to avoid circular dependency
    from app.services.llm_fallback_service import get_fallback_service
    from .config import get_llm_config

    # Load configuration
    config = get_llm_config()

    # Get fallback service with configured chain
    return get_fallback_service(fallback_chain=config.fallback_chain)
