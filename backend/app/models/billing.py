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

    # Usage tracking (word-based billing)
    words_used: int = 0
    words_limit: int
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
        "word_limit": 10_000,  # ~10 x 1,000-word posts
        "max_words_per_post": 1500,
        "features": [
            "10,000 words per month (~10 posts)",
            "Basic AI content generation",
            "1 brand voice",
            "Community support"
        ],
        "paystack_plan_code": None,  # No recurring billing for free
    },
    PlanType.STARTER: {
        "name": "Starter",
        "price": Decimal("399.00"),
        "currency": "ZAR",
        "price_usd": Decimal("19.00"),
        "word_limit": 75_000,  # ~50 x 1,500-word posts
        "max_words_per_post": 3000,
        "features": [
            "75,000 words per month (~50 posts)",
            "AI social post generation",
            "1 brand voice",
            "Basic analytics",
            "20+ content templates",
            "Email support",
            "Save 60% vs hiring writers"
        ],
        "paystack_plan_code": "PLN_wji3yk722495nu4",
        "is_popular": True,
    },
    PlanType.PRO: {
        "name": "Pro",
        "price": Decimal("999.00"),
        "currency": "ZAR",
        "price_usd": Decimal("49.00"),
        "word_limit": 300_000,  # ~150 x 2,000-word posts
        "max_words_per_post": 10000,
        "features": [
            "300,000 words per month (~150 posts)",
            "Advanced AI content generation",
            "3 brand voices",
            "Priority support",
            "Advanced analytics dashboard",
            "Social media scheduling",
            "Chrome extension",
            "API access",
            "46% cheaper than competitors"
        ],
        "paystack_plan_code": "PLN_0204dphkwgu6umd",
    },
    PlanType.BUSINESS: {
        "name": "Business",
        "price": Decimal("1999.00"),
        "currency": "ZAR",
        "price_usd": Decimal("99.00"),
        "word_limit": 1_000_000,  # ~500 x 2,000-word posts
        "max_words_per_post": 10000,
        "max_users": 5,
        "features": [
            "1,000,000 words per month (~500 posts)",
            "Up to 5 team members",
            "Unlimited brand voices",
            "Team collaboration tools",
            "Advanced approval workflows",
            "Dedicated account manager",
            "White-label options",
            "Full API access",
            "Priority phone + email support",
            "Cost-effective per team member"
        ],
        "paystack_plan_code": "PLN_a5tis9hr0bio7ck",
    },
    PlanType.ENTERPRISE: {
        "name": "Enterprise",
        "price": None,  # Contact us for pricing
        "currency": "ZAR",
        "price_usd": None,
        "word_limit": -1,  # Unlimited
        "max_words_per_post": 20000,
        "max_users": -1,  # Unlimited
        "features": [
            "Unlimited words",
            "Unlimited team members",
            "Unlimited brand voices",
            "SSO/SAML authentication",
            "Custom AI model training",
            "Advanced security & compliance",
            "Dedicated Customer Success Manager",
            "Custom integrations & API",
            "99.9% uptime SLA",
            "4-hour response time guarantee"
        ],
        "paystack_plan_code": None,  # Contact sales, no self-service
        "contact_sales": True,  # Flag to indicate this plan requires sales contact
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

    Args:
        plan_type: The user's subscription plan

    Returns:
        Monthly word limit (-1 for unlimited)
    """
    plan_def = PLAN_DEFINITIONS.get(plan_type, PLAN_DEFINITIONS[PlanType.FREE])
    return plan_def.get("word_limit", 10_000)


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