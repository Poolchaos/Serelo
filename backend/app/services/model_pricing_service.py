# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Modular Pricing Service for Multi-Provider LLM Cost Calculation.

This service provides centralized, accurate pricing calculations for:
1. OpenAI GPT models (GPT-4o, GPT-3.5-turbo, etc.)
2. Anthropic Claude models (Claude 3.5 Sonnet, etc.)
3. Google Gemini models (Gemini 1.5 Pro, etc.)

Supports:
- Token-based cost calculation (input + output tokens)
- Per-model pricing (different rates for each model)
- Cost comparison across providers
- Future extensibility for new models/providers

Usage:
    from app.services.model_pricing_service import pricing_service

    # Calculate cost for specific model
    cost = pricing_service.calculate_cost(
        provider="openai",
        model="gpt-4o",
        input_tokens=1000,
        output_tokens=500
    )

    # Compare costs across providers
    comparison = pricing_service.compare_costs(
        input_tokens=10000,
        output_tokens=2000
    )
    print(f"OpenAI: ${comparison['openai']:.4f}")
    print(f"Anthropic: ${comparison['anthropic']:.4f}")
    print(f"Google: ${comparison['google']:.4f}")
"""
import logging
from typing import Dict, Optional, Literal
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Type aliases for clarity
ProviderName = Literal["openai", "anthropic", "google"]
ModelName = str


@dataclass
class ModelPricing:
    """
    Pricing configuration for a specific LLM model.

    Attributes:
        provider: Provider name (openai, anthropic, google)
        model: Model identifier (e.g., "gpt-4o", "claude-3-5-sonnet")
        input_rate: Cost per million input tokens (USD)
        output_rate: Cost per million output tokens (USD)
        context_window: Maximum context window size (tokens)
    """
    provider: ProviderName
    model: ModelName
    input_rate: float  # USD per 1M tokens
    output_rate: float  # USD per 1M tokens
    context_window: int


@dataclass
class CostEstimate:
    """
    Detailed cost breakdown for a generation request.

    Attributes:
        provider: Provider name
        model: Model used
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        input_cost: Cost for input tokens (USD)
        output_cost: Cost for output tokens (USD)
        total_cost: Total cost (USD)
    """
    provider: ProviderName
    model: ModelName
    input_tokens: int
    output_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "provider": self.provider,
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "input_cost": round(self.input_cost, 6),
            "output_cost": round(self.output_cost, 6),
            "total_cost": round(self.total_cost, 6)
        }


class ModelPricingService:
    """
    Centralized service for LLM model pricing calculations.

    Maintains up-to-date pricing for all supported LLM providers
    and provides accurate cost estimation for generation requests.

    Pricing updated as of: January 2025
    """

    def __init__(self):
        """Initialize pricing service with current model rates."""
        self._pricing_database = self._load_pricing_database()

    def _load_pricing_database(self) -> Dict[str, ModelPricing]:
        """
        Load pricing database for all supported models.

        Pricing source: Official provider documentation (January 2025)
        - OpenAI: https://openai.com/pricing
        - Anthropic: https://www.anthropic.com/api
        - Google: https://ai.google.dev/pricing

        Returns:
            Dictionary mapping model identifiers to pricing configs
        """
        return {
            # OpenAI Models
            "gpt-4o": ModelPricing(
                provider="openai",
                model="gpt-4o",
                input_rate=2.50,   # $2.50 per 1M input tokens (updated Feb 2026)
                output_rate=10.0,  # $10 per 1M output tokens (updated Feb 2026)
                context_window=128000
            ),
            "gpt-4o-mini": ModelPricing(
                provider="openai",
                model="gpt-4o-mini",
                input_rate=0.15,   # $0.15 per 1M input tokens
                output_rate=0.60,  # $0.60 per 1M output tokens
                context_window=128000
            ),
            "gpt-4.1": ModelPricing(
                provider="openai",
                model="gpt-4.1",
                input_rate=2.0,    # $2 per 1M input tokens
                output_rate=8.0,   # $8 per 1M output tokens
                context_window=1047576
            ),
            "gpt-3.5-turbo": ModelPricing(
                provider="openai",
                model="gpt-3.5-turbo",
                input_rate=0.5,    # $0.50 per 1M input tokens
                output_rate=1.5,   # $1.50 per 1M output tokens
                context_window=16385
            ),

            # Anthropic Models
            "claude-sonnet-4-6": ModelPricing(
                provider="anthropic",
                model="claude-sonnet-4-6",
                input_rate=3.0,    # $3 per 1M input tokens
                output_rate=15.0,  # $15 per 1M output tokens
                context_window=200000
            ),
            "claude-3-5-sonnet": ModelPricing(
                provider="anthropic",
                model="claude-3-5-sonnet-20241022",
                input_rate=3.0,    # $3 per 1M input tokens (legacy, deprecated)
                output_rate=15.0,  # $15 per 1M output tokens
                context_window=200000
            ),
            "claude-3-opus": ModelPricing(
                provider="anthropic",
                model="claude-3-opus-20240229",
                input_rate=15.0,   # $15 per 1M input tokens
                output_rate=75.0,  # $75 per 1M output tokens
                context_window=200000
            ),
            "claude-3-haiku": ModelPricing(
                provider="anthropic",
                model="claude-3-haiku-20240307",
                input_rate=0.25,   # $0.25 per 1M input tokens
                output_rate=1.25,  # $1.25 per 1M output tokens
                context_window=200000
            ),

            # Google Models
            "gemini-2.0-flash": ModelPricing(
                provider="google",
                model="gemini-2.0-flash",
                input_rate=0.10,   # $0.10 per 1M input tokens (updated Feb 2026)
                output_rate=0.40,  # $0.40 per 1M output tokens (updated Feb 2026)
                context_window=1000000  # 1M tokens
            ),
            "gemini-1.5-pro": ModelPricing(
                provider="google",
                model="gemini-1.5-pro",
                input_rate=1.25,   # $1.25 per 1M input tokens (legacy, may be sunset)
                output_rate=7.0,   # $7 per 1M output tokens
                context_window=2000000  # 2M tokens
            ),
            "gemini-1.5-flash": ModelPricing(
                provider="google",
                model="gemini-1.5-flash",
                input_rate=0.075,  # $0.075 per 1M input tokens (<128k context)
                output_rate=0.30,  # $0.30 per 1M output tokens
                context_window=1000000  # 1M tokens
            ),
        }

    def get_model_pricing(self, model: str) -> Optional[ModelPricing]:
        """
        Get pricing configuration for a specific model.

        Args:
            model: Model identifier (e.g., "gpt-4o", "claude-3-5-sonnet")

        Returns:
            ModelPricing object or None if model not found
        """
        # Normalize model name (case-insensitive, handle version suffixes)
        normalized_model = model.lower()

        # Try exact match first
        if normalized_model in self._pricing_database:
            return self._pricing_database[normalized_model]

        # Try partial match (e.g., "gpt-4o-2024-05-13" matches "gpt-4o")
        for key, pricing in self._pricing_database.items():
            if key in normalized_model:
                return pricing

        logger.warning(f"No pricing data found for model: {model}")
        return None

    def calculate_cost(
        self,
        provider: ProviderName,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> CostEstimate:
        """
        Calculate cost for a generation request.

        Args:
            provider: Provider name (openai, anthropic, google)
            model: Model identifier
            input_tokens: Number of input tokens consumed
            output_tokens: Number of output tokens generated

        Returns:
            CostEstimate with detailed breakdown

        Example:
            cost = pricing_service.calculate_cost(
                provider="openai",
                model="gpt-4o",
                input_tokens=1000,
                output_tokens=500
            )
            print(f"Total cost: ${cost.total_cost:.4f}")
        """
        pricing = self.get_model_pricing(model)

        if not pricing:
            # Fallback: Use default rates for provider if model unknown
            logger.warning(f"Using default pricing for unknown model: {model}")
            pricing = self._get_default_pricing_for_provider(provider, model)

        # Calculate costs (rates are per 1M tokens)
        input_cost = (input_tokens / 1_000_000) * pricing.input_rate
        output_cost = (output_tokens / 1_000_000) * pricing.output_rate
        total_cost = input_cost + output_cost

        return CostEstimate(
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost
        )

    def _get_default_pricing_for_provider(
        self,
        provider: ProviderName,
        model: str
    ) -> ModelPricing:
        """
        Get default pricing for a provider when specific model is unknown.

        Uses the most common model for each provider as fallback.
        """
        defaults = {
            "openai": ModelPricing(
                provider="openai",
                model=model,
                input_rate=5.0,   # GPT-4o rates
                output_rate=15.0,
                context_window=128000
            ),
            "anthropic": ModelPricing(
                provider="anthropic",
                model=model,
                input_rate=3.0,   # Claude 3.5 Sonnet rates
                output_rate=15.0,
                context_window=200000
            ),
            "google": ModelPricing(
                provider="google",
                model=model,
                input_rate=1.25,  # Gemini 1.5 Pro rates
                output_rate=7.0,
                context_window=2000000
            ),
        }

        return defaults.get(provider, defaults["openai"])

    def compare_costs(
        self,
        input_tokens: int,
        output_tokens: int,
        models: Optional[list[str]] = None
    ) -> Dict[str, CostEstimate]:
        """
        Compare costs across multiple models.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            models: List of model identifiers to compare (None = all default models)

        Returns:
            Dictionary mapping model names to cost estimates

        Example:
            comparison = pricing_service.compare_costs(
                input_tokens=10000,
                output_tokens=2000
            )

            for model, cost in comparison.items():
                print(f"{model}: ${cost.total_cost:.4f}")
        """
        if models is None:
            # Default comparison: Main model from each provider
            models = ["gpt-4o", "claude-sonnet-4-6", "gemini-2.0-flash"]

        results = {}

        for model in models:
            pricing = self.get_model_pricing(model)
            if pricing:
                cost = self.calculate_cost(
                    provider=pricing.provider,
                    model=model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens
                )
                results[model] = cost

        return results

    def get_cheapest_option(
        self,
        input_tokens: int,
        output_tokens: int,
        providers: Optional[list[ProviderName]] = None
    ) -> CostEstimate:
        """
        Find the cheapest option for given token counts.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            providers: List of providers to consider (None = all)

        Returns:
            CostEstimate for cheapest option

        Example:
            cheapest = pricing_service.get_cheapest_option(
                input_tokens=10000,
                output_tokens=2000
            )
            print(f"Cheapest: {cheapest.model} (${cheapest.total_cost:.4f})")
        """
        if providers is None:
            providers = ["openai", "anthropic", "google"]

        # Get main model for each provider
        provider_models = {
            "openai": "gpt-4o",
            "anthropic": "claude-sonnet-4-6",
            "google": "gemini-2.0-flash"
        }

        models_to_compare = [
            provider_models[p] for p in providers if p in provider_models
        ]

        comparison = self.compare_costs(input_tokens, output_tokens, models_to_compare)

        # Find minimum cost
        cheapest = min(comparison.values(), key=lambda x: x.total_cost)

        return cheapest

    def estimate_monthly_cost(
        self,
        provider: ProviderName,
        model: str,
        requests_per_month: int,
        avg_input_tokens: int,
        avg_output_tokens: int
    ) -> float:
        """
        Estimate monthly cost for a given usage pattern.

        Args:
            provider: Provider name
            model: Model identifier
            requests_per_month: Expected monthly request volume
            avg_input_tokens: Average input tokens per request
            avg_output_tokens: Average output tokens per request

        Returns:
            Estimated monthly cost in USD

        Example:
            monthly_cost = pricing_service.estimate_monthly_cost(
                provider="openai",
                model="gpt-4o",
                requests_per_month=10000,
                avg_input_tokens=2000,
                avg_output_tokens=1000
            )
            print(f"Estimated monthly cost: ${monthly_cost:.2f}")
        """
        cost_per_request = self.calculate_cost(
            provider=provider,
            model=model,
            input_tokens=avg_input_tokens,
            output_tokens=avg_output_tokens
        )

        monthly_cost = cost_per_request.total_cost * requests_per_month

        logger.info(
            f"Monthly cost estimate: {provider}/{model} - "
            f"{requests_per_month} requests = ${monthly_cost:.2f}"
        )

        return monthly_cost

    def get_cost_per_1k_words(
        self,
        provider: ProviderName,
        model: str,
        words_per_request: int = 1000
    ) -> float:
        """
        Calculate approximate cost per 1000 words generated.

        Useful for user-facing pricing (most users think in words, not tokens).
        Assumes ~1.3 tokens per word (industry average).

        Args:
            provider: Provider name
            model: Model identifier
            words_per_request: Word count (default 1000)

        Returns:
            Cost per 1000 words in USD

        Example:
            cost_per_1k = pricing_service.get_cost_per_1k_words(
                provider="openai",
                model="gpt-4o"
            )
            print(f"Cost per 1000 words: ${cost_per_1k:.4f}")
        """
        # Rough estimate: 1.3 tokens per word (varies by model/language)
        tokens_per_word = 1.3

        output_tokens = int(words_per_request * tokens_per_word)
        input_tokens = int(output_tokens * 0.5)  # Assume 50% input overhead

        cost = self.calculate_cost(
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )

        # Normalize to exactly 1000 words
        cost_per_1k = cost.total_cost * (1000 / words_per_request)

        return cost_per_1k


# Global singleton instance
pricing_service = ModelPricingService()


# Convenience functions for backward compatibility
def calculate_openai_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost for OpenAI model (convenience function)."""
    estimate = pricing_service.calculate_cost("openai", model, input_tokens, output_tokens)
    return estimate.total_cost


def calculate_anthropic_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost for Anthropic model (convenience function)."""
    estimate = pricing_service.calculate_cost("anthropic", model, input_tokens, output_tokens)
    return estimate.total_cost


def calculate_google_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost for Google model (convenience function)."""
    estimate = pricing_service.calculate_cost("google", model, input_tokens, output_tokens)
    return estimate.total_cost
