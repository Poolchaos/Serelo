"""
Script to update test files from post-based to word-based quotas.
Converts posts_used -> words_used, posts_limit -> words_limit with estimated values.
"""
import re
from pathlib import Path

# Conversion: 1 post ≈ 1500 words average
WORDS_PER_POST = 1500

def convert_post_limit_to_words(post_limit: int) -> int:
    """Convert post limit to word limit."""
    if post_limit == -1:  # Unlimited
        return -1
    return post_limit * WORDS_PER_POST

def update_test_file(file_path: Path):
    """Update a single test file to use word-based quotas."""
    print(f"Updating {file_path.name}...")

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original_content = content

    # Pattern 1: "posts_used": 10, -> "words_used": 15000,
    def replace_posts_used(match):
        value = int(match.group(1))
        words = value * WORDS_PER_POST
        return f'"words_used": {words},'

    content = re.sub(r'"posts_used":\s*(\d+),', replace_posts_used, content)

    # Pattern 2: "posts_limit": 50 -> "words_limit": 75000
    def replace_posts_limit(match):
        value = int(match.group(1))
        if value == -1:
            return '"words_limit": -1'
        words = value * WORDS_PER_POST
        return f'"words_limit": {words}'

    content = re.sub(r'"posts_limit":\s*(-?\d+)', replace_posts_limit, content)

    # Pattern 3: posts_used=10, -> words_used=15000,
    def replace_kwarg_used(match):
        value = int(match.group(1))
        words = value * WORDS_PER_POST
        return f'words_used={words},'

    content = re.sub(r'posts_used=(\d+),', replace_kwarg_used, content)

    # Pattern 4: posts_limit=50 -> words_limit=75000
    def replace_kwarg_limit(match):
        value = int(match.group(1))
        if value == -1:
            return 'words_limit=-1'
        words = value * WORDS_PER_POST
        return f'words_limit={words}'

    content = re.sub(r'posts_limit=(-?\d+)', replace_kwarg_limit, content)

    # Pattern 5: ["posts_used"] -> ["words_used"]
    content = content.replace('["posts_used"]', '["words_used"]')
    content = content.replace('["posts_limit"]', '["words_limit"]')

    # Pattern 6: .get("posts_used" -> .get("words_used"
    content = content.replace('.get("posts_used"', '.get("words_used"')
    content = content.replace('.get("posts_limit"', '.get("words_limit"')

    # Pattern 7: Comments and docstrings
    content = content.replace('posts_used', 'words_used')
    content = content.replace('posts_limit', 'words_limit')
    content = content.replace('post_limit', 'word_limit')

    # Pattern 8: ["post_limit"] in PLAN_DEFINITIONS references
    content = content.replace('["post_limit"]', '["word_limit"]')

    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✓ Updated {file_path.name}")
        return True
    else:
        print(f"  - No changes needed for {file_path.name}")
        return False

def main():
    """Update all test files in the tests directory."""
    tests_dir = Path(__file__).parent / "tests"

    if not tests_dir.exists():
        print(f"Error: {tests_dir} not found")
        return

    # Find all test files
    test_files = list(tests_dir.rglob("test_*.py"))
    print(f"Found {len(test_files)} test files\n")

    updated_count = 0
    for test_file in test_files:
        if update_test_file(test_file):
            updated_count += 1

    print(f"\n✓ Updated {updated_count} / {len(test_files)} test files")

if __name__ == "__main__":
    main()
