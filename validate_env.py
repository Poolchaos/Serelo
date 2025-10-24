# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Validate .env configuration for OAuth and email settings.

Run this script to check if your .env file has all required variables
and if they are properly formatted.
"""
import os
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

try:
    from app.core.config import settings
except ImportError:
    print("❌ Error: Could not import settings. Make sure you're in the project root.")
    sys.exit(1)


def check_critical():
    """Check critical configuration that must be set."""
    print("\n🔴 CRITICAL Configuration (Must Have):")
    print("=" * 60)

    issues = []

    # OAuth State Secret
    if not settings.OAUTH_STATE_SECRET or settings.OAUTH_STATE_SECRET == "CHANGE_ME_GENERATE_SECURE_RANDOM_STRING_MIN_32_CHARS":
        print("❌ OAUTH_STATE_SECRET: Not configured")
        print("   Generate with: python -c \"import secrets; print(secrets.token_urlsafe(32))\"")
        issues.append("OAUTH_STATE_SECRET")
    elif len(settings.OAUTH_STATE_SECRET) < 32:
        print("⚠️  OAUTH_STATE_SECRET: Too short (minimum 32 characters)")
        issues.append("OAUTH_STATE_SECRET")
    else:
        print("✅ OAUTH_STATE_SECRET: Configured")

    # Frontend URL
    if settings.FRONTEND_URL:
        print(f"✅ FRONTEND_URL: {settings.FRONTEND_URL}")
    else:
        print("❌ FRONTEND_URL: Not configured")
        issues.append("FRONTEND_URL")

    return issues


def check_important():
    """Check important configuration for full functionality."""
    print("\n🟡 IMPORTANT Configuration (Should Have):")
    print("=" * 60)

    warnings = []

    # Email Configuration
    if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
        print(f"✅ Email (SMTP): Configured ({settings.SMTP_USERNAME})")
    else:
        print("⚠️  Email (SMTP): Not configured")
        print("   Users won't receive verification/reset emails")
        warnings.append("Email")

    # Google OAuth
    if settings.GOOGLE_AUTH_CLIENT_ID and settings.GOOGLE_AUTH_CLIENT_SECRET:
        if "apps.googleusercontent.com" in settings.GOOGLE_AUTH_CLIENT_ID:
            print("✅ Google OAuth: Configured")
        else:
            print("⚠️  Google OAuth: Client ID format looks incorrect")
            warnings.append("Google OAuth format")
    else:
        print("⚠️  Google OAuth: Not configured")
        print("   'Sign in with Google' won't be available")
        warnings.append("Google OAuth")

    return warnings


def check_optional():
    """Check optional configuration."""
    print("\n🔵 OPTIONAL Configuration (Phase 2):")
    print("=" * 60)

    # GitHub OAuth
    if settings.GITHUB_AUTH_CLIENT_ID and settings.GITHUB_AUTH_CLIENT_SECRET:
        print("✅ GitHub OAuth: Configured")
    else:
        print("⚪ GitHub OAuth: Not configured (Phase 2 feature)")

    # Microsoft OAuth
    if settings.MICROSOFT_AUTH_CLIENT_ID and settings.MICROSOFT_AUTH_CLIENT_SECRET:
        print("✅ Microsoft OAuth: Configured")
    else:
        print("⚪ Microsoft OAuth: Not configured (Phase 2 feature)")


def check_existing():
    """Check existing configuration is still valid."""
    print("\n✅ EXISTING Configuration:")
    print("=" * 60)

    print(f"✅ MongoDB: {settings.MONGODB_URL}")
    print(f"✅ Redis: {settings.REDIS_URL}")
    print(f"✅ S3/MinIO: {settings.S3_ENDPOINT}")
    print(f"✅ JWT Secret: {'Configured' if settings.JWT_SECRET_KEY else 'Missing'}")
    print(f"✅ OpenAI: {'Configured' if settings.OPENAI_API_KEY else 'Missing'}")
    print(f"✅ Paystack: {'Configured' if settings.PAYSTACK_SECRET_KEY else 'Missing'}")


def main():
    """Run all validation checks."""
    print("\n" + "=" * 60)
    print("🔍 Serelo .env Configuration Validator")
    print("=" * 60)

    # Check existing config
    check_existing()

    # Check critical config
    critical_issues = check_critical()

    # Check important config
    important_warnings = check_important()

    # Check optional config
    check_optional()

    # Summary
    print("\n" + "=" * 60)
    print("📋 SUMMARY")
    print("=" * 60)

    if critical_issues:
        print(f"\n❌ {len(critical_issues)} CRITICAL issue(s) found:")
        for issue in critical_issues:
            print(f"   - {issue}")
        print("\n⚠️  Fix critical issues before deploying!")
        print("\n📚 See: docs/ENV_CHECKLIST.md for instructions")
        return False
    else:
        print("\n✅ All CRITICAL configuration is valid!")

    if important_warnings:
        print(f"\n⚠️  {len(important_warnings)} important feature(s) not configured:")
        for warning in important_warnings:
            print(f"   - {warning}")
        print("\n💡 App will work, but some features won't be available")
        print("📚 See: docs/ENV_CONFIGURATION_GUIDE.md for setup")
    else:
        print("✅ All important features are configured!")

    print("\n" + "=" * 60)
    print("🚀 Configuration validation complete!")
    print("=" * 60)

    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error running validator: {e}")
        print("\nMake sure you're running from the project root:")
        print("  python validate_env.py")
        sys.exit(1)
