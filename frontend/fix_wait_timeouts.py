#!/usr/bin/env python3
"""
Script to replace waitForTimeout calls with deterministic waits in Playwright E2E tests.
This improves test stability across different browsers and machine speeds.
"""

import re
from pathlib import Path

# Mapping of common waitForTimeout patterns to deterministic replacements
REPLACEMENTS = [
    # Pattern 1: Waiting for elements to disappear (cookie banners, modals)
    {
        "pattern": r"await (\w+)\.click\(\);[\s\n]+await page\.waitForTimeout\(\d+\);[\s\n]+(.*?console\.log\('.*?Dismissed)",
        "replacement": r"await \1.click();\n        await \1.waitFor({ state: 'hidden', timeout: 1000 }).catch(() => {});\n        \2",
        "description": "Replace timeout after click with wait for element to hide"
    },
    # Pattern 2: Waiting after scrolling
    {
        "pattern": r"await (.*?)\.scrollIntoViewIfNeeded\(\);[\s\n]+await page\.waitForTimeout\(\d+\);",
        "replacement": r"await \1.scrollIntoViewIfNeeded();\n    await page.waitForLoadState('domcontentloaded');",
        "description": "Replace timeout after scroll with domcontentloaded"
    },
    # Pattern 3: Waiting for content to render
    {
        "pattern": r"// Wait for content to actually render.*?\n\s+await page\.waitForTimeout\(\d+\);",
        "replacement": "// Wait for content to actually render (network should settle)\n    await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {});",
        "description": "Replace content render timeout with networkidle"
    },
    # Pattern 4: Waiting after selection
    {
        "pattern": r"// (Give React time|Wait) .*?selection.*?\n\s+await page\.waitForTimeout\(\d+\);",
        "replacement": "// Wait for React to process selection\n    await page.waitForLoadState('networkidle', { timeout: 1000 }).catch(() => {});",
        "description": "Replace selection timeout with networkidle"
    },
    # Pattern 5: Waiting for state updates
    {
        "pattern": r"// Wait for state update.*?\n\s+await page\.waitForTimeout\(\d+\);",
        "replacement": "// Wait for state update\n    await page.waitForLoadState('networkidle', { timeout: 1000 }).catch(() => {});",
        "description": "Replace state update timeout with networkidle"
    },
    # Pattern 6: Waiting for events to render
    {
        "pattern": r"// Allow time for events to render.*?\n\s+await page\.waitForTimeout\(\d+\);",
        "replacement": "// Wait for events to render\n    await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});",
        "description": "Replace events render timeout with networkidle"
    },
    # Pattern 7: Waiting for animations
    {
        "pattern": r"// Wait for (\w+) animation.*?\n\s+await page\.waitForTimeout\(\d+\);",
        "replacement": r"// Wait for \1 animation to complete\n    await page.waitForLoadState('domcontentloaded');",
        "description": "Replace animation timeout with domcontentloaded"
    },
    # Pattern 8: Debounce waits
    {
        "pattern": r"await page\.waitForTimeout\(\d+\);\s*// Debounce",
        "replacement": "await page.waitForLoadState('networkidle', { timeout: 1000 }).catch(() => {}); // Debounce",
        "description": "Replace debounce timeout with networkidle"
    },
    # Pattern 9: Generic short timeouts (< 1000ms) - likely for UI updates
    {
        "pattern": r"await page\.waitForTimeout\(([1-9]\d{0,2})\);(?!\s*//)",
        "replacement": r"await page.waitForLoadState('domcontentloaded');",
        "description": "Replace short timeouts with domcontentloaded"
    },
    # Pattern 10: Long timeouts (>= 1000ms) - likely for network/processing
    {
        "pattern": r"await page\.waitForTimeout\((\d{4,})\);(?!\s*//)",
        "replacement": r"await page.waitForLoadState('networkidle', { timeout: \1 }).catch(() => {});",
        "description": "Replace long timeouts with networkidle"
    },
]

def fix_file(file_path: Path) -> tuple[int, list[str]]:
    """
    Fix waitForTimeout calls in a single file.
    Returns (number_of_replacements, list_of_changes)
    """
    content = file_path.read_text(encoding='utf-8')
    original_content = content
    changes = []
    
    for replacement_rule in REPLACEMENTS:
        pattern = replacement_rule["pattern"]
        replacement = replacement_rule["replacement"]
        desc = replacement_rule["description"]
        
        matches = list(re.finditer(pattern, content, re.DOTALL))
        if matches:
            content = re.sub(pattern, replacement, content, flags=re.DOTALL)
            changes.append(f"  - {desc}: {len(matches)} occurrence(s)")
    
    if content != original_content:
        file_path.write_text(content, encoding='utf-8')
        return (len(changes), changes)
    
    return (0, [])

def main():
    """Process all E2E test files."""
    e2e_dir = Path(__file__).parent / "e2e"
    
    if not e2e_dir.exists():
        print(f"❌ E2E directory not found: {e2e_dir}")
        return
    
    test_files = list(e2e_dir.glob("*.spec.ts"))
    print(f"Found {len(test_files)} E2E test files")
    print()
    
    total_changes = 0
    for test_file in sorted(test_files):
        num_changes, changes = fix_file(test_file)
        if num_changes > 0:
            print(f"✅ {test_file.name}:")
            for change in changes:
                print(change)
            print()
            total_changes += num_changes
        else:
            print(f"⚪ {test_file.name}: No changes needed")
    
    print()
    print(f"{'='*60}")
    print(f"Total files modified: {sum(1 for f in test_files if fix_file(f)[0] > 0)}")
    print(f"Total pattern replacements applied: {total_changes}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
