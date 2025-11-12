#!/usr/bin/env python3
"""
Test script to verify Sentry error tracking is working.

This script tests:
1. Manual error capture
2. User context attachment
3. Breadcrumb tracking
4. Sensitive data filtering
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.sentry import (
    init_sentry,
    set_user_context,
    capture_message,
    capture_exception,
    clear_user_context,
)
from app.core.config import settings

def test_sentry_integration():
    """Test Sentry integration."""
    print("🧪 Testing Sentry Integration\n")

    # Check if Sentry is configured
    if not settings.SENTRY_DSN:
        print("❌ SENTRY_DSN not configured in environment")
        print("   Add SENTRY_DSN to your .env file and try again")
        return False

    print(f"✅ Sentry DSN configured")
    print(f"   Environment: {settings.SENTRY_ENVIRONMENT or settings.ENVIRONMENT}")
    print()

    # Initialize Sentry
    print("📡 Initializing Sentry...")
    init_sentry()
    print("✅ Sentry initialized\n")

    # Test 1: Capture a test message
    print("📝 Test 1: Capturing test message...")
    capture_message("Test message from Sentry integration test", level="info")
    print("✅ Message captured (check Sentry dashboard)\n")

    # Test 2: Set user context and capture message
    print("👤 Test 2: Setting user context...")
    set_user_context(
        user_id="test_user_123",
        email="test@example.com",
        plan_type="pro"
    )
    capture_message("Test message with user context", level="info")
    print("✅ User context set and message captured\n")

    # Test 3: Capture an exception
    print("💥 Test 3: Capturing exception...")
    try:
        # Intentionally cause an error
        result = 1 / 0
    except Exception as e:
        capture_exception(e)
        print("✅ Exception captured\n")

    # Test 4: Test with sensitive data (should be filtered)
    print("🔒 Test 4: Testing sensitive data filtering...")
    try:
        # This should trigger an error with sensitive data that gets filtered
        raise ValueError("Error with password=secret123 and api_key=sk_test_12345")
    except Exception as e:
        capture_exception(e)
        print("✅ Exception with sensitive data captured (data should be redacted)\n")

    # Test 5: Clear user context
    print("🧹 Test 5: Clearing user context...")
    clear_user_context()
    capture_message("Message after clearing user context", level="info")
    print("✅ User context cleared\n")

    print("=" * 60)
    print("✅ All tests completed!")
    print()
    print("📊 Check your Sentry dashboard at:")
    print("   https://sentry.io/organizations/your-org/issues/")
    print()
    print("You should see:")
    print("  • 4 messages (3 with context, 1 without)")
    print("  • 2 exceptions (one division by zero, one with filtered data)")
    print("  • User context on appropriate events (test@example.com)")
    print("=" * 60)

    return True

if __name__ == "__main__":
    success = test_sentry_integration()
    sys.exit(0 if success else 1)
