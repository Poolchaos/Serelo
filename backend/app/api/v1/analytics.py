# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Usage analytics API endpoints."""
from datetime import datetime, timedelta
from typing import Annotated, Optional, List

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field

from app.api.v1.users import get_current_user
from app.services.fair_use_service import fair_use_service, FairUseStatus
from app.services.usage_service import UsageService
from app.db.mongodb import get_database
from app.schemas.billing import PlanType
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["Analytics"])
usage_service = UsageService()


class UsageDataPoint(BaseModel):
    """Single data point for usage over time."""
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    posts_generated: int = Field(..., description="Posts generated on this date")
    words_generated: int = Field(..., description="Words generated on this date")


class UsageAnalytics(BaseModel):
    """Usage analytics for current user."""
    current_period: "CurrentPeriodUsage"
    historical: List[UsageDataPoint] = Field(..., description="Daily usage for last 30 days")
    projections: "UsageProjections"
    fair_use: "FairUseInfo"


class CurrentPeriodUsage(BaseModel):
    """Current billing period usage."""
    posts_generated: int = Field(..., description="Posts generated this billing cycle")
    posts_limit: int = Field(..., description="Post limit (-1 = unlimited)")
    words_generated: int = Field(..., description="Words generated this billing cycle (deprecated)")
    billing_cycle_start: Optional[datetime] = Field(None, description="Start of current billing cycle")
    billing_cycle_end: Optional[datetime] = Field(None, description="End of current billing cycle")
    days_remaining: Optional[int] = Field(None, description="Days remaining in billing cycle")
    daily_average: float = Field(..., description="Average posts per day this cycle")


class UsageProjections(BaseModel):
    """Projected usage for end of billing cycle."""
    projected_posts_end_of_cycle: int = Field(..., description="Projected posts by end of cycle")
    projected_cost: Optional[float] = Field(None, description="Projected cost if applicable")
    on_track_for_limit: Optional[bool] = Field(None, description="Will hit limit if continues at current pace")


class FairUseInfo(BaseModel):
    """Fair use policy status and details."""
    status: FairUseStatus = Field(..., description="Fair use status: normal, elevated, warning, restricted")
    posts_generated: int = Field(..., description="Your posts generated")
    median_for_tier: float = Field(..., description="Median usage for your plan tier")
    percentile: int = Field(..., description="Your usage percentile (0-100)")
    multiplier: float = Field(..., description="Your usage as multiplier of median")
    is_throttled: bool = Field(..., description="Whether account is currently throttled")
    message: Optional[str] = Field(None, description="Status message or warning")


class TierStatistics(BaseModel):
    """Usage statistics for a plan tier."""
    plan_type: PlanType
    median: float = Field(..., description="Median posts generated")
    mean: float = Field(..., description="Mean posts generated")
    p75: float = Field(..., description="75th percentile")
    p90: float = Field(..., description="90th percentile")
    p95: float = Field(..., description="95th percentile")
    sample_size: int = Field(..., description="Number of subscriptions analyzed")


@router.get(
    "/usage",
    response_model=UsageAnalytics,
    summary="Get detailed usage analytics",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_usage_analytics(
    current_user: Annotated[dict, Depends(get_current_user)],
    organization_id: Optional[str] = Query(None, description="Organization ID for org analytics")
) -> UsageAnalytics:
    """
    Get comprehensive usage analytics for the current user or organization.
    
    Provides:
    - Current billing period usage and limits
    - Historical daily usage (last 30 days)
    - Projections for end of billing cycle
    - Fair use policy status and tier comparisons
    
    Args:
        current_user: Authenticated user (injected)
        organization_id: Optional organization ID to get org analytics
        
    Returns:
        UsageAnalytics with comprehensive usage data
    """
    db = get_database()
    user_id = str(current_user["_id"])
    
    # Get subscription
    query = {"user_id": ObjectId(user_id)}
    if organization_id:
        query["organization_id"] = ObjectId(organization_id)
    
    subscription = await db.subscriptions.find_one(query)
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subscription found"
        )
    
    # Current period usage
    posts_generated = subscription.get("posts_generated", 0)
    posts_limit = subscription.get("posts_limit", 0)
    words_generated = subscription.get("words_used", 0)  # Deprecated field
    cycle_start = subscription.get("billing_cycle_start")
    cycle_end = subscription.get("billing_cycle_end")
    
    days_remaining = None
    daily_average = 0
    
    if cycle_start:
        days_in_cycle = (datetime.utcnow() - cycle_start).days or 1
        daily_average = posts_generated / days_in_cycle
        
        if cycle_end:
            days_remaining = (cycle_end - datetime.utcnow()).days
    
    current_period = CurrentPeriodUsage(
        posts_generated=posts_generated,
        posts_limit=posts_limit,
        words_generated=words_generated,
        billing_cycle_start=cycle_start,
        billing_cycle_end=cycle_end,
        days_remaining=max(0, days_remaining) if days_remaining is not None else None,
        daily_average=round(daily_average, 1)
    )
    
    # Historical usage (last 30 days)
    cutoff_date = datetime.utcnow() - timedelta(days=30)
    usage_pipeline = [
        {
            "$match": {
                "user_id": ObjectId(user_id),
                "created_at": {"$gte": cutoff_date}
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {
                        "format": "%Y-%m-%d",
                        "date": "$created_at"
                    }
                },
                "posts": {"$sum": "$posts_count"},
                "words": {"$sum": "$words_count"}
            }
        },
        {
            "$sort": {"_id": 1}
        }
    ]
    
    if organization_id:
        usage_pipeline[0]["$match"]["organization_id"] = ObjectId(organization_id)
    
    usage_records = await db.usage_records.aggregate(usage_pipeline).to_list(None)
    
    historical = [
        UsageDataPoint(
            date=record["_id"],
            posts_generated=record["posts"],
            words_generated=record["words"]
        )
        for record in usage_records
    ]
    
    # Projections
    projected_posts = 0
    projected_cost = None
    on_track_for_limit = None
    
    if cycle_end and daily_average > 0:
        total_days = (cycle_end - cycle_start).days if cycle_start else 30
        projected_posts = int(daily_average * total_days)
        
        if posts_limit > 0:  # Not unlimited
            on_track_for_limit = projected_posts <= posts_limit
    
    projections = UsageProjections(
        projected_posts_end_of_cycle=projected_posts,
        projected_cost=projected_cost,
        on_track_for_limit=on_track_for_limit
    )
    
    # Fair use status
    fair_use_status, fair_use_details = await fair_use_service.check_fair_use_status(
        user_id,
        organization_id
    )
    
    is_throttled, throttle_reason = await fair_use_service.should_throttle(
        user_id,
        organization_id
    )
    
    # Generate status message
    status_messages = {
        FairUseStatus.NORMAL: "Your usage is within normal ranges for your tier.",
        FairUseStatus.ELEVATED: f"Your usage is elevated ({fair_use_details.get('multiplier', 0):.1f}x median). This is still acceptable.",
        FairUseStatus.WARNING: f"Your usage is {fair_use_details.get('multiplier', 0):.1f}x the median for your tier. Please review your usage patterns.",
        FairUseStatus.RESTRICTED: throttle_reason or "Your account has been restricted due to excessive usage."
    }
    
    fair_use_info = FairUseInfo(
        status=fair_use_status,
        posts_generated=fair_use_details.get("posts_generated", posts_generated),
        median_for_tier=fair_use_details.get("median_for_tier", 0),
        percentile=fair_use_details.get("percentile", 0),
        multiplier=fair_use_details.get("multiplier", 0),
        is_throttled=is_throttled,
        message=status_messages.get(fair_use_status)
    )
    
    return UsageAnalytics(
        current_period=current_period,
        historical=historical,
        projections=projections,
        fair_use=fair_use_info
    )


@router.get(
    "/tier-statistics",
    response_model=TierStatistics,
    summary="Get usage statistics for a plan tier",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_tier_statistics(
    current_user: Annotated[dict, Depends(get_current_user)],
    plan_type: Optional[PlanType] = Query(None, description="Plan type to analyze (defaults to current user's plan)")
) -> TierStatistics:
    """
    Get aggregated usage statistics for a plan tier.
    
    Shows median, mean, and percentile usage across all users on that tier.
    Useful for understanding how your usage compares to others.
    
    Args:
        current_user: Authenticated user (injected)
        plan_type: Plan type to analyze (defaults to user's current plan)
        
    Returns:
        TierStatistics with aggregated usage data
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])
    
    # Get user's plan if not specified
    if not plan_type:
        subscription = await db.subscriptions.find_one({"user_id": user_id})
        if not subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No subscription found"
            )
        plan_type = subscription.get("plan_type")
    
    # Get statistics
    stats = await fair_use_service.get_usage_statistics(plan_type)
    
    return TierStatistics(
        plan_type=plan_type,
        median=stats["median"],
        mean=stats["mean"],
        p75=stats["p75"],
        p90=stats["p90"],
        p95=stats["p95"],
        sample_size=stats["count"]
    )


@router.get(
    "/usage-spike-check",
    response_model=dict,
    summary="Check for unusual usage spikes",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def check_usage_spike(
    current_user: Annotated[dict, Depends(get_current_user)],
    organization_id: Optional[str] = Query(None, description="Organization ID to check"),
    hours: int = Query(24, ge=1, le=168, description="Time window in hours (1-168)")
) -> dict:
    """
    Check for unusual usage spikes that might indicate issues.
    
    Compares recent usage to historical averages to detect anomalies.
    
    Args:
        current_user: Authenticated user (injected)
        organization_id: Optional organization ID
        hours: Time window to check (default: 24 hours)
        
    Returns:
        Dict with spike detection results
    """
    user_id = str(current_user["_id"])
    
    is_spike, details = await fair_use_service.detect_usage_spike(
        user_id,
        organization_id,
        hours
    )
    
    return {
        "is_spike": is_spike,
        "message": (
            f"Unusual usage spike detected: {details['posts_in_window']} posts in {hours} hours "
            f"(expected: {details['expected_in_window']:.1f})"
            if is_spike
            else f"No unusual spike detected. {details['posts_in_window']} posts in {hours} hours is within normal ranges."
        ),
        "details": details
    }
