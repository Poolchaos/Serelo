# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Quick verification script to test core functionality without Docker."""
from app.core.security import hash_password, verify_password, create_access_token, decode_token

# Test password hashing
print("🔐 Testing password hashing...")
password = "SecurePass123!"
hashed = hash_password(password)
print(f"✅ Password hashed: {hashed[:20]}...")
assert verify_password(password, hashed)
print("✅ Password verification works")

# Test JWT token generation
print("\n🎫 Testing JWT tokens...")
data = {"sub": "user123", "email": "test@example.com"}
token = create_access_token(data)
print(f"✅ Token generated: {token[:50]}...")

# Test token decoding
payload = decode_token(token)
assert payload["sub"] == "user123"
assert payload["email"] == "test@example.com"
print("✅ Token decoding works")

print("\n✅ All core security utilities working correctly!")
print("\n📝 Next steps:")
print("   1. Start Docker Desktop")
print("   2. Run: docker-compose up -d --build")
print("   3. Visit: http://localhost:8000/docs")
print("   4. Run tests: docker-compose exec api pytest")
