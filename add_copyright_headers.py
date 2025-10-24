#!/usr/bin/env python3
# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Script to add copyright headers to all source files.
Run from repository root: python add_copyright_headers.py
"""

import os
from pathlib import Path

PYTHON_HEADER = """# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""

TS_HEADER = """/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

"""

def has_copyright(content):
    """Check if file already has copyright header."""
    return "ARTEMIS INNOVATIONS" in content[:500]

def add_header_to_file(filepath, header):
    """Add copyright header to a single file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        if has_copyright(content):
            print(f"  Skipped (already has header): {filepath}")
            return False

        # Don't add to empty files
        if not content.strip():
            print(f"  Skipped (empty file): {filepath}")
            return False

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(header + content)

        print(f"  ✓ Added header: {filepath}")
        return True
    except Exception as e:
        print(f"  ✗ Error processing {filepath}: {e}")
        return False

def main():
    """Main function to process all files."""
    root = Path.cwd()

    # Files to process
    python_patterns = ['**/*.py']
    ts_patterns = ['**/*.ts', '**/*.tsx']

    # Directories to skip
    skip_dirs = {
        'node_modules', 'venv', '__pycache__', '.git',
        'dist', 'build', '.pytest_cache', 'coverage',
        '.next', 'out', '.vscode', '.idea'
    }

    print("=" * 70)
    print("ARTEMIS INNOVATIONS - Copyright Header Addition Tool")
    print("=" * 70)
    print()

    print("Adding copyright headers to Python files...")
    print("-" * 70)
    python_count = 0
    for pattern in python_patterns:
        for filepath in root.glob(pattern):
            # Skip if in excluded directory
            if any(skip in filepath.parts for skip in skip_dirs):
                continue
            if add_header_to_file(filepath, PYTHON_HEADER):
                python_count += 1

    print()
    print(f"✓ Added headers to {python_count} Python files")
    print()

    print("Adding copyright headers to TypeScript/React files...")
    print("-" * 70)
    ts_count = 0
    for pattern in ts_patterns:
        for filepath in root.glob(pattern):
            if any(skip in filepath.parts for skip in skip_dirs):
                continue
            if add_header_to_file(filepath, TS_HEADER):
                ts_count += 1

    print()
    print(f"✓ Added headers to {ts_count} TypeScript files")
    print()
    print("=" * 70)
    print(f"COMPLETE: Added copyright headers to {python_count + ts_count} files total")
    print("=" * 70)

if __name__ == "__main__":
    main()
