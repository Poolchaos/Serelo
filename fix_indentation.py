#!/usr/bin/env python3
"""
Fix indentation issues in moderation tests
"""

import re

def fix_indentation():
    """Fix all 12-space indentation to 8-space"""
    filepath = "tests/test_moderation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    fixed_lines = []
    for line in lines:
        # Fix 12-space indents to 8-space for assert statements
        if re.match(r'^            (assert|topic|custom|user_id|ip_address|content)', line):
            fixed_lines.append(line[4:])  # Remove 4 spaces
        else:
            fixed_lines.append(line)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(fixed_lines)

    print("✅ Fixed indentation issues")

if __name__ == "__main__":
    fix_indentation()
