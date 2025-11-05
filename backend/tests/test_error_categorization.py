# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for error categorization module.

Tests the categorize_error function with various error patterns:
- Retriable errors (429, 503, 504, timeout, network)
- Permanent errors (401, 403, 404, validation, quota exceeded)
- Unknown errors (default to permanent)
- Error code priority over message patterns

Run in Docker:
    docker-compose exec api pytest tests/test_error_categorization.py -v
"""
import pytest
from app.core.error_categorization import categorize_error


pytestmark = pytest.mark.unit


class TestErrorCategorization:
    """Test suite for error categorization logic."""

    # ========== RETRIABLE ERROR TESTS ==========

    def test_categorize_429_rate_limit(self):
        """Test 429 rate limit error is categorized as retriable."""
        result = categorize_error(
            error_message="Rate limit exceeded",
            error_code=429
        )
        assert result == "retriable"

    def test_categorize_503_service_unavailable(self):
        """Test 503 service unavailable is retriable."""
        result = categorize_error(
            error_message="Service temporarily unavailable",
            error_code=503
        )
        assert result == "retriable"

    def test_categorize_504_gateway_timeout(self):
        """Test 504 gateway timeout is retriable."""
        result = categorize_error(
            error_message="Gateway timeout",
            error_code=504
        )
        assert result == "retriable"

    def test_categorize_timeout_message(self):
        """Test timeout in error message is retriable."""
        result = categorize_error(
            error_message="Request timeout after 30 seconds",
            error_code=None
        )
        assert result == "retriable"

    def test_categorize_connection_reset(self):
        """Test connection reset is retriable."""
        result = categorize_error(
            error_message="Connection reset by peer",
            error_code=None
        )
        assert result == "retriable"

    def test_categorize_overloaded_message(self):
        """Test overloaded server message is retriable."""
        result = categorize_error(
            error_message="Server is overloaded, please try again",
            error_code=None
        )
        assert result == "retriable"

    def test_categorize_too_many_requests(self):
        """Test 'too many requests' message is retriable."""
        result = categorize_error(
            error_message="Too many requests, please slow down",
            error_code=None
        )
        assert result == "retriable"

    def test_categorize_rate_limit_message(self):
        """Test 'rate limit' in message is retriable."""
        result = categorize_error(
            error_message="You have hit the rate limit, wait 60 seconds",
            error_code=None
        )
        assert result == "retriable"

    # ========== PERMANENT ERROR TESTS ==========

    def test_categorize_401_unauthorized(self):
        """Test 401 unauthorized is permanent."""
        result = categorize_error(
            error_message="Unauthorized access",
            error_code=401
        )
        assert result == "permanent"

    def test_categorize_403_forbidden(self):
        """Test 403 forbidden is permanent."""
        result = categorize_error(
            error_message="Access forbidden",
            error_code=403
        )
        assert result == "permanent"

    def test_categorize_404_not_found(self):
        """Test 404 not found is permanent."""
        result = categorize_error(
            error_message="Resource not found",
            error_code=404
        )
        assert result == "permanent"

    def test_categorize_not_found_message(self):
        """Test 'not found' message is permanent."""
        result = categorize_error(
            error_message="Template not found in database",
            error_code=None
        )
        assert result == "permanent"

    def test_categorize_invalid_message(self):
        """Test 'invalid' message is permanent."""
        result = categorize_error(
            error_message="Invalid request parameters",
            error_code=None
        )
        assert result == "permanent"

    def test_categorize_quota_exceeded(self):
        """Test 'quota exceeded' is permanent."""
        result = categorize_error(
            error_message="Monthly quota exceeded for API",
            error_code=None
        )
        assert result == "permanent"

    def test_categorize_content_flagged(self):
        """Test content policy violation is permanent."""
        result = categorize_error(
            error_message="Content flagged by moderation system",
            error_code=None
        )
        assert result == "permanent"

    def test_categorize_policy_violation(self):
        """Test policy violation is permanent."""
        result = categorize_error(
            error_message="Request violates usage policy",
            error_code=None
        )
        assert result == "permanent"

    # ========== EDGE CASES ==========

    def test_categorize_unknown_error_defaults_permanent(self):
        """Test unknown errors default to permanent (safer)."""
        result = categorize_error(
            error_message="Some weird error occurred",
            error_code=None
        )
        assert result == "permanent"

    def test_categorize_error_code_priority(self):
        """Test error code takes priority over message patterns."""
        # Message says "timeout" (retriable) but code 403 (permanent)
        result = categorize_error(
            error_message="Connection timeout",
            error_code=403  # Forbidden - permanent
        )
        assert result == "permanent"

    def test_categorize_case_insensitive(self):
        """Test pattern matching is case-insensitive."""
        result_lower = categorize_error(
            error_message="rate limit exceeded",
            error_code=None
        )
        result_upper = categorize_error(
            error_message="RATE LIMIT EXCEEDED",
            error_code=None
        )
        result_mixed = categorize_error(
            error_message="Rate Limit Exceeded",
            error_code=None
        )
        assert result_lower == "retriable"
        assert result_upper == "retriable"
        assert result_mixed == "retriable"

    def test_categorize_error_type_parameter(self):
        """Test error_type parameter is logged (doesn't affect categorization)."""
        # error_type is for logging context, doesn't change categorization
        result = categorize_error(
            error_message="Connection timeout",
            error_code=None,
            error_type="TimeoutError"
        )
        assert result == "retriable"

    def test_categorize_empty_message(self):
        """Test empty error message defaults to permanent."""
        result = categorize_error(
            error_message="",
            error_code=None
        )
        assert result == "permanent"

    def test_categorize_none_message(self):
        """Test None error message defaults to permanent."""
        result = categorize_error(
            error_message=None,
            error_code=None
        )
        assert result == "permanent"

    # ========== REAL-WORLD ERROR EXAMPLES ==========

    def test_categorize_openai_rate_limit_example(self):
        """Test real OpenAI rate limit error."""
        result = categorize_error(
            error_message="Rate limit reached for gpt-4 in organization org-xyz on tokens per min (TPM): Limit 10000, Used 9800, Requested 300. Please try again in 6s.",
            error_code=429
        )
        assert result == "retriable"

    def test_categorize_network_error_example(self):
        """Test real network error."""
        result = categorize_error(
            error_message="HTTPSConnectionPool(host='api.openai.com', port=443): Max retries exceeded with url: /v1/chat/completions (Caused by ConnectTimeoutError)",
            error_code=None
        )
        assert result == "retriable"

    def test_categorize_validation_error_example(self):
        """Test real validation error."""
        result = categorize_error(
            error_message="Invalid request: 'messages[0].content' is required",
            error_code=400
        )
        assert result == "permanent"

    def test_categorize_insufficient_data_example(self):
        """Test LLMInsufficientDataError is permanent."""
        result = categorize_error(
            error_message="Source content is insufficient for this topic",
            error_code=None,
            error_type="LLMInsufficientDataError"
        )
        assert result == "permanent"
