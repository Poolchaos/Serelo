# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Test OAuth redirect URI validation.

Verifies that:
1. Valid backend URIs are accepted
2. Frontend URIs are rejected
3. Malicious URIs are rejected
4. Whitelist validation works
"""
import os
os.environ["BACKEND_URL"] = "http://localhost:8000"

from app.security.oauth_redirect import OAuthRedirectValidator, get_redirect_validator

def test_valid_backend_uris():
    """Test that valid backend URIs are accepted"""
    print("\n" + "="*70)
    print("TEST 1: Valid Backend URIs")
    print("="*70)

    validator = OAuthRedirectValidator()

    test_cases = [
        ("http://localhost:8000/api/v1/social/auth/facebook/callback", "facebook", True),
        ("http://localhost:8000/api/v1/social/auth/linkedin/callback", "linkedin", True),
    ]

    results = []
    for uri, platform, expected in test_cases:
        result = validator.validate_redirect_uri(uri, platform)
        status = "✅" if result == expected else "❌"
        print(f"{status} {platform}: {uri[:60]}")
        print(f"   Expected: {expected}, Got: {result}")
        results.append(result == expected)

    return all(results)


def test_reject_frontend_uris():
    """Test that frontend URIs are rejected"""
    print("\n" + "="*70)
    print("TEST 2: Reject Frontend URIs (Security)")
    print("="*70)

    validator = OAuthRedirectValidator()

    # These should be REJECTED - OAuth must go through backend
    test_cases = [
        ("http://localhost:3000/auth/facebook/callback", "facebook", False),
        ("http://localhost:3000/auth/linkedin/callback", "linkedin", False),
        ("https://frontend.example.com/oauth/callback", "facebook", False),
    ]

    results = []
    for uri, platform, expected in test_cases:
        result = validator.validate_redirect_uri(uri, platform)
        status = "✅" if result == expected else "❌"
        print(f"{status} {platform}: {uri[:60]}")
        print(f"   Expected rejection: {expected}, Got: {result}")
        results.append(result == expected)

    return all(results)


def test_reject_malicious_uris():
    """Test that malicious URIs are rejected"""
    print("\n" + "="*70)
    print("TEST 3: Reject Malicious URIs")
    print("="*70)

    validator = OAuthRedirectValidator()

    test_cases = [
        ("javascript:alert(1)", "facebook", False),
        ("data:text/html,<script>alert(1)</script>", "linkedin", False),
        ("http://evil.com/steal-token", "facebook", False),
        ("https://phishing-site.com/oauth/callback", "linkedin", False),
        ("ftp://localhost:8000/api/v1/social/auth/facebook/callback", "facebook", False),
        ("", "facebook", False),  # Empty URI
    ]

    results = []
    for uri, platform, expected in test_cases:
        result = validator.validate_redirect_uri(uri, platform)
        status = "✅" if result == expected else "❌"
        print(f"{status} {platform}: {uri[:60]}")
        print(f"   Expected rejection: {expected}, Got: {result}")
        results.append(result == expected)

    return all(results)


def test_default_redirect_uris():
    """Test that default URIs are correctly generated"""
    print("\n" + "="*70)
    print("TEST 4: Default Redirect URI Generation")
    print("="*70)

    validator = OAuthRedirectValidator()

    expected_facebook = "http://localhost:8000/api/v1/social/auth/facebook/callback"
    expected_linkedin = "http://localhost:8000/api/v1/social/auth/linkedin/callback"

    facebook_uri = validator.get_default_redirect_uri("facebook")
    linkedin_uri = validator.get_default_redirect_uri("linkedin")

    results = []

    status1 = "✅" if facebook_uri == expected_facebook else "❌"
    print(f"{status1} Facebook default: {facebook_uri}")
    print(f"   Expected: {expected_facebook}")
    results.append(facebook_uri == expected_facebook)

    status2 = "✅" if linkedin_uri == expected_linkedin else "❌"
    print(f"{status2} LinkedIn default: {linkedin_uri}")
    print(f"   Expected: {expected_linkedin}")
    results.append(linkedin_uri == expected_linkedin)

    return all(results)


def test_whitelist_management():
    """Test whitelist add functionality"""
    print("\n" + "="*70)
    print("TEST 5: Whitelist Management")
    print("="*70)

    validator = OAuthRedirectValidator()

    # Add a test URI
    test_uri = "http://test.example.com/oauth/callback"
    validator.add_to_whitelist(test_uri)

    # Should now be valid
    result = validator.validate_redirect_uri(test_uri, "facebook")
    status = "✅" if result else "❌"
    print(f"{status} Added URI is now valid: {result}")

    return result


def main():
    print("\n" + "="*70)
    print("OAUTH REDIRECT URI VALIDATION TEST SUITE")
    print("="*70)

    tests = [
        ("Valid Backend URIs", test_valid_backend_uris),
        ("Reject Frontend URIs", test_reject_frontend_uris),
        ("Reject Malicious URIs", test_reject_malicious_uris),
        ("Default URI Generation", test_default_redirect_uris),
        ("Whitelist Management", test_whitelist_management),
    ]

    results = {}
    for name, test_func in tests:
        try:
            passed = test_func()
            results[name] = passed
        except Exception as e:
            print(f"\n❌ Test '{name}' failed with exception: {e}")
            results[name] = False

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    for name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} {name}")

    all_passed = all(results.values())
    print("\n" + "="*70)
    if all_passed:
        print("🎉 ALL TESTS PASSED")
        print("\nOAuth Redirect Validation:")
        print("✅ Backend URIs accepted")
        print("✅ Frontend URIs rejected (security)")
        print("✅ Malicious URIs blocked")
        print("✅ Default URIs generated correctly")
    else:
        print("❌ SOME TESTS FAILED")
    print("="*70)

    return 0 if all_passed else 1


if __name__ == "__main__":
    exit(main())
