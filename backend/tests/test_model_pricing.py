# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Unit tests for ModelPricingService.

Tests verify:
1. Accurate cost calculations for different models
2. Cost differences between providers (GPT-4 > Claude > Gemini)
3. Monthly cost estimation
4. Cost comparison across providers
5. Cheapest option selection

These tests ensure pricing accuracy for billing and cost optimization.

Run in Docker:
    docker-compose exec api pytest tests/test_model_pricing.py -v
"""
import pytest
from app.services.model_pricing_service import (
    pricing_service,
    ModelPricingService,
    calculate_openai_cost,
    calculate_anthropic_cost,
    calculate_google_cost
)


class TestModelPricingAccuracy:
    """Test suite for pricing calculation accuracy."""

    def test_gpt4o_pricing_correct(self):
        """
        Test: GPT-4o pricing matches official rates.

        Official rates (Jan 2025):
        - Input: $5 per 1M tokens
        - Output: $15 per 1M tokens
        """
        cost = pricing_service.calculate_cost(
            provider="openai",
            model="gpt-4o",
            input_tokens=1000,
            output_tokens=500
        )

        # Expected: (1000 / 1M * $5) + (500 / 1M * $15)
        expected_input_cost = 0.005   # $0.005
        expected_output_cost = 0.0075  # $0.0075
        expected_total = 0.0125        # $0.0125

        assert abs(cost.input_cost - expected_input_cost) < 0.0001
        assert abs(cost.output_cost - expected_output_cost) < 0.0001
        assert abs(cost.total_cost - expected_total) < 0.0001

    def test_claude_sonnet_pricing_correct(self):
        """
        Test: Claude 3.5 Sonnet pricing matches official rates.

        Official rates (Jan 2025):
        - Input: $3 per 1M tokens
        - Output: $15 per 1M tokens
        """
        cost = pricing_service.calculate_cost(
            provider="anthropic",
            model="claude-3-5-sonnet",
            input_tokens=1000,
            output_tokens=500
        )

        # Expected: (1000 / 1M * $3) + (500 / 1M * $15)
        expected_input_cost = 0.003    # $0.003
        expected_output_cost = 0.0075  # $0.0075
        expected_total = 0.0105        # $0.0105

        assert abs(cost.input_cost - expected_input_cost) < 0.0001
        assert abs(cost.output_cost - expected_output_cost) < 0.0001
        assert abs(cost.total_cost - expected_total) < 0.0001

    def test_gemini_pro_pricing_correct(self):
        """
        Test: Gemini 1.5 Pro pricing matches official rates.

        Official rates (Jan 2025):
        - Input: $1.25 per 1M tokens (<128k context)
        - Output: $7 per 1M tokens
        """
        cost = pricing_service.calculate_cost(
            provider="google",
            model="gemini-1.5-pro",
            input_tokens=1000,
            output_tokens=500
        )

        # Expected: (1000 / 1M * $1.25) + (500 / 1M * $7)
        expected_input_cost = 0.00125  # $0.00125
        expected_output_cost = 0.0035  # $0.0035
        expected_total = 0.00475       # $0.00475

        assert abs(cost.input_cost - expected_input_cost) < 0.0001
        assert abs(cost.output_cost - expected_output_cost) < 0.0001
        assert abs(cost.total_cost - expected_total) < 0.0001


class TestPricingComparisons:
    """Test cost comparisons across providers."""

    def test_gpt4_costs_more_than_claude(self):
        """
        Test: GPT-4o is more expensive than Claude 3.5 Sonnet.

        This validates our cost optimization logic (prefer Claude for cost savings).
        """
        input_tokens = 10000
        output_tokens = 2000

        gpt4_cost = pricing_service.calculate_cost(
            "openai", "gpt-4o", input_tokens, output_tokens
        )

        claude_cost = pricing_service.calculate_cost(
            "anthropic", "claude-3-5-sonnet", input_tokens, output_tokens
        )

        assert gpt4_cost.total_cost > claude_cost.total_cost

    def test_claude_costs_more_than_gemini(self):
        """
        Test: Claude 3.5 Sonnet is more expensive than Gemini 1.5 Pro.

        Validates: Gemini is cheapest option for cost optimization.
        """
        input_tokens = 10000
        output_tokens = 2000

        claude_cost = pricing_service.calculate_cost(
            "anthropic", "claude-3-5-sonnet", input_tokens, output_tokens
        )

        gemini_cost = pricing_service.calculate_cost(
            "google", "gemini-1.5-pro", input_tokens, output_tokens
        )

        assert claude_cost.total_cost > gemini_cost.total_cost

    def test_cost_order_gpt4_claude_gemini(self):
        """
        Test: Cost order is GPT-4o > Claude > Gemini.

        This is the foundation for our cost optimization strategy.
        """
        input_tokens = 10000
        output_tokens = 2000

        comparison = pricing_service.compare_costs(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            models=["gpt-4o", "claude-3-5-sonnet", "gemini-1.5-pro"]
        )

        gpt4_cost = comparison["gpt-4o"].total_cost
        claude_cost = comparison["claude-3-5-sonnet"].total_cost
        gemini_cost = comparison["gemini-1.5-pro"].total_cost

        assert gemini_cost < claude_cost < gpt4_cost


class TestCheapestOptionSelection:
    """Test automatic selection of cheapest provider."""

    def test_cheapest_option_is_gemini(self):
        """
        Test: Cheapest option for standard request is Gemini.
        """
        cheapest = pricing_service.get_cheapest_option(
            input_tokens=10000,
            output_tokens=2000
        )

        assert cheapest.provider == "google"
        assert "gemini" in cheapest.model.lower()

    def test_cheapest_respects_provider_filter(self):
        """
        Test: Cheapest option respects provider filtering.

        If Gemini excluded, should return Claude.
        """
        cheapest = pricing_service.get_cheapest_option(
            input_tokens=10000,
            output_tokens=2000,
            providers=["openai", "anthropic"]  # Exclude Google
        )

        assert cheapest.provider in ["openai", "anthropic"]
        # Should be Claude (cheaper than GPT-4o)
        assert cheapest.provider == "anthropic"


class TestMonthlyCostEstimation:
    """Test monthly cost projection features."""

    def test_monthly_cost_calculation_gpt4(self):
        """
        Test: Monthly cost estimation for GPT-4o.

        Scenario: 10,000 requests/month, 2000 input + 1000 output tokens avg
        """
        monthly_cost = pricing_service.estimate_monthly_cost(
            provider="openai",
            model="gpt-4o",
            requests_per_month=10000,
            avg_input_tokens=2000,
            avg_output_tokens=1000
        )

        # Expected: Single request = (2000/1M * $5) + (1000/1M * $15) = $0.025
        # Monthly = $0.025 * 10,000 = $250
        expected_monthly = 250.0

        assert abs(monthly_cost - expected_monthly) < 1.0  # Within $1

    def test_monthly_cost_gemini_much_cheaper(self):
        """
        Test: Gemini monthly costs significantly lower than GPT-4o.

        Validates cost savings from using Gemini.
        """
        gpt4_monthly = pricing_service.estimate_monthly_cost(
            "openai", "gpt-4o", 10000, 2000, 1000
        )

        gemini_monthly = pricing_service.estimate_monthly_cost(
            "google", "gemini-1.5-pro", 10000, 2000, 1000
        )

        savings = gpt4_monthly - gemini_monthly
        savings_percent = (savings / gpt4_monthly) * 100

        # Gemini should be at least 60% cheaper
        assert savings_percent > 60


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_zero_tokens_zero_cost(self):
        """
        Test: Zero tokens results in zero cost.
        """
        cost = pricing_service.calculate_cost(
            "openai", "gpt-4o", 0, 0
        )

        assert cost.total_cost == 0.0
        assert cost.input_cost == 0.0
        assert cost.output_cost == 0.0

    def test_large_token_counts_handled(self):
        """
        Test: Large token counts (100k+ tokens) calculated accurately.

        Tests large document generation scenarios.
        """
        cost = pricing_service.calculate_cost(
            "google",
            "gemini-1.5-pro",
            input_tokens=100000,
            output_tokens=50000
        )

        # Expected: (100k/1M * $1.25) + (50k/1M * $7)
        expected = 0.125 + 0.35  # $0.475

        assert abs(cost.total_cost - expected) < 0.001

    def test_unknown_model_uses_provider_default(self):
        """
        Test: Unknown model falls back to provider default rates.
        """
        cost = pricing_service.calculate_cost(
            "openai",
            "gpt-unknown-model",
            input_tokens=1000,
            output_tokens=500
        )

        # Should use GPT-4o default rates
        assert cost.total_cost > 0  # Calculated something
        # Should be close to GPT-4o cost
        assert abs(cost.total_cost - 0.0125) < 0.001


class TestCostEstimateOutput:
    """Test CostEstimate object formatting."""

    def test_cost_estimate_to_dict(self):
        """
        Test: CostEstimate converts to dict for JSON serialization.
        """
        cost = pricing_service.calculate_cost(
            "openai", "gpt-4o", 1000, 500
        )

        result = cost.to_dict()

        assert isinstance(result, dict)
        assert "provider" in result
        assert "model" in result
        assert "total_cost" in result
        assert result["provider"] == "openai"
        assert result["model"] == "gpt-4o"


class TestWordBasedPricing:
    """Test word-based pricing (user-friendly metric)."""

    def test_cost_per_1k_words_gpt4(self):
        """
        Test: Calculate approximate cost per 1000 words for GPT-4o.

        This is what users see in pricing pages.
        """
        cost_per_1k = pricing_service.get_cost_per_1k_words(
            provider="openai",
            model="gpt-4o"
        )

        # Should be in reasonable range ($0.01 - $0.05 per 1k words)
        assert 0.01 < cost_per_1k < 0.05

    def test_gemini_cost_per_1k_words_cheaper(self):
        """
        Test: Gemini cost per 1000 words is significantly cheaper.
        """
        gpt4_per_1k = pricing_service.get_cost_per_1k_words("openai", "gpt-4o")
        gemini_per_1k = pricing_service.get_cost_per_1k_words("google", "gemini-1.5-pro")

        assert gemini_per_1k < gpt4_per_1k * 0.5  # At least 50% cheaper


class TestConvenienceFunctions:
    """Test backward-compatible convenience functions."""

    def test_calculate_openai_cost_convenience(self):
        """
        Test: calculate_openai_cost() convenience function.
        """
        cost = calculate_openai_cost("gpt-4o", 1000, 500)

        assert isinstance(cost, float)
        assert cost > 0
        assert abs(cost - 0.0125) < 0.001

    def test_calculate_anthropic_cost_convenience(self):
        """
        Test: calculate_anthropic_cost() convenience function.
        """
        cost = calculate_anthropic_cost("claude-3-5-sonnet", 1000, 500)

        assert isinstance(cost, float)
        assert cost > 0
        assert abs(cost - 0.0105) < 0.001

    def test_calculate_google_cost_convenience(self):
        """
        Test: calculate_google_cost() convenience function.
        """
        cost = calculate_google_cost("gemini-1.5-pro", 1000, 500)

        assert isinstance(cost, float)
        assert cost > 0
        assert abs(cost - 0.00475) < 0.001


class TestPricingServiceSingleton:
    """Test singleton instance behavior."""

    def test_pricing_service_is_singleton(self):
        """
        Test: pricing_service is a singleton (same instance across imports).
        """
        from app.services.model_pricing_service import pricing_service as ps1
        from app.services.model_pricing_service import pricing_service as ps2

        assert ps1 is ps2

    def test_can_create_new_instances(self):
        """
        Test: Can create new ModelPricingService instances for testing.
        """
        service1 = ModelPricingService()
        service2 = ModelPricingService()

        # Should be different instances
        assert service1 is not service2

        # But should have same pricing data
        cost1 = service1.calculate_cost("openai", "gpt-4o", 1000, 500)
        cost2 = service2.calculate_cost("openai", "gpt-4o", 1000, 500)

        assert cost1.total_cost == cost2.total_cost


class TestModelVersionHandling:
    """Test handling of model version suffixes."""

    def test_versioned_model_name_matched(self):
        """
        Test: Model with version suffix (e.g., "gpt-4o-2024-05-13") matches base pricing.
        """
        cost = pricing_service.calculate_cost(
            "openai",
            "gpt-4o-2024-05-13",  # Version suffix
            input_tokens=1000,
            output_tokens=500
        )

        # Should match base "gpt-4o" pricing
        assert abs(cost.total_cost - 0.0125) < 0.001

    def test_case_insensitive_model_names(self):
        """
        Test: Model names are case-insensitive.
        """
        cost1 = pricing_service.calculate_cost("openai", "GPT-4O", 1000, 500)
        cost2 = pricing_service.calculate_cost("openai", "gpt-4o", 1000, 500)

        assert cost1.total_cost == cost2.total_cost
