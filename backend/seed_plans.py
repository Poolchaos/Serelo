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
            "AI content & social post generation",
            "1 brand voice preset",
            "20+ system templates + 5 custom",
            "Bulk CSV generation (up to 100 posts)",
            "WordPress publishing (5 sites)",
            "HTML & ZIP export",
            "Email support"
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
            "3 brand voice presets",
            "25 custom templates",
            "Bulk generation (up to 500 posts)",
            "Social media publishing & scheduling",
            "WordPress publishing (20 sites)",
            "Usage analytics",
            "White-label exports",
            "Priority support"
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
            "Unlimited brand voice presets",
            "100 custom templates",
            "Team collaboration (up to 5 users)",
            "Bulk generation (up to 1,000 posts)",
            "Social media publishing & scheduling",
            "Unlimited WordPress sites",
            "Usage analytics",
            "White-label exports",
            "Priority support"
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
            "Unlimited brand voice presets",
            "Unlimited custom templates",
            "Unlimited team members",
            "White-label branding & custom domain",
            "Client management & isolated workspaces",
            "Advanced usage analytics",
            "Dedicated Customer Success Manager",
            "Priority support"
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
