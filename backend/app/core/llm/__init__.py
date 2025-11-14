# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
LLM Provider Abstraction Layer

This module provides a provider-agnostic interface for LLM integrations.
The adapter pattern allows seamless switching between providers (OpenAI, Anthropic, etc.)
without changing core business logic.

Components:
- BaseLLMProvider: Abstract base class defining the provider interface
- LLMMessage: Standardized message format for all providers
- LLMResponse: Standardized response format from all providers
- LLMError hierarchy: Comprehensive exception types for error handling
- Provider factory: get_llm_provider() for instantiation
- Multi-provider fallback: get_llm_with_fallback() for production reliability (NEW)

Usage:
    from app.core.llm import get_llm_provider, LLMMessage

    provider = get_llm_provider("openai")
    messages = [
        LLMMessage(role="system", content="You are a helpful assistant."),
        LLMMessage(role="user", content="Tell me a joke.")
    ]
    response = await provider.generate(messages, temperature=0.7)
    print(response.content)

NEW - Production-Ready Multi-Provider Fallback:
    from app.core.llm import get_llm_with_fallback, LLMMessage

    # Automatically tries OpenAI -> Anthropic -> Google on failures
    service = get_llm_with_fallback()
    response = await service.generate_with_fallback(
        messages=[LLMMessage(role="user", content="Generate content")],
        temperature=0.5
    )
"""

from .base import BaseLLMProvider, LLMMessage, LLMResponse
from .exceptions import (
    LLMError,
    LLMProviderError,
    LLMRateLimitError,
    LLMInsufficientDataError,
    LLMValidationError,
)
from .factory import get_llm_provider, get_llm_with_fallback
from .config import get_llm_config

__all__ = [
    "BaseLLMProvider",
    "LLMMessage",
    "LLMResponse",
    "LLMError",
    "LLMProviderError",
    "LLMRateLimitError",
    "LLMInsufficientDataError",
    "LLMValidationError",
    "get_llm_provider",
    "get_llm_with_fallback",
    "get_llm_config",
]
