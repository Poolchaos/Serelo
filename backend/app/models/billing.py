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
    amount: Optional[Decimal] = None  # Monthly amount in ZAR
    next_billing_date: Optional[datetime] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None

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
    amount: Decimal  # Amount in ZAR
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
        "post_limit": 10,
        "features": [
            "10 posts per month",
            "Basic templates",
            "Community support"
        ],
        "paystack_plan_code": None,  # No recurring billing for free
    },
    PlanType.STARTER: {
        "name": "Starter",
        "price": Decimal("450.00"),
        "post_limit": 100,
        "features": [
            "100 posts per month",
            "Premium templates",
            "Email support",
            "Advanced SEO optimization",
            "Social media integration"
        ],
        "paystack_plan_code": "PLN_r9ptmk9rksmp70p",
        "is_popular": True,
    },
    PlanType.PRO: {
        "name": "Professional",
        "price": Decimal("1200.00"),
        "post_limit": 250,
        "features": [
            "250 posts per month",
            "All premium templates",
            "Priority support",
            "Advanced analytics",
            "White-label options",
            "API access",
            "Team collaboration"
        ],
        "paystack_plan_code": "PLN_b7wethiwiuq495q",
    },
}