#!/usr/bin/env python3
"""
Fix remaining test issues - Round 2
"""

import re

def fix_captcha_remaining():
    """Fix remaining CAPTCHA .get() calls and 'in' checks"""
    filepath = "tests/test_captcha_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Fix: result.get("is_bot_likely") → result.is_bot_likely()
    content = re.sub(
        r'result\.get\("is_bot_likely"\)',
        'result.is_bot_likely()',
        content
    )

    # Fix: result.get("error", "") → (result.error_codes[0] if result.error_codes else "")
    content = re.sub(
        r'result\.get\("error",\s*""\)',
        '(result.error_codes[0] if result.error_codes else "")',
        content
    )

    # Fix: "error_codes" in result → hasattr(result, "error_codes") and result.error_codes
    content = re.sub(
        r'"error_codes"\s+in\s+result',
        'hasattr(result, "error_codes") and result.error_codes',
        content
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed remaining CAPTCHA issues: {filepath}")
        return True
    return False

def fix_moderation_remaining():
    """Fix remaining moderation test issues"""
    filepath = "tests/test_moderation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Fix: "error" in result → hasattr(result, "error")
    content = re.sub(
        r'"error"\s+in\s+result(?!\.)',
        'hasattr(result, "error")',
        content
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed remaining moderation issues: {filepath}")
        return True
    return False

def main():
    print("🔧 Fixing remaining test issues - Round 2...\n")

    fixed = []

    if fix_captcha_remaining():
        fixed.append("captcha")

    if fix_moderation_remaining():
        fixed.append("moderation")

    if fixed:
        print(f"\n✅ Fixed remaining issues in: {', '.join(fixed)}")
        print("\nRun tests again with:")
        print("docker-compose exec api pytest tests/test_*_service.py -q")
    else:
        print("\n⚠️ No changes made - files may already be fixed")

if __name__ == "__main__":
    main()
