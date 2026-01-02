# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Database seeding script for E2E testing.

Creates test users and initial data for running E2E tests.
Run this script after starting the Docker containers to populate the test database.
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the path
sys.path.insert(0, str(Path(__file__).parent))

from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from datetime import datetime, timedelta
from bson import ObjectId
from decimal import Decimal

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# MongoDB connection - use environment variable or default to localhost
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "serelo_db")


async def seed_test_users():
    """Create test users for E2E testing."""
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    print("🌱 Starting database seeding...")

    # Test users to create - one for each plan tier
    test_users = [
        {
            "email": "test@example.com",  # Main E2E test account
            "password": "password123",
            "first_name": "Test",
            "last_name": "User",
            "is_verified": True,
            "plan_type": "pro",  # Pro plan for E2E testing (150 posts/month)
        },
        {
            "email": "free@example.com",
            "password": "password123",
            "first_name": "Free",
            "last_name": "User",
            "is_verified": True,
            "plan_type": "free",
        },
        {
            "email": "starter@example.com",
            "password": "password123",
            "first_name": "Starter",
            "last_name": "User",
            "is_verified": True,
            "plan_type": "starter",
        },
        {
            "email": "pro@example.com",
            "password": "password123",
            "first_name": "Pro",
            "last_name": "User",
            "is_verified": True,
            "plan_type": "pro",
        },
        {
            "email": "business@example.com",
            "password": "password123",
            "first_name": "Business",
            "last_name": "User",
            "is_verified": True,
            "plan_type": "business",
        },
        {
            "email": "enterprise@example.com",
            "password": "password123",
            "first_name": "Enterprise",
            "last_name": "User",
            "is_verified": True,
            "plan_type": "enterprise",
        },
    ]

    users_created = 0
    users_skipped = 0

    for user_data in test_users:
        # Check if user already exists
        existing_user = await db.users.find_one({"email": user_data["email"]})

        if existing_user:
            print(f"⏭️  Skipped: {user_data['email']} (already exists)")
            users_skipped += 1
            continue

        # Hash the password
        hashed_password = pwd_context.hash(user_data["password"])

        # Create user document matching the User model exactly
        user_doc = {
            "_id": ObjectId(),
            "email": user_data["email"],
            "hashed_password": hashed_password,
            "first_name": user_data["first_name"],
            "last_name": user_data["last_name"],
            "plan": "free",
            "is_verified": user_data["is_verified"],
            "verification_token": None,
            "verification_token_expires": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

        # Insert user
        await db.users.insert_one(user_doc)
        print(f"✅ Created: {user_data['email']} (password: {user_data['password']})")
        users_created += 1

    print(f"\n📊 Summary:")
    print(f"   Created: {users_created} users")
    print(f"   Skipped: {users_skipped} users (already existed)")
    print(f"   Total: {len(test_users)} users")

    # Plan configurations matching PLAN_DEFINITIONS (word-based quotas)
    plan_configs = {
        "free": {
            "words_limit": 10000,  # 10K words
            "words_used": 0,
            "amount": None,
            "paystack_plan_code": None,
        },
        "starter": {
            "words_limit": 75000,  # 75K words
            "words_used": 7500,  # ~5 posts worth
            "amount": "399.00",
            "paystack_plan_code": "PLN_wji3yk722495nu4",
        },
        "pro": {
            "words_limit": 300000,  # 300K words
            "words_used": 22500,  # ~15 posts worth
            "amount": "999.00",
            "paystack_plan_code": "PLN_0204dphkwgu6umd",
        },
        "business": {
            "words_limit": 1000000,  # 1M words
            "words_used": 75000,  # ~50 posts worth
            "amount": "1999.00",
            "paystack_plan_code": "PLN_a5tis9hr0bio7ck",
        },
        "enterprise": {
            "words_limit": -1,  # Unlimited
            "words_used": 150000,  # ~100 posts worth
            "amount": "3999.00",
            "paystack_plan_code": "PLN_u2ybd8cj1itdwq5",
        },
    }

    # Create subscriptions for all test users
    print("\n📋 Creating subscriptions for test users...")
    for user_data in test_users:
        user = await db.users.find_one({"email": user_data["email"]})
        if not user:
            continue

        plan_type = user_data["plan_type"]
        plan_config = plan_configs[plan_type]

        # Check if subscription already exists
        existing_subscription = await db.subscriptions.find_one({
            "user_id": user["_id"]
        })

        if existing_subscription:
            print(f"⏭️  Subscription exists for {user_data['email']} ({plan_type})")
            continue

        # Create subscription
        subscription_doc = {
            "_id": ObjectId(),
            "user_id": user["_id"],
            "plan_type": plan_type,
            "status": "active",
            "words_used": plan_config["words_used"],
            "words_limit": plan_config["words_limit"],
            "billing_cycle_start": datetime.utcnow(),
            "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
            "paystack_customer_code": None,
            "paystack_subscription_code": None,
            "paystack_plan_code": plan_config["paystack_plan_code"],
            "amount": plan_config["amount"],
            "currency": "ZAR",
            "next_billing_date": datetime.utcnow() + timedelta(days=30) if plan_config["amount"] else None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "cancelled_at": None,
            "cancellation_reason": None,
        }
        await db.subscriptions.insert_one(subscription_doc)

        price_display = f"R{plan_config['amount']}/mo" if plan_config["amount"] else "Free"
        words_display = "Unlimited" if plan_config["words_limit"] == -1 else f"{plan_config['words_limit']:,} words"
        print(f"✅ Created {plan_type.upper()} subscription for {user_data['email']} ({price_display}, {words_display})")

    # Create default organization for test@example.com user (for E2E tests)
    await create_test_organization(db)

    client.close()
    print("\n✨ Database seeding completed!")


async def create_test_organization(db):
    """Create a default organization for the main E2E test user."""
    print("\n🏢 Creating test organization...")

    # Find test@example.com user
    test_user = await db.users.find_one({"email": "test@example.com"})
    if not test_user:
        print("⚠️  Test user (test@example.com) not found, skipping organization creation")
        return

    test_user_id = test_user["_id"]

    # Check if organization already exists
    existing_org = await db.organizations.find_one({"slug": "test-org"})
    if existing_org:
        print("ℹ️  Test organization already exists, skipping...")
        return

    # Create organization
    org_doc = {
        "name": "Test Organization",
        "slug": "test-org",
        "plan": "pro",
        "createdBy": test_user_id,
        "defaultRole": "writer",
        "stripeCustomerId": None,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
    }
    result = await db.organizations.insert_one(org_doc)
    org_id = result.inserted_id

    # Add user as OWNER member
    member_doc = {
        "organizationId": org_id,
        "userId": test_user_id,
        "role": "owner",
        "assignedProjectIds": [],
        "invitedBy": None,
        "joinedAt": datetime.utcnow(),
    }
    await db.organization_members.insert_one(member_doc)

    print(f"✅ Created 'Test Organization' with test@example.com as owner")


async def clear_test_data():
    """Clear all test data (use with caution!)"""
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    print("🗑️  Clearing test data...")

    # Delete test users
    test_emails = ["free@example.com", "starter@example.com", "pro@example.com", "business@example.com", "enterprise@example.com"]
    result = await db.users.delete_many({
        "email": {"$in": test_emails}
    })
    print(f"   Deleted {result.deleted_count} test users")

    # Delete their projects
    test_users = await db.users.find({"email": {"$in": test_emails}}).to_list(length=None)
    test_user_ids = [user["_id"] for user in test_users]

    result = await db.projects.delete_many({"userId": {"$in": test_user_ids}})
    print(f"   Deleted {result.deleted_count} test projects")

    # Delete their subscriptions
    result = await db.subscriptions.delete_many({"user_id": {"$in": test_user_ids}})
    print(f"   Deleted {result.deleted_count} test subscriptions")

    client.close()
    print("✨ Test data cleared!")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--clear":
        asyncio.run(clear_test_data())
    else:
        asyncio.run(seed_test_users())
        print("\n💡 Tip: Run with --clear to remove all test data")
