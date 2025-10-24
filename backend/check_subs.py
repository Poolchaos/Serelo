# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""Quick script to check subscriptions in the database."""
from pymongo import MongoClient
from app.core.config import settings

client = MongoClient(settings.MONGODB_URL)
db = client.serelo

subs = list(db.subscriptions.find({}))
print(f'Found {len(subs)} subscriptions')
for s in subs:
    print(f'User: {s.get("user_id")}, Plan: {s.get("plan_type")}, Posts Used: {s.get("posts_used")}/{s.get("posts_limit")}')
