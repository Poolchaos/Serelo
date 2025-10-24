# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""
Script to systematically fix T&S test files to match actual service implementations.
Fixes:
1. EmailValidationResult dict access → dataclass attribute access
2. CaptchaService remote_ip → user_ip parameter
3. Audit log service mock paths
"""

import re
from pathlib import Path

def fix_email_validation_tests(filepath: Path):
    """Fix email validation test file"""
    content = filepath.read_text(encoding='utf-8')

    # Fix dict access to dataclass attribute access
    replacements = [
        (r'result\["is_valid"\]', 'result.is_valid'),
        (r'result\["is_disposable"\]', 'result.is_disposable'),
        (r'result\["should_block"\]', 'result.should_block'),
        (r'result\["domain"\]', 'result.domain'),
        (r'result\["email"\]', 'result.email'),
        (r'result\["reason"\]', 'result.reason'),
        (r'"is_valid" in result', 'hasattr(result, "is_valid")'),
        (r'"is_disposable" in result', 'hasattr(result, "is_disposable")'),
        (r'"email" in result', 'hasattr(result, "email")'),
    ]

    for pattern, replacement in replacements:
        content = re.sub(pattern, replacement, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def fix_captcha_tests(filepath: Path):
    """Fix CAPTCHA test file"""
    content = filepath.read_text(encoding='utf-8')

    # Fix parameter name: remote_ip → user_ip
    content = content.replace('remote_ip=', 'user_ip=')

    # Fix dict access to dataclass attribute access for CaptchaVerificationResult
    replacements = [
        (r'result\["success"\]', 'result.success'),
        (r'result\["score"\]', 'result.score'),
        (r'result\["hostname"\]', 'result.hostname'),
        (r'result\["is_bot_likely"\]', 'result.is_bot_likely'),
        (r'result\["score_reason"\]', 'result.score_reason'),
        (r'result\["error_codes"\]', 'result.error_codes'),
        (r'"success" in result', 'hasattr(result, "success")'),
        (r'"score" in result', 'hasattr(result, "score")'),
    ]

    for pattern, replacement in replacements:
        content = re.sub(pattern, replacement, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def fix_audit_log_tests(filepath: Path):
    """Fix audit log service test file"""
    content = filepath.read_text(encoding='utf-8')

    # Fix mock path for get_database
    content = content.replace(
        '"app.services.audit_log_service.get_database"',
        '"app.db.mongodb.get_database"'
    )

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def fix_moderation_tests(filepath: Path):
    """Fix moderation service test file"""
    content = filepath.read_text(encoding='utf-8')

    # Fix dict access to dataclass attribute access for ModerationResult
    replacements = [
        (r'result\["flagged"\]', 'result.flagged'),
        (r'result\["decision"\]', 'result.decision'),
        (r'result\["category_scores"\]', 'result.category_scores'),
        (r'result\["flagged_categories"\]', 'result.flagged_categories'),
        (r'"flagged" in result', 'hasattr(result, "flagged")'),
        (r'"decision" in result', 'hasattr(result, "decision")'),
    ]

    for pattern, replacement in replacements:
        content = re.sub(pattern, replacement, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def main():
    tests_dir = Path(__file__).parent

    print("=" * 60)
    print("Fixing T&S Test Files")
    print("=" * 60)

    # Fix email validation tests
    email_test_file = tests_dir / "test_email_validation_service.py"
    if email_test_file.exists():
        fix_email_validation_tests(email_test_file)

    # Fix CAPTCHA tests
    captcha_test_file = tests_dir / "test_captcha_service.py"
    if captcha_test_file.exists():
        fix_captcha_tests(captcha_test_file)

    # Fix audit log tests
    audit_test_file = tests_dir / "test_audit_log_service.py"
    if audit_test_file.exists():
        fix_audit_log_tests(audit_test_file)

    # Fix moderation tests
    moderation_test_file = tests_dir / "test_moderation_service.py"
    if moderation_test_file.exists():
        fix_moderation_tests(moderation_test_file)

    print("=" * 60)
    print("✅ All fixes applied! Run tests to verify:")
    print("docker-compose exec api pytest tests/test_*_service.py -v")
    print("=" * 60)


if __name__ == "__main__":
    main()
