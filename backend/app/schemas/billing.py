# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Billing and subscription schemas for Paystack integration."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class PlanType(str, Enum):
    """Available subscription plans."""
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"
    BUSINESS = "business"
    AGENCY = "agency"  # White-label tier (Phase 5)
    ENTERPRISE = "enterprise"


class PaymentStatus(str, Enum):
    """Payment transaction statuses."""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SubscriptionStatus(str, Enum):
    """Subscription statuses."""
    ACTIVE = "active"
    PAST_DUE = "past_due"  # EPSILON-06: Grace period after payment failure
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PENDING = "pending"


class PlanDetails(BaseModel):
    """Plan information and pricing."""
    plan_type: PlanType
    name: str
    price: Optional[float] = Field(None, description="Price in the specified currency (None for contact sales)")
    currency: str = Field(default="ZAR", description="Currency code")
    post_limit: int = Field(..., description="Maximum posts per month (-1 for unlimited)")
    post_limit_display: str = Field(default="", description="Human-readable post limit")
    max_users: int = Field(default=1, description="Maximum team members (-1 for unlimited)")
    max_users_display: str = Field(default="", description="Human-readable user limit")
    features: list[str] = Field(default_factory=list)
    is_popular: bool = False
    contact_sales: bool = Field(default=False, description="True if plan requires contacting sales")


class CreateCheckoutRequest(BaseModel):
    """Request to create a Paystack checkout session."""
    plan_type: PlanType
    callback_url: Optional[str] = None


class CreateCheckoutResponse(BaseModel):
    """Response from creating a checkout session.

    For upgrades: Returns checkout_url, reference, amount (payment required)
    For downgrades: Returns downgrade_scheduled, effective_date (no payment)
    """
    # Upgrade fields (optional for downgrades)
    checkout_url: Optional[str] = None
    reference: Optional[str] = None
    amount: Optional[int] = Field(None, description="Amount in cents (ZAR kobo)")
    currency: Optional[str] = Field(default="ZAR", description="Currency code")

    # Downgrade fields (optional for upgrades)
    message: Optional[str] = None
    status: Optional[str] = None
    downgrade_scheduled: Optional[bool] = None
    effective_date: Optional[str] = None
    current_plan: Optional[str] = None
    downgrade_to: Optional[str] = None
    billing_cycle_end: Optional[str] = None


class PaymentWebhookData(BaseModel):
    """Paystack webhook event data."""
    event: str
    data: dict


class SubscriptionInfo(BaseModel):
    """User subscription information."""
    plan_type: PlanType
    status: SubscriptionStatus

    # NEW: Post-based tracking (primary)
    posts_generated: int = 0  # Posts generated this billing cycle
    posts_limit: int = Field(..., description="Maximum posts per month (-1 for unlimited)")

    # DEPRECATED: Word-based tracking (keep for backward compatibility)
    words_used: int = 0
    words_limit: int = 0

    billing_cycle_start: Optional[datetime] = None
    billing_cycle_end: Optional[datetime] = None
    paystack_customer_code: Optional[str] = None
    paystack_subscription_code: Optional[str] = None
    next_billing_date: Optional[datetime] = None
    amount: Optional[float] = None  # Subscription amount (using float for JSON serialization)
    currency: str = "ZAR"  # Currency code (ZAR, USD, etc.)
    cancel_at_period_end: bool = False  # If True, subscription will cancel at period end
    downgrade_to: Optional[PlanType] = None  # If set, subscription will downgrade to this plan at period end


class UsageInfo(BaseModel):
    """Current usage information."""
    # NEW: Post-based tracking (primary)
    posts_generated: int = 0
    posts_limit: int  # -1 for unlimited
    posts_remaining: int  # -1 for unlimited

    # DEPRECATED: Word-based tracking (keep for backward compatibility)
    words_used: int = 0
    words_limit: int = 0
    words_remaining: int = 0

    usage_percentage: float  # 0.0 for unlimited plans


class BillingHistoryItem(BaseModel):
    """Billing history record."""
    id: str
    date: datetime
    amount: Decimal
    status: PaymentStatus
    plan_type: PlanType
    reference: str
    description: str


class UpdateSubscriptionRequest(BaseModel):
    """Request to update subscription."""
    plan_type: PlanType


class CancelSubscriptionRequest(BaseModel):
    """Request to cancel subscription."""
    reason: Optional[str] = None


class CustomerPortalResponse(BaseModel):
    """Response for customer portal access."""
    portal_url: str
    expires_at: datetime