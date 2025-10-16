#!/usr/bin/env python3
"""
Fix mock structure issues in moderation tests
"""

import re

def fix_mock_fixtures():
    """Fix mock fixtures to return proper dict structure"""
    filepath = "tests/test_moderation_service.py"

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # Fix mock_openai_violent_response
    content = re.sub(
        r'@pytest\.fixture\s+def mock_openai_violent_response\(\):\s+"""Mock OpenAI Moderation API response for violent content"""\s+return MagicMock\(\s+results=\[\s+MagicMock\(\s+flagged=True,\s+categories=MagicMock\(\s+violence=True,\s+hate=False,\s+harassment=False,\s+self_harm=False,\s+sexual=False,\s+\*\*\{"self-harm": False\}\s+\),\s+category_scores=MagicMock\(\s+violence=0\.95,\s+hate=0\.01,\s+harassment=0\.02,\s+self_harm=0\.01,\s+sexual=0\.01,\s+\*\*\{"self-harm": 0\.01\}\s+\)\s+\)\s+\]\s+\)',
        '''@pytest.fixture
def mock_openai_violent_response():
    """Mock OpenAI Moderation API response for violent content"""
    mock_categories = MagicMock()
    mock_categories.model_dump.return_value = {
        "violence": True,
        "hate": False,
        "harassment": False,
        "self-harm": False,
        "self_harm": False,
        "sexual": False
    }

    mock_scores = MagicMock()
    mock_scores.model_dump.return_value = {
        "violence": 0.95,
        "hate": 0.01,
        "harassment": 0.02,
        "self-harm": 0.01,
        "self_harm": 0.01,
        "sexual": 0.01
    }

    mock_result = MagicMock()
    mock_result.flagged = True
    mock_result.categories = mock_categories
    mock_result.category_scores = mock_scores

    return MagicMock(results=[mock_result])''',
        content,
        flags=re.DOTALL
    )

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Fixed mock_openai_violent_response")
        return True

    print("⚠️ Could not find pattern to replace")
    return False

def main():
    print("🔧 Fixing mock structure in moderation tests...\n")

    if fix_mock_fixtures():
        print("\n✅ Fixes applied! Run tests again.")
    else:
        print("\n❌ Manual fix needed - pattern not found")
        print("\nThe issue is that MagicMock().model_dump() doesn't work.")
        print("We need mocks that have model_dump() return actual dicts.")

if __name__ == "__main__":
    main()
