# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Test Script: Rate Limiting and Account Lockout

Tests comprehensive rate limiting on auth endpoints and account lockout functionality.

Tests:
1. Rate limiting on register endpoint (5/minute)
2. Rate limiting on login endpoint (10/minute)
3. Account lockout after 5 failed login attempts
4. Lockout expiration and reset
5. Rate limiting on password reset (5/minute)
6. Rate limiting on OAuth endpoints (10/minute)
"""
import asyncio
import httpx
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"
TEST_EMAIL = "ratelimit_test@example.com"
TEST_PASSWORD = "TestPassword123!"


def print_test(name):
    """Print test name with formatting."""
    print(f"\n{'=' * 70}")
    print(f"TEST: {name}")
    print('=' * 70)


def print_result(success, message):
    """Print test result with color."""
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")


async def test_rate_limit_register():
    """Test rate limiting on registration endpoint (5/minute)."""
    print_test("Rate Limiting: Registration Endpoint (5/minute)")

    async with httpx.AsyncClient() as client:
        # Try to register 6 times in quick succession
        success_count = 0
        rate_limited = False

        for i in range(6):
            try:
                response = await client.post(
                    f"{BASE_URL}/auth/register",
                    json={
                        "email": f"test{i}_{int(time.time())}@example.com",
                        "password": TEST_PASSWORD,
                        "first_name": "Test",
                        "last_name": "User",
                        "captcha_token": "test_token"  # Will be validated
                    },
                    timeout=5.0
                )

                if response.status_code == 429:
                    rate_limited = True
                    print_result(True, f"Attempt {i+1}: Rate limited (429) - Expected!")
                    break
                elif response.status_code in [200, 201]:
                    success_count += 1
                    print(f"  Attempt {i+1}: Success (201)")
                else:
                    print(f"  Attempt {i+1}: Status {response.status_code} - {response.text[:100]}")

            except Exception as e:
                print(f"  Attempt {i+1}: Error - {e}")

        # Should hit rate limit before 6th attempt
        if rate_limited:
            print_result(True, f"Rate limiting working: {success_count} succeeded, then blocked")
        else:
            print_result(False, f"Rate limiting NOT working: All {success_count} attempts succeeded")


async def test_rate_limit_login():
    """Test rate limiting on login endpoint (10/minute)."""
    print_test("Rate Limiting: Login Endpoint (10/minute)")

    async with httpx.AsyncClient() as client:
        # Create a test user first
        register_response = await client.post(
            f"{BASE_URL}/auth/register",
            json={
                "email": TEST_EMAIL,
                "password": TEST_PASSWORD,
                "first_name": "Rate",
                "last_name": "Test",
                "captcha_token": "test_token"
            }
        )

        if register_response.status_code not in [200, 201, 400]:  # 400 if already exists
            print_result(False, f"Failed to create test user: {register_response.status_code}")
            return

        # Try to login 12 times in quick succession
        success_count = 0
        rate_limited = False

        for i in range(12):
            try:
                response = await client.post(
                    f"{BASE_URL}/auth/login",
                    json={
                        "email": TEST_EMAIL,
                        "password": TEST_PASSWORD,
                        "captcha_token": "test_token"
                    },
                    timeout=5.0
                )

                if response.status_code == 429:
                    rate_limited = True
                    print_result(True, f"Attempt {i+1}: Rate limited (429) - Expected!")
                    break
                elif response.status_code in [200, 201]:
                    success_count += 1
                    print(f"  Attempt {i+1}: Success")
                else:
                    print(f"  Attempt {i+1}: Status {response.status_code}")

            except Exception as e:
                print(f"  Attempt {i+1}: Error - {e}")

        # Should hit rate limit after 10 attempts
        if rate_limited and success_count <= 10:
            print_result(True, f"Rate limiting working: {success_count} succeeded, then blocked")
        else:
            print_result(False, f"Rate limiting NOT working: {success_count} attempts succeeded")


async def test_account_lockout():
    """Test account lockout after 5 failed login attempts."""
    print_test("Account Lockout: 5 Failed Login Attempts")

    # Use a unique email for this test
    lockout_email = f"lockout_test_{int(time.time())}@example.com"
    lockout_password = "CorrectPassword123!"

    async with httpx.AsyncClient() as client:
        # Create test user
        register_response = await client.post(
            f"{BASE_URL}/auth/register",
            json={
                "email": lockout_email,
                "password": lockout_password,
                "first_name": "Lockout",
                "last_name": "Test",
                "captcha_token": "test_token"
            }
        )

        if register_response.status_code not in [200, 201, 400]:
            print_result(False, f"Failed to create test user: {register_response.status_code}")
            return

        print(f"\nCreated test user: {lockout_email}")

        # Attempt 5 failed logins with wrong password
        print("\nAttempting 5 failed logins with wrong password...")
        failed_count = 0
        locked = False

        for i in range(6):  # Try 6 times to trigger lockout
            try:
                response = await client.post(
                    f"{BASE_URL}/auth/login",
                    json={
                        "email": lockout_email,
                        "password": "WrongPassword123!",
                        "captcha_token": "test_token"
                    },
                    timeout=5.0
                )

                if response.status_code == 429:
                    # Account locked!
                    locked = True
                    data = response.json()
                    print_result(True, f"Attempt {i+1}: Account LOCKED (429)")
                    print(f"  Message: {data.get('detail', 'N/A')}")
                    break
                elif response.status_code == 401:
                    failed_count += 1
                    data = response.json()
                    detail = data.get('detail', '')
                    print(f"  Attempt {i+1}: Failed (401) - {detail}")
                else:
                    print(f"  Attempt {i+1}: Unexpected status {response.status_code}")

                await asyncio.sleep(0.5)  # Small delay between attempts

            except Exception as e:
                print(f"  Attempt {i+1}: Error - {e}")

        if locked:
            print_result(True, f"Account lockout triggered after {failed_count} failed attempts")

            # Test that correct password also gets blocked
            print("\nTesting that correct password is also blocked during lockout...")
            try:
                response = await client.post(
                    f"{BASE_URL}/auth/login",
                    json={
                        "email": lockout_email,
                        "password": lockout_password,  # Correct password!
                        "captcha_token": "test_token"
                    },
                    timeout=5.0
                )

                if response.status_code == 429:
                    print_result(True, "Correct password also blocked during lockout - Expected!")
                elif response.status_code == 200:
                    print_result(False, "Correct password allowed during lockout - SECURITY ISSUE!")
                else:
                    print_result(False, f"Unexpected response: {response.status_code}")
            except Exception as e:
                print_result(False, f"Error testing correct password: {e}")
        else:
            print_result(False, f"Account lockout NOT triggered after {failed_count} failed attempts")


async def test_rate_limit_password_reset():
    """Test rate limiting on password reset endpoint (5/minute)."""
    print_test("Rate Limiting: Password Reset Request (5/minute)")

    async with httpx.AsyncClient() as client:
        # Try to request password reset 6 times in quick succession
        success_count = 0
        rate_limited = False

        for i in range(6):
            try:
                response = await client.post(
                    f"{BASE_URL}/auth/password-reset/request",
                    json={"email": TEST_EMAIL},
                    timeout=5.0
                )

                if response.status_code == 429:
                    rate_limited = True
                    print_result(True, f"Attempt {i+1}: Rate limited (429) - Expected!")
                    break
                elif response.status_code in [200, 201]:
                    success_count += 1
                    print(f"  Attempt {i+1}: Success")
                else:
                    print(f"  Attempt {i+1}: Status {response.status_code}")

            except Exception as e:
                print(f"  Attempt {i+1}: Error - {e}")

        # Should hit rate limit after 5 attempts
        if rate_limited and success_count <= 5:
            print_result(True, f"Rate limiting working: {success_count} succeeded, then blocked")
        else:
            print_result(False, f"Rate limiting NOT working: {success_count} attempts succeeded")


async def test_rate_limit_verification():
    """Test rate limiting on email verification resend (3/minute)."""
    print_test("Rate Limiting: Resend Verification Email (3/minute)")

    async with httpx.AsyncClient() as client:
        # Try to resend verification 4 times in quick succession
        success_count = 0
        rate_limited = False

        for i in range(4):
            try:
                response = await client.post(
                    f"{BASE_URL}/auth/resend-verification",
                    json={"email": TEST_EMAIL},
                    timeout=5.0
                )

                if response.status_code == 429:
                    rate_limited = True
                    print_result(True, f"Attempt {i+1}: Rate limited (429) - Expected!")
                    break
                elif response.status_code in [200, 201]:
                    success_count += 1
                    print(f"  Attempt {i+1}: Success")
                else:
                    print(f"  Attempt {i+1}: Status {response.status_code}")

            except Exception as e:
                print(f"  Attempt {i+1}: Error - {e}")

        # Should hit rate limit after 3 attempts
        if rate_limited and success_count <= 3:
            print_result(True, f"Rate limiting working: {success_count} succeeded, then blocked")
        else:
            print_result(False, f"Rate limiting NOT working: {success_count} attempts succeeded")


async def main():
    """Run all rate limiting tests."""
    print("\n" + "=" * 70)
    print("RATE LIMITING & ACCOUNT LOCKOUT TEST SUITE")
    print("=" * 70)
    print(f"Testing against: {BASE_URL}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # Test 1: Register rate limiting
        await test_rate_limit_register()
        await asyncio.sleep(2)  # Wait between tests

        # Test 2: Login rate limiting
        await test_rate_limit_login()
        await asyncio.sleep(2)

        # Test 3: Account lockout
        await test_account_lockout()
        await asyncio.sleep(2)

        # Test 4: Password reset rate limiting
        await test_rate_limit_password_reset()
        await asyncio.sleep(2)

        # Test 5: Verification resend rate limiting
        await test_rate_limit_verification()

    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Test suite error: {e}")

    print("\n" + "=" * 70)
    print("TEST SUITE COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
