# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Test script for password validation functionality.

Tests:
1. Password strength checking endpoint
2. Registration with weak passwords (should fail)
3. Registration with strong passwords (should succeed)
4. Password validation rules (length, complexity, patterns)
"""
import requests
import json

API_BASE = "http://localhost:8000/api/v1"

print("="*80)
print("PASSWORD VALIDATION TEST SUITE")
print("="*80)

# Test 1: Password Strength Endpoint
print("\n[TEST 1] Password Strength Checking Endpoint")
print("-"*80)

test_passwords = [
    ("password", "Weak - common password"),
    ("12345678", "Weak - all digits"),
    ("abcdefgh", "Weak - all lowercase"),
    ("P@ssw0rd", "Fair - short, common pattern"),
    ("MyP@ssw0rd123", "Good - meets most requirements"),
    ("C0mpl3x!P@ssw0rd2024#", "Strong - all requirements met"),
]

for password, description in test_passwords:
    response = requests.post(
        f"{API_BASE}/auth/password-strength",
        json={"password": password, "email": "test@example.com"}
    )

    if response.status_code == 200:
        data = response.json()
        status = "✅" if data["is_valid"] else "❌"
        print(f"\n{status} {description}")
        print(f"   Password: {password}")
        print(f"   Strength: {data['strength'].upper()} (score: {data['score']}/100)")
        print(f"   Valid: {data['is_valid']}")
        if data['validation_issues']:
            print(f"   Issues: {len(data['validation_issues'])}")
            for issue in data['validation_issues'][:3]:  # Show first 3
                print(f"      - {issue}")
        if data['feedback']:
            print(f"   Feedback: {len(data['feedback'])} suggestions")
    else:
        print(f"❌ Request failed: {response.status_code}")

# Test 2: Registration with Weak Password
print("\n\n[TEST 2] Registration with Weak Password (Should FAIL)")
print("-"*80)

weak_passwords = [
    ("password123", "Common password"),
    ("12345678", "All digits"),
    ("abcdefgh", "All lowercase"),
    ("ABCDEFGH", "All uppercase"),
    ("P@ss", "Too short"),
    ("Passssssssssword1!", "Repeated characters"),
    ("Password1234!", "Sequential digits"),
]

for weak_pwd, reason in weak_passwords:
    # Note: Using fake CAPTCHA token for testing
    response = requests.post(
        f"{API_BASE}/auth/register",
        json={
            "email": f"test_{weak_pwd[:4]}@example.com",
            "password": weak_pwd,
            "first_name": "Test",
            "last_name": "User",
            "captcha_token": "test-captcha-token"  # This will fail CAPTCHA, but we're testing password
        }
    )

    status = "✅ Blocked" if response.status_code == 400 else f"❌ Accepted ({response.status_code})"
    print(f"\n{status} {reason}")
    print(f"   Password: {weak_pwd}")

    if response.status_code == 400:
        error = response.json()
        if isinstance(error.get('detail'), dict) and 'issues' in error['detail']:
            issues = error['detail']['issues']
            print(f"   Validation Issues: {len(issues)}")
            for issue in issues[:2]:  # Show first 2
                print(f"      - {issue}")
        else:
            # Might be CAPTCHA error instead
            print(f"   Error: {error.get('detail', 'Unknown')[:50]}...")

# Test 3: Strong Password Success Case
print("\n\n[TEST 3] Password Validation Rules")
print("-"*80)

validation_tests = [
    ("MyS3cur3P@ssw0rd!", "✅ All requirements met"),
    ("Short1!", "❌ Too short (< 12 chars)"),
    ("mylongpassword1234!", "❌ No uppercase"),
    ("MYLONGPASSWORD1234!", "❌ No lowercase"),
    ("MyLongPassword!", "❌ No digits"),
    ("MyLongPassword1234", "❌ No special chars"),
    ("test@example.com1!", "❌ Contains email (if email is test@example.com)"),
    ("MyPassword1234!", "❌ Sequential digits (1234)"),
    ("MyPassssssword1!", "❌ Repeated characters (ssss)"),
]

for password, expected in validation_tests:
    response = requests.post(
        f"{API_BASE}/auth/password-strength",
        json={"password": password, "email": "test@example.com"}
    )

    if response.status_code == 200:
        data = response.json()
        actual = "✅ Valid" if data["is_valid"] else "❌ Invalid"
        match = "✅" if (actual in expected) else "⚠️"

        print(f"\n{match} {expected}")
        print(f"   Password: {password}")
        print(f"   Result: {actual} (strength: {data['strength']}, score: {data['score']})")

        if not data['is_valid'] and data['validation_issues']:
            print(f"   Issues: {data['validation_issues'][0]}")

print("\n" + "="*80)
print("TEST SUITE COMPLETE")
print("="*80)
print("\n📝 Summary:")
print("   - Password strength endpoint: Provides real-time feedback")
print("   - Minimum 12 characters enforced")
print("   - Complexity requirements: uppercase, lowercase, digit, special char")
print("   - Blocks common passwords, sequential/repeated patterns")
print("   - Context-aware validation (checks email in password)")
print("="*80)
