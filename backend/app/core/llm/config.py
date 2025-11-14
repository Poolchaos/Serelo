# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Multi-provider LLM configuration management.

Provides environment-based configuration for intelligent provider selection:
- Fallback chain configuration (LLM_PROVIDER_FALLBACK_CHAIN)
- Cost optimization thresholds
- Use-case to provider mapping
- Model overrides per provider

Environment Variables:
    LLM_PROVIDER_FALLBACK_CHAIN: Comma-separated provider names
        Example: "openai,anthropic,google"
        Default: "openai,anthropic,google"

    LLM_COST_OPTIMIZATION_MODE: Enable cost-aware provider selection
        Options: "disabled", "balanced", "aggressive"
        Default: "balanced"

    LLM_USE_GEMINI_FOR_LONG_CONTEXT: Auto-select Gemini for >50k token inputs
        Options: "true", "false"
        Default: "true" (75% cost savings on large documents)

Usage:
    from app.core.llm.config import get_llm_config

    config = get_llm_config()
    print(f"Fallback chain: {config.fallback_chain}")
    print(f"Best provider for metadata: {config.get_optimal_provider('metadata')}")
"""

import os
import logging
from typing import Literal
from dataclasses import dataclass

from .factory import ProviderName

logger = logging.getLogger(__name__)

# Type aliases
CostMode = Literal["disabled", "balanced", "aggressive"]
UseCase = Literal["metadata", "outline", "section", "long_document", "general"]


@dataclass
class LLMProviderConfig:
    """
    Configuration for multi-provider LLM system.

    Centralizes all provider selection logic and optimization settings.
    """

    # Fallback chain configuration
    fallback_chain: list[ProviderName]

    # Cost optimization settings
    cost_optimization_mode: CostMode
    use_gemini_for_long_context: bool
    long_context_threshold: int  # Token count to trigger Gemini

    # Provider-specific model overrides
    openai_model: str
    anthropic_model: str
    google_model: str

    def get_optimal_provider(
        self,
        use_case: UseCase = "general",
        estimated_input_tokens: int = 0,
    ) -> ProviderName:
        """
        Get optimal provider based on use case and cost optimization settings.

        Selection Strategy (balanced mode):
        - Metadata (<500 tokens): GPT-4o (fastest, most consistent)
        - Outline/section (500-5k tokens): GPT-4o (best quality)
        - Long document (>50k tokens): Gemini (75% cheaper, 2M context)
        - General: GPT-4o (default, best quality)

        Selection Strategy (aggressive mode):
        - Metadata: Claude (40% cheaper input)
        - Outline/section: Claude (40% cheaper input)
        - Long document: Gemini (75% cheaper)
        - General: Claude (40% cheaper)

        Args:
            use_case: Type of generation task
            estimated_input_tokens: Input size for cost estimation

        Returns:
            Optimal provider name

        Example:
            config = get_llm_config()
            provider = config.get_optimal_provider("metadata", 300)
            # Returns "openai" for fast metadata generation
        """
        if self.cost_optimization_mode == "disabled":
            # Always use primary provider
            return self.fallback_chain[0]

        # Long context optimization (applies to all modes)
        if (
            self.use_gemini_for_long_context
            and estimated_input_tokens > self.long_context_threshold
        ):
            logger.info(
                f"Selecting Gemini for long context "
                f"({estimated_input_tokens} tokens > {self.long_context_threshold})"
            )
            return "google"

        # Balanced mode: Optimize long docs, use GPT-4o for quality elsewhere
        if self.cost_optimization_mode == "balanced":
            if use_case == "long_document":
                return "google"  # 75% cheaper for large inputs
            else:
                return "openai"  # Best quality for short/medium tasks

        # Aggressive mode: Always prefer cheaper providers
        if self.cost_optimization_mode == "aggressive":
            if use_case == "long_document":
                return "google"  # 75% cheaper
            else:
                return "anthropic"  # 40% cheaper input than GPT-4o

        # Default fallback
        return self.fallback_chain[0]

    def get_model_for_provider(self, provider: ProviderName) -> str | None:
        """
        Get configured model for a specific provider.

        Returns None if using provider's default model.

        Args:
            provider: Provider name

        Returns:
            Model identifier or None for default
        """
        model_map = {
            "openai": self.openai_model,
            "anthropic": self.anthropic_model,
            "google": self.google_model,
        }
        return model_map.get(provider)

    def estimate_cost(
        self,
        provider: ProviderName,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """
        Estimate cost for a provider given token counts.

        Pricing (as of Jan 2025):
        - GPT-4o: $5/1M input, $15/1M output
        - Claude 3.5 Sonnet: $3/1M input, $15/1M output
        - Gemini 1.5 Pro: $1.25/1M input (<128k), $7/1M output

        Args:
            provider: Provider name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Estimated cost in USD

        Example:
            config = get_llm_config()
            cost = config.estimate_cost("openai", 1000, 500)
            print(f"Estimated: ${cost:.4f}")
        """
        pricing = {
            "openai": {"input": 5.0 / 1_000_000, "output": 15.0 / 1_000_000},
            "anthropic": {"input": 3.0 / 1_000_000, "output": 15.0 / 1_000_000},
            "google": {"input": 1.25 / 1_000_000, "output": 7.0 / 1_000_000},
        }

        if provider not in pricing:
            # Unknown provider, use GPT-4o pricing as baseline
            provider = "openai"

        rates = pricing[provider]
        input_cost = input_tokens * rates["input"]
        output_cost = output_tokens * rates["output"]

        return input_cost + output_cost

    def compare_costs(
        self,
        input_tokens: int,
        output_tokens: int,
    ) -> dict[ProviderName, float]:
        """
        Compare costs across all providers for given token counts.

        Useful for debugging cost optimization decisions.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Dict mapping provider names to estimated costs

        Example:
            config = get_llm_config()
            costs = config.compare_costs(10000, 1000)
            # {'openai': 0.065, 'anthropic': 0.045, 'google': 0.0195}
        """
        return {
            provider: self.estimate_cost(provider, input_tokens, output_tokens)
            for provider in self.fallback_chain
        }


def parse_fallback_chain(env_value: str | None) -> list[ProviderName]:
    """
    Parse fallback chain from environment variable.

    Args:
        env_value: Comma-separated provider names (e.g., "openai,anthropic")

    Returns:
        List of valid provider names

    Example:
        chain = parse_fallback_chain("openai,anthropic,google")
        # ["openai", "anthropic", "google"]
    """
    if not env_value:
        return ["openai", "anthropic", "google"]  # Default chain

    # Split and clean provider names
    providers = [p.strip().lower() for p in env_value.split(",")]

    # Validate providers
    valid_providers: list[ProviderName] = []
    for provider in providers:
        if provider in ["openai", "anthropic", "google"]:
            valid_providers.append(provider)  # type: ignore
        else:
            logger.warning(
                f"Invalid provider '{provider}' in LLM_PROVIDER_FALLBACK_CHAIN. "
                f"Supported: openai, anthropic, google. Skipping."
            )

    if not valid_providers:
        logger.warning(
            "No valid providers in LLM_PROVIDER_FALLBACK_CHAIN. "
            "Using default: openai,anthropic,google"
        )
        return ["openai", "anthropic", "google"]

    return valid_providers


def get_llm_config() -> LLMProviderConfig:
    """
    Load LLM configuration from environment variables.

    Environment Variables:
        LLM_PROVIDER_FALLBACK_CHAIN: Comma-separated provider names
        LLM_COST_OPTIMIZATION_MODE: "disabled", "balanced", "aggressive"
        LLM_USE_GEMINI_FOR_LONG_CONTEXT: "true"/"false"
        LLM_LONG_CONTEXT_THRESHOLD: Token count (default: 50000)
        OPENAI_DEFAULT_MODEL: Override OpenAI model
        ANTHROPIC_DEFAULT_MODEL: Override Anthropic model
        GOOGLE_DEFAULT_MODEL: Override Google model

    Returns:
        LLMProviderConfig with parsed settings

    Example:
        config = get_llm_config()
        provider = config.get_optimal_provider("metadata")
        response = await get_llm_provider(provider).generate(...)
    """
    # Parse fallback chain
    fallback_chain_str = os.getenv("LLM_PROVIDER_FALLBACK_CHAIN")
    fallback_chain = parse_fallback_chain(fallback_chain_str)

    # Parse cost optimization mode
    cost_mode_str = os.getenv("LLM_COST_OPTIMIZATION_MODE", "balanced").lower()
    if cost_mode_str not in ["disabled", "balanced", "aggressive"]:
        logger.warning(
            f"Invalid LLM_COST_OPTIMIZATION_MODE: {cost_mode_str}. "
            f"Using 'balanced'. Valid: disabled, balanced, aggressive"
        )
        cost_mode_str = "balanced"
    cost_mode: CostMode = cost_mode_str  # type: ignore

    # Parse Gemini long context setting
    use_gemini_str = os.getenv("LLM_USE_GEMINI_FOR_LONG_CONTEXT", "true").lower()
    use_gemini_for_long_context = use_gemini_str in ["true", "1", "yes"]

    # Parse long context threshold
    try:
        long_context_threshold = int(
            os.getenv("LLM_LONG_CONTEXT_THRESHOLD", "50000")
        )
    except ValueError:
        logger.warning(
            "Invalid LLM_LONG_CONTEXT_THRESHOLD. Using default: 50000"
        )
        long_context_threshold = 50000

    # Get model overrides (empty string = use provider default)
    openai_model = os.getenv("OPENAI_DEFAULT_MODEL", "")
    anthropic_model = os.getenv("ANTHROPIC_DEFAULT_MODEL", "")
    google_model = os.getenv("GOOGLE_DEFAULT_MODEL", "")

    config = LLMProviderConfig(
        fallback_chain=fallback_chain,
        cost_optimization_mode=cost_mode,
        use_gemini_for_long_context=use_gemini_for_long_context,
        long_context_threshold=long_context_threshold,
        openai_model=openai_model,
        anthropic_model=anthropic_model,
        google_model=google_model,
    )

    logger.info(
        f"LLM config loaded: fallback={fallback_chain}, "
        f"cost_mode={cost_mode}, long_context_threshold={long_context_threshold}"
    )

    return config
