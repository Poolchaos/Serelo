#!/usr/bin/env python3
"""
Final fix for remaining bracket notation and mock issues
"""

import re

def fix_all_bracket_notation():
    """Fix ALL remaining bracket notation in moderation tests"""
    filepath = "tests/test_moderation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Fix bracket notation for "should_block"
    content = re.sub(
        r'result\["should_block"\]',
        r'(result.decision == "block")',
        content
    )

    # Fix "should_block" in result (iteration check)
    content = re.sub(
        r'"should_block"\s+in\s+result(?!\.)',
        'hasattr(result, "decision")',
        content
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed all bracket notation in moderation tests")
        return True
    return False

def main():
    print("🔧 Final comprehensive fix for bracket notation...\n")

    if fix_all_bracket_notation():
        print("\n✅ All fixes applied!")
        print("\nRun tests:")
        print("docker-compose exec api pytest tests/test_*_service.py -q")
    else:
        print("\n⚠️ No changes needed")

if __name__ == "__main__":
    main()
