# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for enhanced anchor linking rules.

Tests the new anchor placement strategies:
- first, all, last, random, nth
"""
import pytest
from app.tasks.linking_processor import (
    select_occurrences_by_rule,
    insert_links,
    LinkToInsert
)


class TestSelectOccurrencesByRule:
    """Test suite for select_occurrences_by_rule function."""

    def test_first_rule_returns_first_occurrence(self):
        """Test 'first' rule returns only first occurrence."""
        occurrences = [10, 20, 30, 40, 50]

        result = select_occurrences_by_rule(occurrences, "first")

        assert result == [10]
        assert len(result) == 1

    def test_all_rule_returns_all_occurrences(self):
        """Test 'all' rule returns all occurrences."""
        occurrences = [10, 20, 30, 40, 50]

        result = select_occurrences_by_rule(occurrences, "all")

        assert result == [10, 20, 30, 40, 50]
        assert len(result) == 5

    def test_last_rule_returns_last_occurrence(self):
        """Test 'last' rule returns only last occurrence."""
        occurrences = [10, 20, 30, 40, 50]

        result = select_occurrences_by_rule(occurrences, "last")

        assert result == [50]
        assert len(result) == 1

    def test_random_rule_returns_one_occurrence(self):
        """Test 'random' rule returns one random occurrence."""
        occurrences = [10, 20, 30, 40, 50]

        result = select_occurrences_by_rule(occurrences, "random")

        assert len(result) == 1
        assert result[0] in occurrences

    def test_nth_rule_every_second(self):
        """Test 'nth:2' rule returns every 2nd occurrence."""
        occurrences = [10, 20, 30, 40, 50, 60]

        result = select_occurrences_by_rule(occurrences, "nth:2")

        # Should return 2nd, 4th, 6th (indices 1, 3, 5)
        assert result == [20, 40, 60]

    def test_nth_rule_every_third(self):
        """Test 'nth:3' rule returns every 3rd occurrence."""
        occurrences = [10, 20, 30, 40, 50, 60, 70, 80, 90]

        result = select_occurrences_by_rule(occurrences, "nth:3")

        # Should return 3rd, 6th, 9th (indices 2, 5, 8)
        assert result == [30, 60, 90]

    def test_nth_rule_with_large_n(self):
        """Test 'nth:N' where N is larger than occurrence count."""
        occurrences = [10, 20, 30]

        result = select_occurrences_by_rule(occurrences, "nth:5")

        # Should return nothing since there's no 5th occurrence
        assert result == []

    def test_nth_rule_invalid_format_falls_back_to_first(self):
        """Test invalid 'nth:' format falls back to first."""
        occurrences = [10, 20, 30, 40]

        # Invalid format
        result = select_occurrences_by_rule(occurrences, "nth:abc")

        assert result == [10]  # Fallback to first

    def test_empty_occurrences_returns_empty(self):
        """Test empty occurrence list returns empty result."""
        result = select_occurrences_by_rule([], "all")

        assert result == []

    def test_single_occurrence_works_with_all_rules(self):
        """Test all rules work correctly with single occurrence."""
        occurrences = [10]

        assert select_occurrences_by_rule(occurrences, "first") == [10]
        assert select_occurrences_by_rule(occurrences, "all") == [10]
        assert select_occurrences_by_rule(occurrences, "last") == [10]
        assert select_occurrences_by_rule(occurrences, "random") == [10]
        assert select_occurrences_by_rule(occurrences, "nth:1") == [10]

    def test_default_rule_is_first(self):
        """Test that default behavior (no rule or invalid) is 'first'."""
        occurrences = [10, 20, 30]

        # No rule specified
        result = select_occurrences_by_rule(occurrences)
        assert result == [10]

        # Invalid rule
        result = select_occurrences_by_rule(occurrences, "invalid")
        assert result == [10]

    def test_nth_rule_with_n_equals_1(self):
        """Test 'nth:1' returns all occurrences (every 1st)."""
        occurrences = [10, 20, 30, 40]

        result = select_occurrences_by_rule(occurrences, "nth:1")

        # Every 1st occurrence = all
        assert result == [10, 20, 30, 40]

    def test_random_rule_multiple_calls_vary(self):
        """Test 'random' rule produces different results across calls."""
        occurrences = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]

        results = set()
        for _ in range(20):
            result = select_occurrences_by_rule(occurrences, "random")
            results.add(result[0])

        # Should get at least 3 different values out of 10 possible
        assert len(results) >= 3


class TestInsertLinksWithAnchorRules:
    """Test insert_links function with different anchor rules."""

    def test_insert_links_with_first_rule(self):
        """Test inserting links with 'first' anchor rule."""
        content = "<p>Python is great. Python is powerful. Python is popular.</p>"
        links = [
            LinkToInsert(anchor="Python", url="https://python.org", link_type="external")
        ]
        config = {"anchorRule": "first"}

        result, metadata = insert_links(content, links, config)

        # Should only link first occurrence
        assert result.count('<a href="https://python.org"') == 1
        assert metadata["totalLinksInserted"] == 1

    def test_insert_links_with_all_rule(self):
        """Test inserting links with 'all' anchor rule."""
        content = "<p>Python is great. Python is powerful. Python is popular.</p>"
        links = [
            LinkToInsert(anchor="Python", url="https://python.org", link_type="external")
        ]
        config = {
            "anchorRule": "all",
            "maxExternalLinksPerK": 350  # With ~9 words: max(1, int((9/1000) * 350)) = 3 links allowed
        }

        result, metadata = insert_links(content, links, config)

        # Should link all occurrences
        assert result.count('<a href="https://python.org"') == 3
        assert metadata["totalLinksInserted"] == 3

    def test_insert_links_with_last_rule(self):
        """Test inserting links with 'last' anchor rule."""
        content = "<p>Python is great. Python is powerful. Python is popular.</p>"
        links = [
            LinkToInsert(anchor="Python", url="https://python.org", link_type="external")
        ]
        config = {"anchorRule": "last"}

        result, metadata = insert_links(content, links, config)

        # Should only link last occurrence
        assert result.count('<a href="https://python.org"') == 1
        # The last occurrence should be linked
        assert '<a href="https://python.org"' in result
        assert metadata["totalLinksInserted"] == 1

    def test_insert_links_with_nth_rule(self):
        """Test inserting links with 'nth:2' anchor rule."""
        content = "<p>Go is fast. Go is simple. Go is concurrent. Go is modern. Go is awesome.</p>"
        links = [
            LinkToInsert(anchor="Go", url="https://go.dev", link_type="external")
        ]
        config = {
            "anchorRule": "nth:2",
            "maxExternalLinksPerK": 200  # With ~15 words: max(1, int((15/1000) * 200)) = 3 links allowed
        }

        result, metadata = insert_links(content, links, config)

        # Should link 2nd and 4th occurrences
        assert result.count('<a href="https://go.dev"') == 2
        assert metadata["totalLinksInserted"] == 2

    def test_insert_links_respects_density_limits_with_all_rule(self):
        """Test that density limits are respected even with 'all' rule."""
        # 100 words with many anchor occurrences
        content = "<p>" + " ".join(["Python test"] * 50) + "</p>"
        links = [
            LinkToInsert(anchor="Python", url="https://python.org", link_type="external")
        ]
        config = {
            "anchorRule": "all",
            "maxExternalLinksPerK": 2  # Max 2 per 1000 words = 0.2 per 100 words = 1 max
        }

        result, metadata = insert_links(content, links, config)

        # Despite 'all' rule, density limit should cap it
        assert metadata["totalLinksInserted"] <= 2  # At most 1 for this word count

    def test_anchor_rule_default_behavior(self):
        """Test that missing anchor rule defaults to 'first'."""
        content = "<p>Rust is safe. Rust is fast. Rust is concurrent.</p>"
        links = [
            LinkToInsert(anchor="Rust", url="https://rust-lang.org", link_type="external")
        ]
        config = {}  # No anchorRule specified

        result, metadata = insert_links(content, links, config)

        # Should default to first only
        assert result.count('<a href="https://rust-lang.org"') == 1

    def test_multiple_links_with_different_anchors(self):
        """Test multiple links with anchor rule work correctly."""
        content = """
        <p>Python is great for data science and machine learning. JavaScript is versatile
        for web development. Python is powerful with its extensive libraries. JavaScript is
        everywhere in modern web applications. Python is popular among beginners and experts
        alike. JavaScript is essential for frontend development. Learning programming languages
        like these opens many career opportunities. Data analysis with statistical methods and
        visualization tools helps make informed decisions. Web applications require robust
        backend systems and responsive user interfaces. Software engineering practices improve
        code quality and maintainability. Modern development workflows include version control,
        testing frameworks, and continuous integration. Cloud computing platforms enable scalable
        deployments and efficient resource management. Open source communities contribute valuable
        tools and libraries for developers worldwide. Technical documentation helps teams collaborate
        effectively and maintain codebases over time. Performance optimization ensures applications
        run smoothly under various conditions. Security best practices protect user data and system
        integrity. Code reviews and pair programming enhance team knowledge sharing. Automated testing
        catches bugs early in the development cycle. Agile methodologies promote iterative development
        and frequent feedback. User experience design creates intuitive and accessible interfaces.
        Database management systems store and retrieve data efficiently. API design enables different
        systems to communicate and integrate seamlessly. Mobile development reaches users across
        multiple platforms and devices. DevOps practices streamline deployment and operational workflows.</p>
        """
        links = [
            LinkToInsert(anchor="Python", url="https://python.org", link_type="external"),
            LinkToInsert(anchor="JavaScript", url="https://javascript.info", link_type="external")
        ]
        config = {
            "anchorRule": "all",
            "maxExternalLinksPerK": 50  # With ~250 words: max(1, int((250/1000) * 50)) = 12 links allowed
        }

        result, metadata = insert_links(content, links, config)

        # Both anchors should be linked all occurrences
        assert result.count('<a href="https://python.org"') == 3
        assert result.count('<a href="https://javascript.info"') == 3
        assert metadata["totalLinksInserted"] == 6


class TestAnchorRuleEdgeCases:
    """Test edge cases for anchor rules."""

    def test_nth_with_zero_or_negative(self):
        """Test nth rule handles invalid N values."""
        occurrences = [10, 20, 30]

        # Zero should fall back to first
        result = select_occurrences_by_rule(occurrences, "nth:0")
        assert result == [10]

        # Negative should fall back to first
        result = select_occurrences_by_rule(occurrences, "nth:-1")
        assert result == [10]

    def test_case_insensitive_anchor_matching(self):
        """Test that anchor matching is case-insensitive."""
        content = "<p>PYTHON is great. Python is powerful. python is popular.</p>"
        links = [
            LinkToInsert(anchor="python", url="https://python.org", link_type="external")
        ]
        config = {
            "anchorRule": "all",
            "maxExternalLinksPerK": 350  # With ~9 words: max(1, int((9/1000) * 350)) = 3 links allowed
        }

        result, metadata = insert_links(content, links, config)

        # Should match all case variations
        assert result.count('<a href="https://python.org"') == 3
        # Should preserve original case
        assert 'PYTHON</a>' in result
        assert 'Python</a>' in result
        assert 'python</a>' in result

