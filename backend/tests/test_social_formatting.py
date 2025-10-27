# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for social media content formatting.

Tests the _format_for_social_media function that converts blog content
to platform-specific formats for LinkedIn and Facebook.

Test coverage:
- Character limit enforcement (LinkedIn: 3000, Facebook: 63206)
- Markdown to social media format conversion
- Image placeholder insertion
- Link attachment formatting
- Proper content truncation at sentence boundaries
"""
import pytest
from app.tasks.generation import _format_for_social_media


class TestSocialMediaFormatting:
    """Test suite for social media content formatting."""

    @pytest.fixture
    def sample_blog_content(self):
        """Sample blog post content with markdown formatting."""
        return """# Introduction to Python Testing

Python testing is essential for writing reliable code. In this guide, we'll explore pytest.

## Why Testing Matters

Testing helps you:
- Catch bugs early in development
- Refactor code with confidence
- Document expected behavior
- Improve code quality

## Getting Started

Here's how to install pytest:

```python
pip install pytest
```

Then create your first test:

```python
def test_addition():
    assert 1 + 1 == 2
```

## Best Practices

Always write tests for:
1. Edge cases
2. Error handling
3. Main functionality

Remember to *test early* and **test often** for best results!
"""

    @pytest.fixture
    def long_content(self):
        """Generate content that exceeds LinkedIn's character limit."""
        # Create content > 3000 characters
        paragraph = "This is a sample paragraph about Python programming. " * 20
        return "\n\n".join([f"## Section {i}\n\n{paragraph}" for i in range(1, 11)])

    def test_basic_formatting_linkedin(self, sample_blog_content):
        """Test basic markdown to LinkedIn format conversion."""
        result = _format_for_social_media(
            content=sample_blog_content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Verify markdown headings are converted
        assert "# Introduction" not in result
        assert "## Why Testing" not in result

        # Verify code blocks are removed
        assert "```python" not in result
        assert "pip install pytest" not in result

        # Verify bullet points are converted
        assert "- Catch bugs" not in result
        assert "• " in result or "Catch bugs" in result

        # Verify it's a string and not empty
        assert isinstance(result, str)
        assert len(result) > 0

    def test_basic_formatting_facebook(self, sample_blog_content):
        """Test basic markdown to Facebook format conversion."""
        result = _format_for_social_media(
            content=sample_blog_content,
            channel="facebook",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Similar checks as LinkedIn
        assert "```" not in result
        assert isinstance(result, str)
        assert len(result) > 0

    def test_character_limit_linkedin(self, long_content):
        """Test LinkedIn character limit enforcement (3000 chars)."""
        result = _format_for_social_media(
            content=long_content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Should be truncated to around 3000 characters
        assert len(result) <= 3000
        # Should not cut in the middle of a word
        assert not result.endswith(" ")

    def test_character_limit_facebook(self, long_content):
        """Test Facebook character limit (63206 chars - practically unlimited)."""
        result = _format_for_social_media(
            content=long_content,
            channel="facebook",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Facebook limit is very high, content should not be truncated
        assert len(result) <= 63206

    def test_image_placeholder_insertion(self, sample_blog_content):
        """Test image placeholder insertion for social posts."""
        result = _format_for_social_media(
            content=sample_blog_content,
            channel="linkedin",
            include_image_placeholder=True,
            link_attachment=None
        )

        # Verify image placeholder is inserted
        assert "[IMAGE:" in result
        assert "visual representation" in result.lower() or "IMAGE" in result

    def test_link_attachment_formatting(self, sample_blog_content):
        """Test link attachment formatting."""
        test_url = "https://example.com/learn-more"
        result = _format_for_social_media(
            content=sample_blog_content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=test_url
        )

        # Verify link is appended
        assert test_url in result
        assert "🔗" in result

    def test_combined_features(self, sample_blog_content):
        """Test image placeholder and link attachment together."""
        test_url = "https://example.com/python-testing"
        result = _format_for_social_media(
            content=sample_blog_content,
            channel="linkedin",
            include_image_placeholder=True,
            link_attachment=test_url
        )

        # Both features should be present
        assert "[IMAGE:" in result
        assert test_url in result
        assert "🔗" in result

    def test_empty_content(self):
        """Test handling of empty content."""
        result = _format_for_social_media(
            content="",
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        assert result == ""

    def test_content_with_multiple_blank_lines(self):
        """Test removal of excessive blank lines."""
        content = "Paragraph 1\n\n\n\n\nParagraph 2\n\n\n\nParagraph 3"
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Should reduce multiple blank lines to maximum 2 newlines
        assert "\n\n\n" not in result

    def test_code_block_removal(self):
        """Test removal of code blocks."""
        content = """
Here's some code:

```python
def hello():
    print("Hello, World!")
```

And inline `code` too.
"""
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Code blocks should be removed
        assert "```" not in result
        assert "def hello():" not in result
        # Inline code backticks should be removed
        assert "`" not in result

    def test_bullet_point_conversion(self):
        """Test conversion of markdown bullet points."""
        content = """
Key points:
- First point
- Second point
* Third point with asterisk
"""
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Bullet points should be converted to bullets
        assert "• " in result

    def test_truncation_at_sentence_boundary(self):
        """Test that truncation happens at sentence boundaries when possible."""
        # Create content that will exceed limit
        long_sentence = "This is a very long sentence. " * 200
        result = _format_for_social_media(
            content=long_sentence,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Should be truncated
        assert len(result) <= 3000
        # Should end with period (sentence boundary) or ellipsis
        assert result.endswith('.') or result.endswith('...')

    def test_heading_conversion(self):
        """Test conversion of markdown headings."""
        content = """# Main Title
## Subtitle
### Smaller Heading

Content here.
"""
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Headings should be converted (no # symbols)
        assert "#" not in result
        # Heading text should still be present
        assert "Main Title" in result
        assert "Subtitle" in result

    def test_link_attachment_with_long_content(self, long_content):
        """Test link attachment doesn't get truncated with long content."""
        test_url = "https://example.com/important-link"
        result = _format_for_social_media(
            content=long_content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=test_url
        )

        # Link should be present even with truncated content
        assert test_url in result

    def test_unknown_channel_defaults_to_safe_limit(self):
        """Test that unknown channel uses safe default character limit."""
        content = "A" * 5000
        result = _format_for_social_media(
            content=content,
            channel="unknown_platform",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Should default to LinkedIn's conservative limit
        assert len(result) <= 3000


class TestSocialMediaEdgeCases:
    """Test edge cases and error conditions."""

    def test_none_link_attachment(self):
        """Test that None link attachment is handled gracefully."""
        content = "Test content"
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        assert "🔗" not in result

    def test_content_shorter_than_limit(self):
        """Test that short content is not modified unnecessarily."""
        content = "Short post about Python testing."
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Should preserve the content
        assert "Python testing" in result
        assert len(result) <= len(content) + 50  # Allow some formatting overhead

    def test_special_characters_preserved(self):
        """Test that special characters are preserved."""
        content = "Testing with émojis 🎉 and spëcial çharacters!"
        result = _format_for_social_media(
            content=content,
            channel="linkedin",
            include_image_placeholder=False,
            link_attachment=None
        )

        assert "🎉" in result
        assert "émojis" in result

