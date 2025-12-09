"""Billing and subscription models for MongoDB."""
from datetime import datetime
from decimal import Decimal
from typing import Optional, Any

from pydantic import BaseModel, Field, GetCoreSchemaHandler
from pydantic_core import core_schema
from bson import ObjectId

from app.schemas.billing import PlanType, SubscriptionStatus, PaymentStatus


class PyObjectId(ObjectId):
    """Custom ObjectId for Pydantic v2 compatibility."""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.with_info_plain_validator_function(cls.validate)

    @classmethod
    def validate(cls, v, _info):
        if isinstance(v, ObjectId):
            return v
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):
        return {"type": "string"}


class Subscription(BaseModel):
    """User or organization subscription model."""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId  # Owner user ID (for individual) or creator (for org)
    organization_id: Optional[PyObjectId] = None  # If set, this is an organization subscription
    plan_type: PlanType
    status: SubscriptionStatus

    # Usage tracking (post-based with fair-use)
    posts_generated: int = 0  # Posts generated this billing cycle
    posts_limit: int  # -1 = unlimited (fair-use applies)
    words_used: int = 0  # DEPRECATED: Keep for migration, remove in future
    words_limit: int = 0  # DEPRECATED: Keep for migration, remove in future
    billing_cycle_start: Optional[datetime] = None
    billing_cycle_end: Optional[datetime] = None

    # Paystack integration
    paystack_customer_code: Optional[str] = None
    paystack_subscription_code: Optional[str] = None
    paystack_plan_code: Optional[str] = None

    # Billing details
    amount: Optional[float] = None  # Monthly amount in ZAR
    currency: str = "ZAR"  # Currency code (ZAR, USD, etc.)
    next_billing_date: Optional[datetime] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    cancel_at_period_end: bool = False  # True if subscription is marked for cancellation at period end
    downgrade_to: Optional[PlanType] = None  # Target plan for scheduled downgrade at period end

    class Config:
        """Pydantic config."""
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class PaymentTransaction(BaseModel):
    """Payment transaction model."""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    organization_id: Optional[PyObjectId] = None  # If set, payment is for organization
    subscription_id: Optional[PyObjectId] = None

    # Transaction details
    reference: str = Field(..., index=True)
    amount: float  # Amount in ZAR
    currency: str = "ZAR"  # Currency code (ZAR, USD, etc.)
    status: PaymentStatus
    plan_type: PlanType

    # Paystack details
    paystack_reference: Optional[str] = None
    paystack_transaction_id: Optional[str] = None
    paystack_customer_code: Optional[str] = None

    # Payment metadata
    payment_method: Optional[str] = None
    gateway_response: Optional[str] = None
    paid_at: Optional[datetime] = None

    # Audit trail
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    webhook_data: Optional[dict] = None

    class Config:
        """Pydantic config."""
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class UsageRecord(BaseModel):
    """Usage tracking record."""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    organization_id: Optional[PyObjectId] = None  # If set, usage is for organization
    subscription_id: Optional[PyObjectId] = None  # None for free users

    # Usage details
    action: str  # e.g., "post_generated", "post_exported"
    resource_type: str  # e.g., "blog_post", "social_post"
    resource_id: Optional[PyObjectId] = None
    word_count: int = 0  # Number of words generated/used

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    billing_cycle_start: datetime
    billing_cycle_end: datetime

    class Config:
        """Pydantic config."""
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


# Plan definitions with ZAR pricing (word-based quotas)
PLAN_DEFINITIONS = {
    PlanType.FREE: {
        "name": "Free",
        "price": Decimal("0.00"),
        "currency": "ZAR",
        "price_usd": Decimal("0.00"),
        "post_limit": 10,  # 10 articles per month (hard limit)
        "max_words_per_post": 1500,
        "max_users": 1,
        "max_wordpress_sites": 0,  # No WordPress integration on free
        "features": [
            "10 articles per month",
            "Basic AI content generation",
            "1 brand voice",
            "Community support",
            "Core templates"
        ],
        "paystack_plan_code": None,  # No recurring billing for free
    },
    PlanType.STARTER: {
        "name": "Starter",
        "price": Decimal("999.00"),  # R999/month (~$49 USD)
        "currency": "ZAR",
        "price_usd": Decimal("49.00"),
        "post_limit": -1,  # Unlimited (fair-use: ~200 posts/month)
        "max_words_per_post": 3000,
        "max_users": 1,
        "max_wordpress_sites": 5,
        "features": [
            "Unlimited articles (fair-use)",
            "Up to 3,000 words per article",
            "1 user",
            "5 WordPress sites",
            "3 brand voices",
            "Social media generation",
            "All templates",
            "Email support",
            "Export to 6 formats"
        ],
        "paystack_plan_code": "PLN_wji3yk722495nu4",
        "is_popular": True,
    },
    PlanType.PRO: {
        "name": "Pro",
        "price": Decimal("2999.00"),  # R2,999/month (~$149 USD)
        "currency": "ZAR",
        "price_usd": Decimal("149.00"),
        "post_limit": -1,  # Unlimited (fair-use: ~500 posts/month)
        "max_words_per_post": 5000,
        "max_users": 5,
        "max_wordpress_sites": 20,
        "features": [
            "Unlimited articles (fair-use)",
            "Up to 5,000 words per article",
            "5 team members",
            "20 WordPress sites",
            "Unlimited brand voices",
            "Advanced analytics",
            "Social media scheduling",
            "Priority support",
            "API access",
            "Bulk generation"
        ],
        "paystack_plan_code": "PLN_0204dphkwgu6umd",
    },
    PlanType.BUSINESS: {
        "name": "Business",
        "price": Decimal("2999.00"),  # R2,999/month (~$149 USD)
        "currency": "ZAR",
        "price_usd": Decimal("149.00"),
        "post_limit": -1,  # Unlimited (fair-use: ~500 posts/month)
        "max_words_per_post": 5000,
        "max_users": 10,
        "max_wordpress_sites": 10,
        "features": [
            "Unlimited articles (fair-use)",
            "Up to 5,000 words per article",
            "10 team members",
            "10 WordPress sites",
            "Advanced analytics",
            "Social media scheduling",
            "Priority support",
            "API access",
            "Bulk generation"
        ],
        "paystack_plan_code": "PLN_business_001",
    },
    PlanType.AGENCY: {
        "name": "Agency",  # White-label tier (Phase 5)
        "price": Decimal("4499.00"),  # R4,499/month (~$224 USD) - 50% markup over BUSINESS
        "currency": "ZAR",
        "price_usd": Decimal("224.00"),
        "post_limit": -1,  # Unlimited (fair-use: ~1,000 posts/month)
        "max_words_per_post": 10000,
        "max_users": 20,
        "max_wordpress_sites": -1,  # Unlimited WordPress sites
        "white_label_enabled": True,  # Enable white-label features
        "features": [
            "Everything in Business, plus:",
            "White-label branding",
            "Custom logo & colors",
            "Custom domain",
            "Client management dashboard",
            "Isolated client workspaces",
            "Client quota management",
            "Advanced approval workflows",
            "Dedicated account manager",
            "Full API access",
            "Priority phone + email support"
        ],
        "paystack_plan_code": "PLN_agency_001",
    },
    PlanType.ENTERPRISE: {
        "name": "Enterprise",
        "price": Decimal("19999.00"),  # R19,999/month (~$999 USD) - was contact-only
        "currency": "ZAR",
        "price_usd": Decimal("999.00"),
        "post_limit": -1,  # Unlimited (no fair-use limits)
        "max_words_per_post": 20000,
        "max_users": -1,  # Unlimited
        "max_wordpress_sites": -1,  # Unlimited
        "features": [
            "Unlimited articles (no limits)",
            "Up to 20,000 words per article",
            "Unlimited team members",
            "Unlimited WordPress sites",
            "White-label + custom branding",
            "SOC 2 Type II compliance",
            "SSO/SAML authentication",
            "Custom AI model training",
            "Dedicated Customer Success Manager",
            "Custom integrations & API",
            "99.9% uptime SLA",
            "1-hour response time guarantee",
            "On-premise deployment option"
        ],
        "paystack_plan_code": None,  # Self-service billing, contact for custom needs
        "contact_sales": False,  # Now self-service at base price
    },
}


def get_max_words_for_plan(plan_type: PlanType) -> int:
    """
    Get the maximum word count allowed per post for a given plan.

    This prevents cost overruns by limiting extremely long generations.

    Args:
        plan_type: The user's subscription plan

    Returns:
        Maximum words per post for this plan
    """
    plan_def = PLAN_DEFINITIONS.get(plan_type, PLAN_DEFINITIONS[PlanType.FREE])
    return plan_def.get("max_words_per_post", 1500)


def get_word_limit_for_plan(plan_type: PlanType) -> int:
    """
    Get the monthly word quota for a given plan.

    DEPRECATED: Use get_post_limit_for_plan() instead.
    Kept for backward compatibility during migration.

    Args:
        plan_type: The user's subscription plan

    Returns:
        Monthly word limit (-1 for unlimited)
    """
    plan_def = PLAN_DEFINITIONS.get(plan_type, PLAN_DEFINITIONS[PlanType.FREE])
    # Return post_limit * 2000 words for backward compat, or -1 for unlimited
    post_limit = plan_def.get("post_limit", 10)
    if post_limit == -1:
        return -1  # Unlimited
    return post_limit * 2000  # Convert posts to approximate words


def get_post_limit_for_plan(plan_type: PlanType) -> int:
    """
    Get the monthly post generation limit for a given plan.

    Args:
        plan_type: The user's subscription plan

    Returns:
        Monthly post limit (-1 for unlimited with fair-use)
    """
    plan_def = PLAN_DEFINITIONS.get(plan_type, PLAN_DEFINITIONS[PlanType.FREE])
    return plan_def.get("post_limit", 10)


def get_max_wordpress_sites_for_plan(plan_type: PlanType) -> int:
    """
    Get the maximum number of WordPress sites allowed for a given plan.

    Args:
        plan_type: The user's subscription plan

    Returns:
        Maximum WordPress sites (-1 for unlimited)
    """
    plan_def = PLAN_DEFINITIONS.get(plan_type, PLAN_DEFINITIONS[PlanType.FREE])
    return plan_def.get("max_wordpress_sites", 0)


def get_max_users_for_plan(plan_type: PlanType) -> int:
    """
    Get the maximum number of team members allowed for a given plan.

    Args:
        plan_type: The user's subscription plan

    Returns:
        Maximum users (-1 for unlimited)
    """
    plan_def = PLAN_DEFINITIONS.get(plan_type, PLAN_DEFINITIONS[PlanType.FREE])
    return plan_def.get("max_users", 1)


def get_estimated_posts_for_words(word_limit: int, avg_words_per_post: int = 1500) -> str:
    """
    Convert word limit to estimated post count for user display.

    Args:
        word_limit: Monthly word quota
        avg_words_per_post: Average words per post (default 1500)

    Returns:
        Human-readable string (e.g., "~50 posts")
    """
    if word_limit == -1:
        return "Unlimited"

    estimated_posts = word_limit // avg_words_per_post
    return f"~{estimated_posts} posts"


# Plan tier hierarchy for upgrade/downgrade logic
PLAN_HIERARCHY = {
    PlanType.FREE: 0,
    PlanType.STARTER: 1,
    PlanType.PRO: 2,
    PlanType.BUSINESS: 3,
    PlanType.ENTERPRISE: 4,
}