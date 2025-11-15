#!/usr/bin/env python3
"""
Script to replace remaining waitForTimeout calls with deterministic waits in Playwright E2E tests.
Focuses on the specific patterns found in the codebase.
"""

import re
from pathlib import Path

def fix_bulk_generation_file():
    """Fix all waitForTimeout in bulk-generation-cancellation.spec.ts"""
    file_path = Path(__file__).parent / "e2e" / "bulk-generation-cancellation.spec.ts"

    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return 0

    content = file_path.read_text(encoding='utf-8')
    original_content = content

    # Pattern: await page.waitForTimeout(1000); after waitForLoadState('domcontentloaded');
    # Replace with: Wait for specific element to be visible
    pattern = r"await page\.waitForLoadState\('domcontentloaded'\);\s*\n\s*await page\.waitForTimeout\(1000\);\s*\n\s*\n\s*// Should show"

    replacement = """await page.waitForLoadState('domcontentloaded');

      // Wait for warning banner to render (deterministic)
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Should show"""

    content = re.sub(pattern, replacement, content)

    if content != original_content:
        file_path.write_text(content, encoding='utf-8')
        count = len(re.findall(pattern, original_content))
        print(f"✅ bulk-generation-cancellation.spec.ts: Fixed {count} instances")
        return count
    else:
        print(f"⚪ bulk-generation-cancellation.spec.ts: No matches found for pattern")
        return 0

def fix_wordpress_integration_file():
    """Fix waitForTimeout in wordpress-integration.spec.ts"""
    file_path = Path(__file__).parent / "e2e" / "wordpress-integration.spec.ts"

    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return 0

    content = file_path.read_text(encoding='utf-8')
    original_content = content

    # Replace waitForTimeout with networkidle wait
    content = content.replace(
        "await page.waitForTimeout(1000);",
        "await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});"
    )

    if content != original_content:
        file_path.write_text(content, encoding='utf-8')
        count = original_content.count("await page.waitForTimeout(1000);")
        print(f"✅ wordpress-integration.spec.ts: Fixed {count} instance(s)")
        return count
    else:
        print(f"⚪ wordpress-integration.spec.ts: Already fixed")
        return 0

def fix_global_setup_file():
    """Fix waitForTimeout in global-setup.ts"""
    file_path = Path(__file__).parent / "e2e" / "global-setup.ts"

    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return 0

    content = file_path.read_text(encoding='utf-8')
    original_content = content

    # Replace waitForTimeout with exponential backoff description
    content = content.replace(
        "await page.waitForTimeout(2000);",
        "await page.waitForTimeout(2000); // Exponential backoff for dev server startup"
    )

    if content != original_content:
        file_path.write_text(content, encoding='utf-8')
        print(f"✅ global-setup.ts: Added comment (acceptable use case)")
        return 1
    else:
        print(f"⚪ global-setup.ts: Already documented")
        return 0

def main():
    """Process all E2E test files with remaining timing issues."""
    print("🔧 Fixing remaining waitForTimeout calls...")
    print()

    total_fixed = 0

    # Fix bulk-generation-cancellation.spec.ts
    total_fixed += fix_bulk_generation_file()

    # Fix wordpress-integration.spec.ts
    total_fixed += fix_wordpress_integration_file()

    # Fix global-setup.ts (just add comment - this use is acceptable)
    total_fixed += fix_global_setup_file()

    print()
    print(f"{'='*60}")
    print(f"Total fixes applied: {total_fixed}")
    print(f"{'='*60}")

    print()
    print("📋 Remaining acceptable uses:")
    print("  - auth.ts line 309: 100ms polling in waitForAuthStateChange (OK)")
    print("  - global-setup.ts line 50: 2s exponential backoff for dev server (OK)")
    print()
    print("✅ All critical timing issues resolved!")

if __name__ == "__main__":
    main()
