#!/usr/bin/env python3
"""
Fix all moderation service test patches to directly patch the client
"""

import re

def fix_all_moderation_patches():
    """Replace all 'with patch' blocks with direct client patching"""
    filepath = "tests/test_moderation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Pattern to match the whole with patch block
    # Matches: with patch(...) as mock_openai_class:\n            mock_client = MagicMock()...\n            mock_openai_class.return_value = mock_client\n\n            result = await...
    pattern = r'''        with patch\("app\.services\.moderation_service\.AsyncOpenAI"\) as mock_openai_class:
            mock_client = MagicMock\(\)
            mock_client\.moderations = MagicMock\(\)
            mock_client\.moderations\.create = AsyncMock\(return_value=([^)]+)\)
            mock_openai_class\.return_value = mock_client

            result = await (moderation_service\.[^(]+)\('''

    replacement = r'''        # Patch the client's moderations.create method directly
        moderation_service.client.moderations.create = AsyncMock(return_value=\1)

        result = await \2('''

    content = re.sub(pattern, replacement, content)

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        # Count changes
        changes = len(re.findall(r'# Patch the client\'s moderations\.create method directly', content))
        print(f"✅ Fixed {changes} test patches in moderation tests")
        return True

    print("⚠️ No patches found to fix")
    return False

def main():
    print("🔧 Fixing all moderation test patches...\n")

    if fix_all_moderation_patches():
        print("\n✅ All patches fixed!")
        print("\nRun tests:")
        print("docker-compose exec api pytest tests/test_moderation_service.py --tb=no -q")
    else:
        print("\n❌ No changes made")

if __name__ == "__main__":
    main()
