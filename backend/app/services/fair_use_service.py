# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Fair Use Monitoring Service for unlimited plans."""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from enum import Enum

from bson import ObjectId

from app.db.mongodb import get_database
from app.models.billing import PyObjectId
from app.schemas.billing import PlanType, SubscriptionStatus

logger = logging.getLogger(__name__)


class FairUseStatus(str, Enum):
    """Fair use status levels."""
    NORMAL = "normal"  # Below 1.5x median
    ELEVATED = "elevated"  # 1.5x - 2x median
    WARNING = "warning"  # 2x - 3x median
    RESTRICTED = "restricted"  # Above 3x median (throttled)


class FairUseThresholds:
    """Thresholds for fair use monitoring."""
    ELEVATED_MULTIPLIER = 1.5  # 1.5x median = elevated usage
    WARNING_MULTIPLIER = 2.0  # 2x median = warning state
    RESTRICTION_MULTIPLIER = 3.0  # 3x median = restricted (throttled)
    DAILY_SPIKE_MULTIPLIER = 5.0  # 5x daily average = suspicious spike


class FairUseService:
    """
    Service for monitoring and enforcing fair use policies on unlimited plans.

    Features:
    - Track usage patterns per plan tier
    - Calculate usage percentiles and medians
    - Detect outliers (>2x median usage)
    - Auto-throttle excessive users (>3x median)
    - Generate warning notifications
    - Provide usage analytics for transparency
    """

    def __init__(self):
        """Initialize fair use service."""
        self._db = None
        self._subscriptions_collection = None
        self._usage_records_collection = None

    @property
    def db(self):
        """Lazy initialization of database connection."""
        if self._db is None:
            self._db = get_database()
        return self._db

    @property
    def subscriptions_collection(self):
        """Lazy initialization of subscriptions collection."""
        if self._subscriptions_collection is None:
            self._subscriptions_collection = self.db.subscriptions
        return self._subscriptions_collection

    @property
    def usage_records_collection(self):
        """Lazy initialization of usage records collection."""
        if self._usage_records_collection is None:
            self._usage_records_collection = self.db.usage_records
        return self._usage_records_collection

    async def get_usage_statistics(
        self,
        plan_type: PlanType,
        period_days: int = 30
    ) -> Dict[str, float]:
        """
        Get usage statistics for a plan tier over a period.

        Args:
            plan_type: Plan type to analyze (e.g., BUSINESS, AGENCY)
            period_days: Number of days to analyze (default: 30)

        Returns:
            Dict with median, mean, p75, p90, p95 usage values
        """
        cutoff_date = datetime.utcnow() - timedelta(days=period_days)

        # Get all active subscriptions for this plan with unlimited posts
        pipeline = [
            {
                "$match": {
                    "plan_type": plan_type,
                    "status": SubscriptionStatus.ACTIVE,
                    "posts_limit": -1,  # Unlimited plans only
                    "billing_cycle_start": {"$gte": cutoff_date}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "usage_values": {"$push": "$posts_generated"},
                    "count": {"$sum": 1}
                }
            }
        ]

        result = await self.subscriptions_collection.aggregate(pipeline).to_list(1)

        if not result or not result[0].get("usage_values"):
            return {
                "median": 0,
                "mean": 0,
                "p75": 0,
                "p90": 0,
                "p95": 0,
                "count": 0
            }

        usage_values = sorted(result[0]["usage_values"])
        count = len(usage_values)

        def percentile(data: List[int], p: float) -> float:
            """Calculate percentile from sorted data."""
            if not data:
                return 0
            k = (len(data) - 1) * p
            f = int(k)
            c = f + 1 if c < len(data) else f
            return data[f] + (k - f) * (data[c] - data[f])

        return {
            "median": percentile(usage_values, 0.5),
            "mean": sum(usage_values) / count if count > 0 else 0,
            "p75": percentile(usage_values, 0.75),
            "p90": percentile(usage_values, 0.90),
            "p95": percentile(usage_values, 0.95),
            "count": count
        }

    async def check_fair_use_status(
        self,
        user_id: str,
        organization_id: Optional[str] = None
    ) -> Tuple[FairUseStatus, Dict[str, any]]:
        """
        Check fair use status for a user or organization.

        Args:
            user_id: User ID to check
            organization_id: Optional organization ID

        Returns:
            Tuple of (FairUseStatus, details dict)
        """
        # Get subscription
        query = {"user_id": PyObjectId(user_id)}
        if organization_id:
            query["organization_id"] = PyObjectId(organization_id)

        subscription = await self.subscriptions_collection.find_one(query)

        if not subscription:
            return FairUseStatus.NORMAL, {
                "reason": "No subscription found",
                "posts_generated": 0,
                "median_for_tier": 0,
                "percentile": 0
            }

        # Only check unlimited plans
        if subscription.get("posts_limit", 0) != -1:
            return FairUseStatus.NORMAL, {
                "reason": "Not on unlimited plan",
                "posts_generated": subscription.get("posts_generated", 0),
                "posts_limit": subscription.get("posts_limit", 0)
            }

        plan_type = subscription["plan_type"]
        posts_generated = subscription.get("posts_generated", 0)

        # Get tier statistics
        stats = await self.get_usage_statistics(plan_type)
        median = stats["median"]

        if median == 0:
            # Not enough data yet
            return FairUseStatus.NORMAL, {
                "reason": "Insufficient data for tier analysis",
                "posts_generated": posts_generated,
                "median_for_tier": 0,
                "percentile": 0
            }

        # Calculate multiplier
        multiplier = posts_generated / median if median > 0 else 0

        # Determine status
        if multiplier < FairUseThresholds.ELEVATED_MULTIPLIER:
            status = FairUseStatus.NORMAL
        elif multiplier < FairUseThresholds.WARNING_MULTIPLIER:
            status = FairUseStatus.ELEVATED
        elif multiplier < FairUseThresholds.RESTRICTION_MULTIPLIER:
            status = FairUseStatus.WARNING
        else:
            status = FairUseStatus.RESTRICTED

        # Calculate percentile (approximate)
        percentile = 0
        for i, value in enumerate(sorted([s for s in [posts_generated, stats["median"], stats["p75"], stats["p90"], stats["p95"]]])):
            if value == posts_generated:
                if posts_generated < stats["median"]:
                    percentile = 25
                elif posts_generated < stats["p75"]:
                    percentile = 50
                elif posts_generated < stats["p90"]:
                    percentile = 75
                elif posts_generated < stats["p95"]:
                    percentile = 90
                else:
                    percentile = 95
                break

        details = {
            "posts_generated": posts_generated,
            "median_for_tier": median,
            "mean_for_tier": stats["mean"],
            "p75": stats["p75"],
            "p90": stats["p90"],
            "p95": stats["p95"],
            "multiplier": round(multiplier, 2),
            "percentile": percentile,
            "tier_sample_size": stats["count"]
        }

        logger.info(
            f"Fair use check: user={user_id}, org={organization_id}, "
            f"status={status}, multiplier={multiplier:.2f}x"
        )

        return status, details

    async def should_throttle(
        self,
        user_id: str,
        organization_id: Optional[str] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if a user should be throttled due to excessive usage.

        Args:
            user_id: User ID to check
            organization_id: Optional organization ID

        Returns:
            Tuple of (should_throttle: bool, reason: Optional[str])
        """
        status, details = await self.check_fair_use_status(user_id, organization_id)

        if status == FairUseStatus.RESTRICTED:
            return True, (
                f"Usage exceeds fair use policy. "
                f"You've generated {details['posts_generated']} posts "
                f"(median for your tier: {details['median_for_tier']:.0f}). "
                f"Please contact support to discuss your needs."
            )

        return False, None

    async def detect_usage_spike(
        self,
        user_id: str,
        organization_id: Optional[str] = None,
        hours: int = 24
    ) -> Tuple[bool, Dict[str, any]]:
        """
        Detect unusual usage spikes that might indicate abuse.

        Args:
            user_id: User ID to check
            organization_id: Optional organization ID
            hours: Time window to check (default: 24 hours)

        Returns:
            Tuple of (is_spike: bool, details: dict)
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)

        # Get usage in the last N hours
        pipeline = [
            {
                "$match": {
                    "user_id": PyObjectId(user_id),
                    "created_at": {"$gte": cutoff}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total_posts": {"$sum": "$posts_count"},
                    "total_words": {"$sum": "$words_count"}
                }
            }
        ]

        if organization_id:
            pipeline[0]["$match"]["organization_id"] = PyObjectId(organization_id)

        result = await self.usage_records_collection.aggregate(pipeline).to_list(1)

        if not result:
            return False, {"posts_in_window": 0, "hours": hours}

        posts_in_window = result[0].get("total_posts", 0)

        # Get subscription to check average daily usage
        query = {"user_id": PyObjectId(user_id)}
        if organization_id:
            query["organization_id"] = PyObjectId(organization_id)

        subscription = await self.subscriptions_collection.find_one(query)

        if not subscription:
            return False, {"posts_in_window": posts_in_window, "hours": hours}

        # Calculate expected daily rate
        cycle_start = subscription.get("billing_cycle_start")
        if not cycle_start:
            return False, {"posts_in_window": posts_in_window, "hours": hours}

        days_in_cycle = (datetime.utcnow() - cycle_start).days or 1
        total_posts = subscription.get("posts_generated", 0)
        daily_average = total_posts / days_in_cycle

        # Expected posts in this time window
        expected_posts = daily_average * (hours / 24)

        # Check if spike is > 5x expected
        is_spike = posts_in_window > (expected_posts * FairUseThresholds.DAILY_SPIKE_MULTIPLIER)

        details = {
            "posts_in_window": posts_in_window,
            "hours": hours,
            "daily_average": round(daily_average, 1),
            "expected_in_window": round(expected_posts, 1),
            "multiplier": round(posts_in_window / expected_posts, 2) if expected_posts > 0 else 0
        }

        if is_spike:
            logger.warning(
                f"Usage spike detected: user={user_id}, org={organization_id}, "
                f"posts_in_{hours}h={posts_in_window}, expected={expected_posts:.1f}"
            )

        return is_spike, details

    async def get_users_exceeding_threshold(
        self,
        plan_type: PlanType,
        threshold_multiplier: float = 2.0
    ) -> List[Dict[str, any]]:
        """
        Get all users exceeding a usage threshold for their tier.

        Args:
            plan_type: Plan type to check
            threshold_multiplier: Multiplier of median (e.g., 2.0 = 2x median)

        Returns:
            List of user dicts with subscription and usage details
        """
        stats = await self.get_usage_statistics(plan_type)
        threshold = stats["median"] * threshold_multiplier

        if threshold == 0:
            return []

        # Find users exceeding threshold
        pipeline = [
            {
                "$match": {
                    "plan_type": plan_type,
                    "status": SubscriptionStatus.ACTIVE,
                    "posts_limit": -1,  # Unlimited plans only
                    "posts_generated": {"$gte": threshold}
                }
            },
            {
                "$project": {
                    "user_id": 1,
                    "organization_id": 1,
                    "posts_generated": 1,
                    "billing_cycle_start": 1,
                    "multiplier": {
                        "$divide": ["$posts_generated", stats["median"]]
                    }
                }
            },
            {
                "$sort": {"multiplier": -1}
            }
        ]

        results = await self.subscriptions_collection.aggregate(pipeline).to_list(None)

        logger.info(
            f"Found {len(results)} users exceeding {threshold_multiplier}x threshold "
            f"for {plan_type} (threshold: {threshold:.0f} posts)"
        )

        return results


# Singleton instance
fair_use_service = FairUseService()
