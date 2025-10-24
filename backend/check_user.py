# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Quick script to check if test user exists and can authenticate."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

MONGODB_URL = "mongodb://localhost:27017"
MONGODB_DB_NAME = "serelo_db"


async def check_user():
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    # Find the test user
    user = await db.users.find_one({"email": "test@example.com"})

    if not user:
        print("❌ User not found in database!")
        return

    print("✅ User found in database:")
    print(f"   Email: {user.get('email')}")
    print(f"   Has hashed_password: {bool(user.get('hashed_password'))}")
    print(f"   is_verified: {user.get('is_verified')}")
    print(f"   first_name: {user.get('first_name')}")
    print(f"   last_name: {user.get('last_name')}")
    print(f"   Fields: {list(user.keys())}")

    # Test password verification
    test_password = "password123"
    hashed = user.get('hashed_password')

    if hashed:
        is_valid = pwd_context.verify(test_password, hashed)
        print(f"\n🔐 Password verification test:")
        print(f"   Testing password: '{test_password}'")
        print(f"   Result: {'✅ VALID' if is_valid else '❌ INVALID'}")

    client.close()


if __name__ == "__main__":
    asyncio.run(check_user())
