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
    """User subscription model."""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    plan_type: PlanType
    status: SubscriptionStatus

    # Usage tracking
    posts_used: int = 0
    posts_limit: int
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
    subscription_id: PyObjectId

    # Usage details
    action: str  # e.g., "post_generated", "post_exported"
    resource_type: str  # e.g., "blog_post", "social_post"
    resource_id: Optional[PyObjectId] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    billing_cycle_start: datetime
    billing_cycle_end: datetime

    class Config:
        """Pydantic config."""
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


# Plan definitions with ZAR pricing
PLAN_DEFINITIONS = {
    PlanType.FREE: {
        "name": "Free",
        "price": Decimal("0.00"),
        "currency": "ZAR",
        "price_usd": Decimal("0.00"),
        "post_limit": 10,
        "max_words_per_post": 1500,  # NEW: Prevent cost overruns
        "features": [
            "10 posts per month",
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
        "post_limit": 50,
        "max_words_per_post": 3000,  # NEW: Prevent cost overruns
        "features": [
            "50 posts per month",
            "AI social post generation",
            "1 brand voice",
            "Basic analytics",
            "20+ content templates",
            "Email support",
            "Save 60% vs hiring writers"
        ],
        "paystack_plan_code": "PLN_wji3yk722495nu4",
        "stripe_price_id": None,  # TODO: Add Stripe price ID when created
        "is_popular": True,
    },
    PlanType.PRO: {
        "name": "Pro",
        "price": Decimal("999.00"),
        "currency": "ZAR",
        "price_usd": Decimal("49.00"),
        "post_limit": 150,
        "max_words_per_post": 10000,  # NEW: Support long-form content
        "features": [
            "150 posts per month",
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
        "stripe_price_id": None,  # TODO: Add Stripe price ID when created
    },
    PlanType.BUSINESS: {
        "name": "Business",
        "price": Decimal("1999.00"),
        "currency": "ZAR",
        "price_usd": Decimal("99.00"),
        "post_limit": 500,
        "max_words_per_post": 10000,  # NEW: Support long-form content
        "max_users": 5,
        "features": [
            "500 posts per month",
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
        "stripe_price_id": None,  # TODO: Add Stripe price ID when created
    },
    PlanType.ENTERPRISE: {
        "name": "Enterprise",
        "price": Decimal("3999.00"),
        "currency": "ZAR",
        "price_usd": Decimal("199.00"),
        "post_limit": -1,  # Unlimited
        "max_words_per_post": 20000,  # Support very long-form content
        "max_users": -1,  # Unlimited
        "features": [
            "Unlimited posts",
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
        "paystack_plan_code": "PLN_u2ybd8cj1itdwq5",
        "stripe_price_id": None,  # TODO: Add Stripe price ID when created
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


# Plan tier hierarchy for upgrade/downgrade logic
PLAN_HIERARCHY = {
    PlanType.FREE: 0,
    PlanType.STARTER: 1,
    PlanType.PRO: 2,
    PlanType.BUSINESS: 3,
    PlanType.ENTERPRISE: 4,
}