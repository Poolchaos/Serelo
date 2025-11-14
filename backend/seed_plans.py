# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""
Seed Subscription Plans for MongoDB
Creates the 5 subscription tiers with proper pricing
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

# Plan data with word-based quotas
PLANS = [
    {
        "plan_id": "free",
        "name": "Free",
        "price": 0.00,
        "currency": "USD",
        "interval": "month",
        "word_limit": 10000,  # 10K words (~10 posts)
        "max_users": 1,
        "features": [
            "10,000 words per month (~10 posts)",
            "Basic AI content generation",
            "1 brand voice",
            "Community support"
        ],
        "is_popular": False,
        "is_active": True
    },
    {
        "plan_id": "starter",
        "name": "Starter",
        "price": 19.00,
        "currency": "USD",
        "interval": "month",
        "word_limit": 75000,  # 75K words (~50 posts)
        "max_users": 1,
        "features": [
            "75,000 words per month (~50 posts)",
            "AI social post generation",
            "1 brand voice",
            "Basic analytics",
            "20+ content templates",
            "Email support",
            "Save 60% vs hiring writers"
        ],
        "is_popular": True,
        "is_active": True
    },
    {
        "plan_id": "pro",
        "name": "Pro",
        "price": 49.00,
        "currency": "USD",
        "interval": "month",
        "word_limit": 300000,  # 300K words (~150 posts)
        "max_users": 1,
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
        "is_popular": False,
        "is_active": True
    },
    {
        "plan_id": "business",
        "name": "Business",
        "price": 99.00,
        "currency": "USD",
        "interval": "month",
        "word_limit": 600000,  # 600K words (~200+ posts)
        "max_users": 5,
        "features": [
            "600,000 words per month (~200+ posts)",
            "Unlimited brand voices",
            "Team collaboration (5 users)",
            "White-label options",
            "Priority support",
            "Custom integrations",
            "Dedicated account manager",
            "ROI: 12x vs traditional content"
        ],
        "is_popular": False,
        "is_active": True
    },
    {
        "plan_id": "enterprise",
        "name": "Enterprise",
        "price": 199.00,
        "currency": "USD",
        "interval": "month",
        "word_limit": -1,  # Unlimited
        "max_users": -1,  # Unlimited
        "features": [
            "Unlimited words & posts",
            "Unlimited brand voices",
            "Unlimited team members",
            "Custom AI model training",
            "White-label solution",
            "24/7 priority support",
            "Custom integrations",
            "Dedicated account manager",
            "SLA guarantees"
        ],
        "is_popular": False,
        "is_active": True
    }
]

async def seed_plans():
    """Seed subscription plans into MongoDB"""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    plans_collection = db.subscription_plans

    # Delete existing plans
    result = await plans_collection.delete_many({})
    print(f"Deleted {result.deleted_count} existing plans")

    # Insert new plans
    result = await plans_collection.insert_many(PLANS)
    print(f"Inserted {len(result.inserted_ids)} plans:")

    for plan in PLANS:
        print(f"  ✓ {plan['name']} - ${plan['price']}/month - {plan['word_limit']} words")

    # Create indexes
    await plans_collection.create_index("plan_id", unique=True)
    print("\n✓ Created indexes")

    client.close()
    print("\n✅ Plans seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed_plans())
