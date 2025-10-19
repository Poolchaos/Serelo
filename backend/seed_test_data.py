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

    # Test users to create
    test_users = [
        {
            "email": "test@example.com",
            "password": "password123",
            "first_name": "Test",
            "last_name": "User",
            "is_verified": True,
        },
        {
            "email": "admin@example.com",
            "password": "admin123",
            "first_name": "Admin",
            "last_name": "User",
            "is_verified": True,
        },
        {
            "email": "inactive@example.com",
            "password": "password123",
            "first_name": "Inactive",
            "last_name": "User",
            "is_verified": False,
        }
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

    # Create a default project for the test user
    test_user = await db.users.find_one({"email": "test@example.com"})
    if test_user:
        existing_project = await db.projects.find_one({
            "userId": test_user["_id"],
            "name": "Test Project"
        })

        if not existing_project:
            project_doc = {
                "_id": ObjectId(),
                "userId": test_user["_id"],
                "name": "Test Project",
                "description": "Project for E2E testing",
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow(),
            }
            await db.projects.insert_one(project_doc)
            print(f"\n✅ Created default project for test user")

        # Create default subscription for test user (FREE plan)
        existing_subscription = await db.subscriptions.find_one({
            "user_id": test_user["_id"]
        })

        if not existing_subscription:
            subscription_doc = {
                "_id": ObjectId(),
                "user_id": test_user["_id"],
                "plan_type": "free",
                "status": "active",
                "posts_used": 0,
                "posts_limit": 10,
                "billing_cycle_start": datetime.utcnow(),
                "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
                "paystack_customer_code": None,
                "paystack_subscription_code": None,
                "paystack_plan_code": None,
                "amount": None,
                "currency": "ZAR",
                "next_billing_date": None,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "cancelled_at": None,
                "cancellation_reason": None,
            }
            await db.subscriptions.insert_one(subscription_doc)
            print(f"✅ Created FREE subscription for test user")

    # Create subscription for admin user (PRO plan for testing)
    admin_user = await db.users.find_one({"email": "admin@example.com"})
    if admin_user:
        existing_subscription = await db.subscriptions.find_one({
            "user_id": admin_user["_id"]
        })

        if not existing_subscription:
            subscription_doc = {
                "_id": ObjectId(),
                "user_id": admin_user["_id"],
                "plan_type": "pro",
                "status": "active",
                "posts_used": 5,
                "posts_limit": 150,
                "billing_cycle_start": datetime.utcnow(),
                "billing_cycle_end": datetime.utcnow() + timedelta(days=30),
                "paystack_customer_code": None,
                "paystack_subscription_code": None,
                "paystack_plan_code": "PLN_0204dphkwgu6umd",
                "amount": "999.00",
                "currency": "ZAR",
                "next_billing_date": datetime.utcnow() + timedelta(days=30),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "cancelled_at": None,
                "cancellation_reason": None,
            }
            await db.subscriptions.insert_one(subscription_doc)
            print(f"✅ Created PRO subscription for admin user")


    client.close()
    print("\n✨ Database seeding completed!")


async def clear_test_data():
    """Clear all test data (use with caution!)"""
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    print("🗑️  Clearing test data...")

    # Delete test users
    result = await db.users.delete_many({
        "email": {"$in": ["test@example.com", "admin@example.com", "inactive@example.com"]}
    })
    print(f"   Deleted {result.deleted_count} test users")

    # Delete their projects
    test_user_emails = ["test@example.com", "admin@example.com", "inactive@example.com"]
    test_users = await db.users.find({"email": {"$in": test_user_emails}}).to_list(length=None)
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
