# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""Fix missing colons after with statements"""

import re

def fix_with_colons():
    """Add missing colons after with patch.object statements"""
    file_path = "tests/test_moderation_service.py"

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    fixed_lines = []
    for i, line in enumerate(lines):
        # If line starts with "        with patch.object" and doesn't end with colon
        if '        with patch.object(' in line and not line.rstrip().endswith(':'):
            # This is a with statement without a colon - add it
            fixed_line = line.rstrip() + ':\n'
            fixed_lines.append(fixed_line)
            print(f"Fixed line {i+1}: {line.strip()[:80]}...")
        else:
            fixed_lines.append(line)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(fixed_lines)

    print("✅ Fixed all missing colons in moderation tests!")

if __name__ == "__main__":
    fix_with_colons()