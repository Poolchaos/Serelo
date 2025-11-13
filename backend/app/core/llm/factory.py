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

Usage:
    from app.core.llm import get_llm_provider

    # Get configured provider (reads from env vars)
    provider = get_llm_provider()

    # Or specify provider explicitly
    openai_provider = get_llm_provider("openai")
"""

import os
import logging
from typing import Literal

from .base import BaseLLMProvider
from .openai_provider import OpenAIProvider
from .anthropic_provider import AnthropicProvider
from .google_provider import GoogleProvider
from .exceptions import LLMProviderError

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
    - OPENAI_DEFAULT_MODEL: Model identifier (default: gpt-4o-2024-05-13)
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
            "gpt-4o-2024-05-13",  # Latest stable GPT-4o model as of Jan 2025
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
            "claude-3-5-sonnet-20241022",  # Latest Claude 3.5 Sonnet as of Jan 2025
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
            "gemini-1.5-pro",  # Latest Gemini 1.5 Pro as of Jan 2025
        )

        return GoogleProvider(api_key=api_key, default_model=default_model)

    else:
        raise LLMProviderError(
            message=f"Unknown provider: {provider}. Supported: openai, anthropic, google",
            provider=provider,
            retryable=False,
        )
