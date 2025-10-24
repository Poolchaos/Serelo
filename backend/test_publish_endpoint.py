# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Quick validation test for the /social/publish endpoint logic.
This tests the endpoint's request/response models and basic flow.
"""

import asyncio
from pydantic import ValidationError


# Test the request model
def test_publish_request_model():
    """Test PublishNowRequest validation."""
    from app.api.v1.social import PublishNowRequest

    # Valid request with required fields
    try:
        req = PublishNowRequest(
            account_ids=["507f1f77bcf86cd799439011"],
            content="Test post content"
        )
        print("✓ Valid request (minimal fields):", req.model_dump())
    except ValidationError as e:
        print("✗ Validation error:", e)
        return False

    # Valid request with all optional fields
    try:
        req = PublishNowRequest(
            account_ids=["507f1f77bcf86cd799439011", "507f1f77bcf86cd799439012"],
            content="Check out this article!",
            link_url="https://example.com/article",
            link_title="Great Article",
            link_description="This is a great read",
            image_url="https://example.com/image.jpg"
        )
        print("✓ Valid request (all fields):", req.model_dump())
    except ValidationError as e:
        print("✗ Validation error:", e)
        return False

    # Invalid request - missing content
    try:
        req = PublishNowRequest(
            account_ids=["507f1f77bcf86cd799439011"]
        )
        print("✗ Should have failed - missing content")
        return False
    except ValidationError:
        print("✓ Correctly rejected request missing content")

    # Invalid request - empty account_ids
    try:
        req = PublishNowRequest(
            account_ids=[],
            content="Test"
        )
        print("✓ Accepted empty account_ids (will fail in endpoint logic)")
    except ValidationError as e:
        print("✓ Rejected empty account_ids:", e)

    return True


def test_publish_result_model():
    """Test PublishResult and PublishNowResponse models."""
    from app.api.v1.social import PublishResult, PublishNowResponse

    # Success result
    success_result = PublishResult(
        account_id="507f1f77bcf86cd799439011",
        platform="linkedin",
        account_name="Test Account",
        success=True,
        platform_post_id="urn:li:share:123456",
        post_url="https://www.linkedin.com/feed/update/urn:li:share:123456"
    )
    print("✓ Success result:", success_result.model_dump())

    # Failure result
    failure_result = PublishResult(
        account_id="507f1f77bcf86cd799439012",
        platform="facebook",
        account_name="FB Page",
        success=False,
        error_message="Facebook publishing not yet implemented"
    )
    print("✓ Failure result:", failure_result.model_dump())

    # Response with mixed results
    response = PublishNowResponse(
        results=[success_result, failure_result],
        success_count=1,
        failure_count=1
    )
    print("✓ Mixed response:", response.model_dump())

    return True


def test_increment_quota_logic():
    """Test increment_quota function signature and field mapping."""
    import inspect
    from app.api.v1.social import increment_quota

    sig = inspect.signature(increment_quota)
    params = list(sig.parameters.keys())

    expected_params = ["user_id", "counter_type", "db"]
    if params == expected_params:
        print(f"✓ increment_quota has correct parameters: {params}")
    else:
        print(f"✗ increment_quota parameters mismatch. Expected {expected_params}, got {params}")
        return False

    # Test field mapping logic (without DB)
    field_map = {
        "posts": "postsPublishedThisMonth",
        "ai_images": "aiImagesGeneratedThisMonth",
    }

    print("✓ Field mapping:", field_map)
    return True


async def test_endpoint_imports():
    """Verify all required imports are available."""
    try:
        from app.api.v1.social import (
            PublishNowRequest,
            PublishResult,
            PublishNowResponse,
            publish_now,
            increment_quota,
            get_or_create_quota,
        )
        from app.services.linkedin_service import get_linkedin_service, LinkedInAPIError
        from app.services.oauth_service import get_oauth_service, OAuthService

        print("✓ All imports successful")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def main():
    """Run all validation tests."""
    print("=" * 60)
    print("Testing /social/publish endpoint models and logic")
    print("=" * 60)

    tests = [
        ("Request Model Validation", test_publish_request_model),
        ("Result Model Validation", test_publish_result_model),
        ("Increment Quota Logic", test_increment_quota_logic),
        ("Endpoint Imports", lambda: asyncio.run(test_endpoint_imports())),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))

    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")

    all_passed = all(result for _, result in results)
    print("\n" + ("✓ All tests passed!" if all_passed else "✗ Some tests failed"))
    return all_passed


if __name__ == "__main__":
    import sys
    sys.exit(0 if main() else 1)
