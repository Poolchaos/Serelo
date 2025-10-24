# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""Create subscriptions for users who don't have one."""
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime, timedelta
from app.core.config import settings

client = MongoClient(settings.MONGODB_URL)
db = client.serelo

# Get all users
users = list(db.users.find({}))
print(f"Found {len(users)} users")

for user in users:
    user_id = user["_id"]
    email = user.get("email", "unknown")

    # Check if subscription exists
    existing_sub = db.subscriptions.find_one({"user_id": user_id})

    if existing_sub:
        print(f"✓ {email}: Already has subscription (Plan: {existing_sub.get('plan_type')}, Used: {existing_sub.get('posts_used')}/{existing_sub.get('posts_limit')})")
    else:
        # Create FREE subscription
        subscription_doc = {
            "_id": ObjectId(),
            "user_id": user_id,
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
            "next_billing_date": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "cancelled_at": None,
            "cancellation_reason": None,
        }
        db.subscriptions.insert_one(subscription_doc)
        print(f"✅ {email}: Created FREE subscription (0/10 posts)")

client.close()
print("\n✨ Done!")
