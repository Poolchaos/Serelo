# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Diagnostic script to check JWT token issues in production."""
import os
import sys
from jwt.exceptions import PyJWTError
import jwt as jwt_module

def diagnose_jwt_token(token: str):
    """Diagnose JWT token issues."""
    print("=" * 80)
    print("JWT TOKEN DIAGNOSTIC")
    print("=" * 80)

    # Try to decode without verification first
    print("\n1. Decoding token WITHOUT verification:")
    try:
        unverified = jwt_module.decode(token, options={"verify_signature": False}, algorithms=["HS256"])
        print(f"   ✓ Token structure is valid")
        print(f"   Payload: {unverified}")
        print(f"   'sub' field: {unverified.get('sub')}")
        print(f"   'type' field: {unverified.get('type')}")
        print(f"   'exp' field: {unverified.get('exp')}")
    except Exception as e:
        print(f"   ✗ ERROR: {e}")
        return

    # Check if JWT_SECRET_KEY is set
    print("\n2. Checking JWT_SECRET_KEY:")
    jwt_secret = os.getenv("JWT_SECRET_KEY")
    if jwt_secret:
        print(f"   ✓ JWT_SECRET_KEY is set (length: {len(jwt_secret)})")
        print(f"   First 10 chars: {jwt_secret[:10]}...")
    else:
        print("   ✗ JWT_SECRET_KEY is NOT set!")
        return

    # Try to decode with verification
    print("\n3. Decoding token WITH verification:")
    try:
        algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        payload = jwt_module.decode(token, jwt_secret, algorithms=[algorithm])
        print(f"   ✓ Token verification successful")
        print(f"   Payload: {payload}")

        # Check critical fields
        sub = payload.get("sub")
        if sub:
            print(f"   ✓ 'sub' field exists: {sub}")
            if sub == "None" or sub is None:
                print("   ✗ WARNING: 'sub' is None!")
        else:
            print("   ✗ 'sub' field is MISSING!")

    except JWTError as e:
        print(f"   ✗ Verification FAILED: {e}")
        print("   This means the token was created with a different secret key!")
    except Exception as e:
        print(f"   ✗ ERROR: {e}")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python diagnose_jwt.py <JWT_TOKEN>")
        print("\nExample:")
        print('  python diagnose_jwt.py "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."')
        sys.exit(1)

    token = sys.argv[1]
    diagnose_jwt_token(token)
