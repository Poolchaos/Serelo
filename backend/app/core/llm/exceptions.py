# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
LLM-specific exception hierarchy for comprehensive error handling.

These exceptions enable granular error handling throughout the generation pipeline:
- Retry logic for transient failures (rate limits, timeouts)
- User-friendly error messages for insufficient data scenarios
- Detailed logging for debugging provider integration issues
"""


class LLMError(Exception):
    """
    Base exception for all LLM-related errors.

    Provides structured error information including:
    - Provider context (OpenAI, Anthropic, etc.)
    - Original exception details
    - Retry eligibility flag
    """

    def __init__(
        self,
        message: str,
        provider: str | None = None,
        original_exception: Exception | None = None,
        retryable: bool = False,
    ):
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.original_exception = original_exception
        self.retryable = retryable

    def __str__(self):
        parts = [self.message]
        if self.provider:
            parts.append(f"[Provider: {self.provider}]")
        if self.original_exception:
            parts.append(f"[Original: {str(self.original_exception)}]")
        return " ".join(parts)


class LLMProviderError(LLMError):
    """
    Provider-specific errors (API failures, authentication issues).

    Indicates issues with the external LLM service:
    - Invalid API keys
    - Network connectivity problems
    - Provider service outages
    - Invalid model names

    These errors are typically retryable after a delay.
    """

    def __init__(
        self,
        message: str,
        provider: str,
        original_exception: Exception | None = None,
        retryable: bool = True,
    ):
        super().__init__(
            message=message,
            provider=provider,
            original_exception=original_exception,
            retryable=retryable,
        )


class LLMRateLimitError(LLMError):
    """
    Rate limit exceeded errors from LLM providers.

    Raised when API rate limits are hit:
    - Requests per minute (RPM) limit
    - Tokens per minute (TPM) limit
    - Concurrent request limits

    Always retryable with exponential backoff.
    """

    def __init__(
        self,
        message: str,
        provider: str,
        retry_after: int | None = None,
        original_exception: Exception | None = None,
    ):
        super().__init__(
            message=message,
            provider=provider,
            original_exception=original_exception,
            retryable=True,
        )
        self.retry_after = retry_after


class LLMInsufficientDataError(LLMError):
    """
    Raised when LLM determines source content is insufficient for generation.

    Detected when LLM response contains [NEEDS_INPUT] signal, indicating:
    - Not enough source content to draft meaningful sections
    - Sources don't contain relevant information for the topic
    - Sources are too short or lack depth

    This error is NOT retryable (user must add more sources).
    """

    def __init__(
        self,
        message: str = "Insufficient source content to generate post. Please add more sources or choose a different topic.",
        provider: str | None = None,
    ):
        super().__init__(
            message=message,
            provider=provider,
            original_exception=None,
            retryable=False,
        )


class LLMValidationError(LLMError):
    """
    Response validation errors (malformed JSON, missing required fields).

    Raised when LLM response doesn't match expected format:
    - Invalid JSON structure (outline, metadata)
    - Missing required fields (headings, H1, H2s)
    - Type errors in parsed data
    - Character limit violations

    May be retryable if prompt adjustments can fix the issue.
    """

    def __init__(
        self,
        message: str,
        provider: str | None = None,
        validation_details: dict | None = None,
        retryable: bool = True,
    ):
        super().__init__(
            message=message,
            provider=provider,
            original_exception=None,
            retryable=retryable,
        )
        self.validation_details = validation_details or {}
