# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Plan-based feature gating system.

Provides centralized feature access control based on subscription tiers.
Ensures billing integrity by enforcing feature access at the backend level.
"""
from enum import Enum
from functools import wraps
from typing import List

from fastapi import HTTPException, status

from app.schemas.billing import PlanType


class Feature(str, Enum):
    """
    Available features that can be gated by plan tier.

    Features are organized by tier:
    - Core: Available to all users (Free, Starter, Professional)
    - Starter+: Available to Starter and Professional
    - Professional: Available to Professional only
    """
    # Core features (always available)
    SINGLE_POST_GENERATION = "single_post_generation"
    CORE_SEO_METADATA = "core_seo_metadata"
    BASIC_EXPORT = "basic_export"
    VOICE_PRESETS = "voice_presets"
    CUSTOM_INSTRUCTIONS = "custom_instructions"

    # Starter+ features
    BULK_GENERATION = "bulk_generation"
    WORDPRESS_PUBLISHING = "wordpress_publishing"
    CUSTOM_TEMPLATES = "custom_templates"
    CUSTOM_PROMPT_TEMPLATES = "custom_prompt_templates"
    POST_REGENERATION = "post_regeneration"
    ADVANCED_SEO_ANALYSIS = "advanced_seo_analysis"
    HTML_EXPORT = "html_export"
    ZIP_EXPORT = "zip_export"
    INTERNAL_LINK_MANAGEMENT = "internal_link_management"

    # Professional features
    TEAM_COLLABORATION = "team_collaboration"
    ADVANCED_ANALYTICS = "advanced_analytics"
    WHITE_LABEL_EXPORTS = "white_label_exports"
    INCREASED_RATE_LIMITS = "increased_rate_limits"
    API_KEY_ACCESS = "api_key_access"
    PRIORITY_SUPPORT = "priority_support"


# Feature to plan mapping
FEATURE_PLANS: dict[Feature, List[PlanType]] = {
    # Core features (All plans)
    Feature.SINGLE_POST_GENERATION: [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.CORE_SEO_METADATA: [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.BASIC_EXPORT: [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.VOICE_PRESETS: [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.CUSTOM_INSTRUCTIONS: [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],

    # Starter+ features
    Feature.BULK_GENERATION: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.WORDPRESS_PUBLISHING: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.CUSTOM_TEMPLATES: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.CUSTOM_PROMPT_TEMPLATES: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.POST_REGENERATION: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.ADVANCED_SEO_ANALYSIS: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.HTML_EXPORT: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.ZIP_EXPORT: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.INTERNAL_LINK_MANAGEMENT: [PlanType.STARTER, PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],

    # Professional+ features
    Feature.TEAM_COLLABORATION: [PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.ADVANCED_ANALYTICS: [PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.WHITE_LABEL_EXPORTS: [PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.INCREASED_RATE_LIMITS: [PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.API_KEY_ACCESS: [PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
    Feature.PRIORITY_SUPPORT: [PlanType.PRO, PlanType.BUSINESS, PlanType.ENTERPRISE],
}


# Plan-based bulk generation limits
BULK_GENERATION_LIMITS: dict[PlanType, int] = {
    PlanType.FREE: 0,  # No bulk generation for free tier
    PlanType.STARTER: 100,
    PlanType.PRO: 500,
    PlanType.BUSINESS: 1000,
    PlanType.ENTERPRISE: -1,  # Unlimited
}


# Plan-based custom template limits
TEMPLATE_LIMITS: dict[PlanType, int] = {
    PlanType.FREE: 0,       # No custom templates on free
    PlanType.STARTER: 5,    # 5 custom templates
    PlanType.PRO: 25,       # 25 custom templates
    PlanType.BUSINESS: 100, # 100 custom templates
    PlanType.AGENCY: 200,   # 200 custom templates
    PlanType.ENTERPRISE: -1,  # Unlimited
}


# Plan-based prompt template limits (mirrors TEMPLATE_LIMITS)
PROMPT_TEMPLATE_LIMITS: dict[PlanType, int] = {
    PlanType.FREE: 0,       # No prompt templates on free
    PlanType.STARTER: 5,    # 5 prompt templates
    PlanType.PRO: 25,       # 25 prompt templates
    PlanType.BUSINESS: 100, # 100 prompt templates
    PlanType.AGENCY: 200,   # 200 prompt templates
    PlanType.ENTERPRISE: -1,  # Unlimited
}


# Plan-based rate limits (posts per hour)
RATE_LIMITS: dict[PlanType, int] = {
    PlanType.FREE: 5,
    PlanType.STARTER: 20,
    PlanType.PRO: 50,
    PlanType.BUSINESS: 100,
    PlanType.ENTERPRISE: 200,
}


def has_feature_access(user_plan: PlanType, feature: Feature) -> bool:
    """
    Check if a user's plan includes access to a specific feature.

    Args:
        user_plan: User's current subscription plan
        feature: Feature to check access for

    Returns:
        True if user has access, False otherwise

    Example:
        >>> has_feature_access(PlanType.FREE, Feature.BULK_GENERATION)
        False
        >>> has_feature_access(PlanType.STARTER, Feature.BULK_GENERATION)
        True
    """
    allowed_plans = FEATURE_PLANS.get(feature, [])
    return user_plan in allowed_plans


def get_bulk_generation_limit(user_plan: PlanType) -> int:
    """
    Get the maximum number of posts allowed in a bulk generation request.

    Args:
        user_plan: User's current subscription plan

    Returns:
        Maximum posts allowed per bulk request
    """
    return BULK_GENERATION_LIMITS.get(user_plan, 0)


def get_rate_limit(user_plan: PlanType) -> int:
    """
    Get the rate limit (posts per hour) for a user's plan.

    Args:
        user_plan: User's current subscription plan

    Returns:
        Posts per hour allowed
    """
    return RATE_LIMITS.get(user_plan, 5)  # Default to most restrictive


def get_template_limit(user_plan: PlanType) -> int:
    """
    Get the maximum number of custom templates allowed for a user's plan.

    Args:
        user_plan: User's current subscription plan

    Returns:
        Maximum custom templates allowed (-1 for unlimited)
    """
    return TEMPLATE_LIMITS.get(user_plan, 0)


def get_prompt_template_limit(user_plan: PlanType) -> int:
    """
    Get the maximum number of prompt templates allowed for a user's plan.

    Args:
        user_plan: User's current subscription plan

    Returns:
        Maximum prompt templates allowed (-1 for unlimited)
    """
    return PROMPT_TEMPLATE_LIMITS.get(user_plan, 0)


def require_feature(feature: Feature):
    """
    Decorator to gate API endpoints by feature access.

    Checks if the authenticated user's plan includes access to the feature.
    Raises 403 Forbidden if access is denied.

    Usage:
        @router.post("/bulk-generate")
        @require_feature(Feature.BULK_GENERATION)
        async def bulk_generate(
            request: BulkRequest,
            current_user: dict = Depends(get_current_user),
            db = Depends(get_database)
        ):
            # Implementation
            pass

    Args:
        feature: Feature enum value to check

    Raises:
        HTTPException: 403 if user doesn't have access
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract current_user from kwargs (injected by Depends)
            current_user = kwargs.get("current_user")

            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )

            # Get user's plan (from subscription or default to FREE)
            from app.core.feature_utils import get_user_plan
            user_plan = await get_user_plan(current_user, kwargs.get("db"))

            # Admin users bypass all plan gating
            user_role = getattr(current_user, 'role', None) or (current_user.get('role') if hasattr(current_user, 'get') else None)
            role_str = user_role.value if hasattr(user_role, 'value') else str(user_role) if user_role else ''
            is_admin = role_str.lower() == 'admin'

            # Check feature access
            if not is_admin and not has_feature_access(user_plan, feature):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"This feature requires a higher plan tier. Please upgrade to access {feature.value.replace('_', ' ')}."
                )

            # Store plan in kwargs for endpoint use
            kwargs["user_plan"] = user_plan

            return await func(*args, **kwargs)

        return wrapper
    return decorator


def check_bulk_generation_limit(user_plan: PlanType, num_posts: int) -> None:
    """
    Validate that bulk generation request is within plan limits.

    Args:
        user_plan: User's current subscription plan
        num_posts: Number of posts in the bulk request

    Raises:
        HTTPException: 403 if exceeds plan limit
    """
    limit = get_bulk_generation_limit(user_plan)

    if num_posts > limit:
        if limit == 0:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bulk generation is not available on the Free plan. Please upgrade to Starter or Professional."
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your plan allows up to {limit} posts per bulk request. You requested {num_posts}. Please upgrade to Professional for higher limits."
            )
