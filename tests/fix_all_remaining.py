# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""
Final comprehensive fix for all remaining T&S test failures.
Focus: External API mocking + remaining dataclass fixes
"""

import re
from pathlib import Path


def fix_moderation_tests(filepath: Path):
    """Fix moderation service tests with proper OpenAI mocking"""
    content = filepath.read_text(encoding='utf-8')

    print("Fixing moderation tests...")

    # Fix all remaining dict subscript patterns
    patterns = [
        (r'result\["should_block"\]', 'result.should_block'),
        (r'result\["flagged"\]', 'result.flagged'),
        (r'result\["decision"\]', 'result.decision'),
        (r'result\["category_scores"\]', 'result.category_scores'),
        (r'result\["flagged_categories"\]', 'result.flagged_categories'),
    ]

    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)

    # Fix the patching strategy - patch the actual client method, not the class
    # OLD: patch("app.services.moderation_service.AsyncOpenAI")
    # NEW: patch.object(moderation_service.client.moderations, "create")

    # Replace the complex patch blocks with simpler direct mocking
    old_pattern = r'with patch\("app\.services\.moderation_service\.AsyncOpenAI"\) as mock_openai_class:\s+mock_client = MagicMock\(\)\s+mock_client\.moderations = MagicMock\(\)\s+mock_client\.moderations\.create = AsyncMock\(return_value=([^)]+)\)\s+mock_openai_class\.return_value = mock_client'
    new_pattern = r'with patch.object(moderation_service.client.moderations, "create", new=AsyncMock(return_value=\1))'
    content = re.sub(old_pattern, new_pattern, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def fix_captcha_tests(filepath: Path):
    """Fix CAPTCHA service tests with proper httpx mocking"""
    content = filepath.read_text(encoding='utf-8')

    print("Fixing CAPTCHA tests...")

    # Fix remaining .get() calls
    patterns = [
        (r'result\.get\("success"\)', 'result.success'),
        (r'result\.get\("score"\)', 'getattr(result, "score", None)'),
        (r'result\.get\("error_codes",\s*\[\]\)', 'getattr(result, "error_codes", [])'),
        (r'result\.get\("error_codes"\)', 'getattr(result, "error_codes", [])'),
    ]

    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def fix_email_tests(filepath: Path):
    """Fix email validation tests"""
    content = filepath.read_text(encoding='utf-8')

    print("Fixing email validation tests...")

    # Fix "in result" checks for dataclass
    patterns = [
        (r'"is_valid" in result', 'hasattr(result, "is_valid")'),
        (r'"domain" in result', 'hasattr(result, "domain")'),
        (r'"reason" in result', 'hasattr(result, "reason")'),
    ]

    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)

    filepath.write_text(content, encoding='utf-8')
    print(f"✅ Fixed: {filepath.name}")


def main():
    tests_dir = Path(__file__).parent

    print("=" * 70)
    print("FINAL COMPREHENSIVE FIX - External APIs + Dataclass")
    print("=" * 70)

    # Fix moderation tests
    moderation_file = tests_dir / "test_moderation_service.py"
    if moderation_file.exists():
        fix_moderation_tests(moderation_file)

    # Fix CAPTCHA tests
    captcha_file = tests_dir / "test_captcha_service.py"
    if captcha_file.exists():
        fix_captcha_tests(captcha_file)

    # Fix email tests
    email_file = tests_dir / "test_email_validation_service.py"
    if email_file.exists():
        fix_email_tests(email_file)

    print("=" * 70)
    print("✅ ALL FIXES APPLIED!")
    print("=" * 70)
    print("\nRun tests:")
    print("docker-compose exec api pytest tests/test_*_service.py -v --tb=short")
    print("=" * 70)


if __name__ == "__main__":
    main()
