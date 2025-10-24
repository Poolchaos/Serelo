# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""
Comprehensive fix script for T&S tests - Phase 2
Fixes:
1. Replace .get() calls with direct attribute access
2. Update fixtures to use enabled service versions
3. Fix remaining dataclass access issues
"""

import re
from pathlib import Path


def fix_email_tests_phase2(filepath: Path):
    """Phase 2: Fix remaining email validation issues"""
    content = filepath.read_text(encoding='utf-8')

    # Fix .get() calls with proper attribute access
    replacements = [
        # result.get("field", "default") → getattr(result, "field", "default")
        (r'result\.get\("reason", ""\)', 'getattr(result, "reason", "")'),
        (r'result\.get\("domain"\)', 'result.domain'),

        # Fix test fixtures: tests needing enabled service should use enforcement_mode fixture
        # TestDisposableEmailDetection tests should use email_service_enforcement_mode
        (r'class TestDisposableEmailDetection:\s+"""Test disposable email domain detection"""\s+def test_popular_disposable_domains_detected\(self, email_service\):',
         'class TestDisposableEmailDetection:\n    """Test disposable email domain detection"""\n\n    def test_popular_disposable_domains_detected(self, email_service_enforcement_mode):'),

        (r'def test_popular_disposable_domains_detected\(self, email_service\):',
         'def test_popular_disposable_domains_detected(self, email_service_enforcement_mode):'),
        (r'def test_legitimate_domains_not_flagged\(self, email_service\):',
         'def test_legitimate_domains_not_flagged(self, email_service_enforcement_mode):'),
        (r'def test_case_insensitive_domain_matching\(self, email_service\):',
         'def test_case_insensitive_domain_matching(self, email_service_enforcement_mode):'),

        # TestSpecificDisposableDomains
        (r'def test_guerrillamail_variants\(self, email_service\):',
         'def test_guerrillamail_variants(self, email_service_enforcement_mode):'),
        (r'def test_ten_minute_mail_variants\(self, email_service\):',
         'def test_ten_minute_mail_variants(self, email_service_enforcement_mode):'),
        (r'def test_mailinator_variants\(self, email_service\):',
         'def test_mailinator_variants(self, email_service_enforcement_mode):'),
    ]

    for pattern, replacement in replacements:
        content = re.sub(pattern, replacement, content)

    # Fix variable names in test bodies
    content = content.replace('for email in disposable_emails:\n            result = email_service.check_email(email)',
                             'for email in disposable_emails:\n            result = email_service_enforcement_mode.check_email(email)')
    content = content.replace('for email in legitimate_emails:\n            result = email_service.check_email(email)',
                             'for email in legitimate_emails:\n            result = email_service_enforcement_mode.check_email(email)')
    content = content.replace('for domain in domains:\n            email = f"test@{domain}"\n            result = email_service.check_email(email)',
                             'for domain in domains:\n            email = f"test@{domain}"\n            result = email_service_enforcement_mode.check_email(email)')

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed Phase 2: {filepath.name}")


def fix_captcha_tests_phase2(filepath: Path):
    """Phase 2: Fix remaining CAPTCHA issues"""
    content = filepath.read_text(encoding='utf-8')

    # Remove sitekey parameter (doesn't exist in actual API)
    content = re.sub(r',\s*sitekey="[^"]*"', '', content)
    content = re.sub(r'sitekey="[^"]*",\s*', '', content)

    # Fix .get() calls
    content = content.replace('result.get("success")', 'result.success')
    content = content.replace('result.get("score")', 'result.score')
    content = content.replace('result.get("error_codes")', 'result.error_codes')

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed Phase 2: {filepath.name}")


def fix_moderation_tests_phase2(filepath: Path):
    """Phase 2: Fix remaining moderation issues"""
    content = filepath.read_text(encoding='utf-8')

    # Fix any remaining dict subscript patterns
    remaining_dict_patterns = [
        (r'result\["decision"\]', 'result.decision'),
        (r'result\["category_scores"\]', 'result.category_scores'),
        (r'"category_scores" in result', 'hasattr(result, "category_scores")'),
        (r'"decision" in result', 'hasattr(result, "decision")'),
    ]

    for pattern, replacement in remaining_dict_patterns:
        content = re.sub(pattern, replacement, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed Phase 2: {filepath.name}")


def main():
    tests_dir = Path(__file__).parent

    print("=" * 60)
    print("Phase 2: Comprehensive T&S Test Fixes")
    print("=" * 60)

    # Fix email validation tests
    email_test_file = tests_dir / "test_email_validation_service.py"
    if email_test_file.exists():
        fix_email_tests_phase2(email_test_file)

    # Fix CAPTCHA tests
    captcha_test_file = tests_dir / "test_captcha_service.py"
    if captcha_test_file.exists():
        fix_captcha_tests_phase2(captcha_test_file)

    # Fix moderation tests
    moderation_test_file = tests_dir / "test_moderation_service.py"
    if moderation_test_file.exists():
        fix_moderation_tests_phase2(moderation_test_file)

    print("=" * 60)
    print("✅ Phase 2 fixes applied! Run tests to verify:")
    print("docker-compose exec api pytest tests/test_*_service.py -v --tb=no")
    print("=" * 60)


if __name__ == "__main__":
    main()
