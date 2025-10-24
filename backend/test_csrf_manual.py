# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Manual CSRF protection validation script.

This script tests CSRF protection against the running Docker container.
Run with: python test_csrf_manual.py
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_test(name, passed, details=""):
    status = "✓ PASS" if passed else "✗ FAIL"
    print(f"{status}: {name}")
    if details:
        print(f"   Details: {details}")

def test_csrf_protection():
    """Run CSRF protection tests."""
    print_header("CSRF PROTECTION VALIDATION TESTS")

    # Test 1: Get CSRF token
    print_header("Test 1: CSRF Token Generation")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/auth/csrf-token")
        csrf_token = response.json().get("csrf_token")
        csrf_cookie = response.cookies.get("fastapi-csrf-token")

        test_passed = (
            response.status_code == 200 and
            csrf_token and
            csrf_cookie and
            len(csrf_token) > 0
        )
        print_test(
            "CSRF token generation",
            test_passed,
            f"Token: {csrf_token[:20]}..., Cookie: {csrf_cookie[:20] if csrf_cookie else 'None'}..."
        )

        if not test_passed:
            print("   ERROR: Could not generate CSRF token")
            return

    except Exception as e:
        print_test("CSRF token generation", False, f"Exception: {e}")
        return

    # Test 2: GET requests don't require CSRF
    print_header("Test 2: Safe Methods (GET, HEAD, OPTIONS)")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print_test(
            "GET requests work without CSRF",
            response.status_code == 200,
            f"Status: {response.status_code}"
        )
    except Exception as e:
        print_test("GET requests", False, f"Exception: {e}")

    # Test 3: POST without CSRF token fails
    print_header("Test 3: POST Without CSRF Token (Should Fail)")
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"}
        )

        # In production, this should return 403
        # In test mode (TESTING=1), it might pass
        if response.status_code == 403:
            print_test(
                "POST without CSRF token blocked",
                True,
                f"Status: 403, Detail: {response.json().get('detail', 'N/A')}"
            )
        else:
            print_test(
                "POST without CSRF token",
                False,
                f"Status: {response.status_code} (Expected 403 in production mode)"
            )
            print("   NOTE: CSRF may be disabled in test mode (TESTING=1)")

    except Exception as e:
        print_test("POST without CSRF", False, f"Exception: {e}")

    # Test 4: POST with invalid CSRF token fails
    print_header("Test 4: POST With Invalid CSRF Token (Should Fail)")
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": "invalid-fake-token-12345"}
        )

        if response.status_code == 403:
            print_test(
                "POST with invalid CSRF token blocked",
                True,
                f"Status: 403, Detail: {response.json().get('detail', 'N/A')}"
            )
        else:
            print_test(
                "POST with invalid CSRF token",
                False,
                f"Status: {response.status_code} (Expected 403 in production mode)"
            )
            print("   NOTE: CSRF may be disabled in test mode (TESTING=1)")

    except Exception as e:
        print_test("POST with invalid CSRF", False, f"Exception: {e}")

    # Test 5: POST with valid CSRF token succeeds
    print_header("Test 5: POST With Valid CSRF Token (Should Succeed)")
    try:
        # Get fresh token
        token_response = requests.get(f"{BASE_URL}/api/v1/auth/csrf-token")
        csrf_token = token_response.json().get("csrf_token")
        cookies = token_response.cookies

        # Make request with valid token
        response = requests.post(
            f"{BASE_URL}/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": csrf_token},
            cookies=cookies
        )

        print_test(
            "POST with valid CSRF token succeeds",
            response.status_code == 200,
            f"Status: {response.status_code}, Strength: {response.json().get('strength', 'N/A')}"
        )

    except Exception as e:
        print_test("POST with valid CSRF", False, f"Exception: {e}")

    # Test 6: CSRF token reuse
    print_header("Test 6: CSRF Token Reuse (Should Work)")
    try:
        # Get token
        token_response = requests.get(f"{BASE_URL}/api/v1/auth/csrf-token")
        csrf_token = token_response.json().get("csrf_token")
        cookies = token_response.cookies

        # Use token twice
        response1 = requests.post(
            f"{BASE_URL}/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": csrf_token},
            cookies=cookies
        )

        response2 = requests.post(
            f"{BASE_URL}/api/v1/auth/password-strength",
            json={"password": "AnotherPassword456!"},
            headers={"X-CSRF-Token": csrf_token},
            cookies=cookies
        )

        print_test(
            "CSRF token can be reused",
            response1.status_code == 200 and response2.status_code == 200,
            f"Request 1: {response1.status_code}, Request 2: {response2.status_code}"
        )

    except Exception as e:
        print_test("CSRF token reuse", False, f"Exception: {e}")

    # Test 7: Token without cookie fails
    print_header("Test 7: CSRF Token Without Cookie (Should Fail)")
    try:
        # Get token but don't send cookie
        token_response = requests.get(f"{BASE_URL}/api/v1/auth/csrf-token")
        csrf_token = token_response.json().get("csrf_token")

        # Use token WITHOUT cookie
        response = requests.post(
            f"{BASE_URL}/api/v1/auth/password-strength",
            json={"password": "TestPassword123!"},
            headers={"X-CSRF-Token": csrf_token}
            # NOT sending cookies
        )

        if response.status_code == 403:
            print_test(
                "CSRF token without cookie blocked",
                True,
                f"Status: 403, Detail: {response.json().get('detail', 'N/A')}"
            )
        else:
            print_test(
                "CSRF token without cookie",
                False,
                f"Status: {response.status_code} (Expected 403 in production mode)"
            )
            print("   NOTE: CSRF may be disabled in test mode (TESTING=1)")

    except Exception as e:
        print_test("Token without cookie", False, f"Exception: {e}")

    # Summary
    print_header("TEST SUMMARY")
    print("\nNOTE: If CSRF tests show unexpected results, check if Docker")
    print("container is running with TESTING=1 environment variable.")
    print("CSRF protection is disabled when TESTING=1 for easier testing.\n")

if __name__ == "__main__":
    try:
        test_csrf_protection()
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\nFATAL ERROR: {e}")
