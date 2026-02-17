# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Multi-Currency Pricing Setup Script

This script sets up proper pricing for multiple currencies.
Run this to create/update subscription plans with correct pricing.

Usage:
    python setup_pricing.py --currency USD
    python setup_pricing.py --currency ZAR
    python setup_pricing.py --all
"""

import asyncio
import argparse
from decimal import Decimal
from app.core.database import get_db
from app.models.subscription import SubscriptionPlan
from sqlalchemy import select, update

# Pricing data by currency
PRICING_DATA = {
    "USD": {
        "free": {"price": Decimal("0.00"), "name": "Free"},
        "starter": {"price": Decimal("19.00"), "name": "Starter"},
        "pro": {"price": Decimal("49.00"), "name": "Pro"},
        "business": {"price": Decimal("99.00"), "name": "Business"},
        "enterprise": {"price": Decimal("199.00"), "name": "Enterprise"},
    },
    "ZAR": {
        "free": {"price": Decimal("0.00"), "name": "Free"},
        "starter": {"price": Decimal("399.00"), "name": "Starter"},
        "pro": {"price": Decimal("999.00"), "name": "Pro"},
        "business": {"price": Decimal("1999.00"), "name": "Business"},
        "enterprise": {"price": Decimal("3999.00"), "name": "Enterprise"},
    },
    "EUR": {
        "free": {"price": Decimal("0.00"), "name": "Free"},
        "starter": {"price": Decimal("17.00"), "name": "Starter"},
        "pro": {"price": Decimal("44.00"), "name": "Pro"},
        "business": {"price": Decimal("89.00"), "name": "Business"},
        "enterprise": {"price": Decimal("179.00"), "name": "Enterprise"},
    },
    "GBP": {
        "free": {"price": Decimal("0.00"), "name": "Free"},
        "starter": {"price": Decimal("15.00"), "name": "Starter"},
        "pro": {"price": Decimal("39.00"), "name": "Pro"},
        "business": {"price": Decimal("79.00"), "name": "Business"},
        "enterprise": {"price": Decimal("159.00"), "name": "Enterprise"},
    },
}

# Plan metadata (currency-independent) - Word-based quotas
PLAN_METADATA = {
    "free": {
        "word_limit": 10000,  # 10K words lifetime cap
        "max_users": 1,
        "features": [
            "10,000 words free (lifetime)",
            "Basic AI content generation",
            "1 brand voice preset",
            "Core system templates",
            "Markdown export",
            "Community support"
        ],
        "is_popular": False
    },
    "starter": {
        "word_limit": 75000,  # 75K words (~50 posts)
        "max_users": 1,
        "features": [
            "75,000 words per month (~50 posts)",
            "AI content & social post generation",
            "1 brand voice preset",
            "20+ system templates + 5 custom",
            "Bulk CSV generation (up to 100 posts)",
            "WordPress publishing (5 sites)",
            "HTML & ZIP export",
            "Email support"
        ],
        "is_popular": True
    },
    "pro": {
        "word_limit": 300000,  # 300K words (~150 posts)
        "max_users": 1,
        "features": [
            "300,000 words per month (~150 posts)",
            "Advanced AI content generation",
            "3 brand voice presets",
            "25 custom templates",
            "Bulk generation (up to 500 posts)",
            "Social media publishing & scheduling",
            "WordPress publishing (20 sites)",
            "Usage analytics",
            "White-label exports",
            "Priority support"
        ],
        "is_popular": False
    },
    "business": {
        "word_limit": 1000000,  # 1M words (~500 posts)
        "max_users": 5,
        "features": [
            "1,000,000 words per month (~500 posts)",
            "Up to 5 team members",
            "Unlimited brand voice presets",
            "100 custom templates",
            "Bulk generation (up to 1,000 posts)",
            "Social media publishing & scheduling",
            "Unlimited WordPress sites",
            "Usage analytics",
            "White-label exports",
            "Priority support"
        ],
        "is_popular": False
    },
    "enterprise": {
        "word_limit": -1,  # Unlimited
        "max_users": -1,   # Unlimited
        "features": [
            "Unlimited words",
            "Unlimited team members",
            "Unlimited brand voice presets",
            "Unlimited custom templates",
            "White-label branding & custom domain",
            "Client management & isolated workspaces",
            "Advanced usage analytics",
            "Dedicated Customer Success Manager",
            "Priority support"
        ],
        "is_popular": False
    }
}


async def update_pricing(currency: str):
    """Update pricing for a specific currency"""
    if currency not in PRICING_DATA:
        print(f"Error: Currency {currency} not supported")
        return

    print(f"\nUpdating pricing for {currency}...")
    async for db in get_db():
        try:
            for plan_type, pricing in PRICING_DATA[currency].items():
                metadata = PLAN_METADATA[plan_type]

                # Check if plan exists
                result = await db.execute(
                    select(SubscriptionPlan).where(
                        SubscriptionPlan.plan_type == plan_type
                    )
                )
                plan = result.scalar_one_or_none()

                if plan:
                    # Update existing plan
                    await db.execute(
                        update(SubscriptionPlan)
                        .where(SubscriptionPlan.plan_type == plan_type)
                        .values(
                            price=pricing["price"],
                            currency=currency,
                            name=pricing["name"],
                            **metadata
                        )
                    )
                    print(f"✓ Updated {plan_type}: {pricing['name']} - {currency} {pricing['price']}")
                else:
                    # Create new plan
                    plan = SubscriptionPlan(
                        plan_type=plan_type,
                        name=pricing["name"],
                        price=pricing["price"],
                        currency=currency,
                        **metadata
                    )
                    db.add(plan)
                    print(f"✓ Created {plan_type}: {pricing['name']} - {currency} {pricing['price']}")

            await db.commit()
            print(f"\n✓ Successfully updated all plans for {currency}")

        except Exception as e:
            await db.rollback()
            print(f"✗ Error updating pricing: {e}")
            raise


async def show_current_pricing():
    """Display current pricing from database"""
    print("\nCurrent Pricing in Database:")
    print("-" * 80)
    print(f"{'Plan Type':<15} {'Name':<15} {'Price':<12} {'Currency':<10} {'Word Limit':<12}")
    print("-" * 80)

    async for db in get_db():
        result = await db.execute(
            select(SubscriptionPlan).order_by(SubscriptionPlan.price)
        )
        plans = result.scalars().all()

        for plan in plans:
            word_limit_display = "Unlimited" if plan.word_limit == -1 else f"{plan.word_limit:,}"
            print(f"{plan.plan_type:<15} {plan.name:<15} {plan.price:<12.2f} {plan.currency:<10} {word_limit_display:<12}")

    print("-" * 80)


async def main():
    parser = argparse.ArgumentParser(description="Setup multi-currency pricing")
    parser.add_argument(
        "--currency",
        choices=["USD", "ZAR", "EUR", "GBP"],
        help="Currency to update"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Update all currencies"
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show current pricing"
    )

    args = parser.parse_args()

    if args.show:
        await show_current_pricing()
        return

    if args.all:
        for currency in PRICING_DATA.keys():
            await update_pricing(currency)
    elif args.currency:
        await update_pricing(args.currency)
    else:
        print("Error: Please specify --currency, --all, or --show")
        parser.print_help()
        return

    # Show updated pricing
    await show_current_pricing()


if __name__ == "__main__":
    asyncio.run(main())
