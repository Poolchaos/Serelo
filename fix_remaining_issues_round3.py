#!/usr/bin/env python3
"""
Fix remaining test issues - Round 3
Focus on fixture errors and mock issues
"""

import re

def fix_email_fixture_errors():
    """Fix email validation fixture reference errors"""
    filepath = "tests/test_email_validation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Fix test_audit_log_created_for_disposable_email
    # Change signature to include fixture
    content = re.sub(
        r'def test_audit_log_created_for_disposable_email\(self, mock_get_audit, email_service\):',
        r'def test_audit_log_created_for_disposable_email(self, mock_get_audit, email_service_enforcement_mode):',
        content
    )

    # Fix test_audit_log_includes_metadata signature
    content = re.sub(
        r'def test_audit_log_includes_metadata\(self, mock_get_audit, email_service\):',
        r'def test_audit_log_includes_metadata(self, mock_get_audit, email_service_enforcement_mode):',
        content
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed email fixture errors: {filepath}")
        return True
    return False

def fix_moderation_fixture_errors():
    """Fix moderation service fixture reference errors"""
    filepath = "tests/test_moderation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Fix: patch.object(moderation_service.client... → patch.object(moderation_service_monitor_mode.client...
    content = re.sub(
        r'with patch\.object\(moderation_service\.client\.moderations',
        r'with patch.object(moderation_service_monitor_mode.client.moderations',
        content
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed moderation fixture errors: {filepath}")
        return True
    return False

def fix_captcha_network_error():
    """Fix remaining CAPTCHA 'in' check"""
    filepath = "tests/test_captcha_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Find patterns like: if "xxx" in result:
    content = re.sub(
        r'if\s+"(\w+)"\s+in\s+result:',
        r'if hasattr(result, "\1") and result.\1:',
        content
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed CAPTCHA network error check: {filepath}")
        return True
    return False

def main():
    print("🔧 Fixing remaining test issues - Round 3...\n")

    fixed = []

    if fix_email_fixture_errors():
        fixed.append("email fixtures")

    if fix_moderation_fixture_errors():
        fixed.append("moderation fixtures")

    if fix_captcha_network_error():
        fixed.append("captcha checks")

    if fixed:
        print(f"\n✅ Fixed: {', '.join(fixed)}")
        print("\nRun tests again:")
        print("docker-compose exec api pytest tests/test_*_service.py -q")
    else:
        print("\n⚠️ No changes made")

if __name__ == "__main__":
    main()
