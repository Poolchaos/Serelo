# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Unit tests for anchor text rule engine."""
import pytest
from app.tasks.linking_processor import (
    apply_anchor_rule,
    parse_anchor_rule_string
)


class TestApplyAnchorRule:
    """Test apply_anchor_rule function with all rule types."""

    def test_link_none_rule(self):
        """link-none should return empty list."""
        anchors = ["API security", "secure APIs", "API protection"]
        rule = {"type": "link-none"}

        result = apply_anchor_rule(anchors, rule)
        assert result == []

    def test_link_all_rule(self):
        """link-all should return all anchors."""
        anchors = ["API security", "secure APIs", "API protection"]
        rule = {"type": "link-all"}

        result = apply_anchor_rule(anchors, rule)
        assert result == anchors
        assert len(result) == 3

    def test_link_first_n_rule(self):
        """link-first-n should return first N anchors."""
        anchors = ["first", "second", "third", "fourth", "fifth"]
        rule = {"type": "link-first-n", "n": 3}

        result = apply_anchor_rule(anchors, rule)
        assert result == ["first", "second", "third"]
        assert len(result) == 3

    def test_link_first_n_with_n_equals_1(self):
        """link-first-n with n=1 should return first anchor only."""
        anchors = ["API security", "secure APIs", "API protection"]
        rule = {"type": "link-first-n", "n": 1}

        result = apply_anchor_rule(anchors, rule)
        assert result == ["API security"]
        assert len(result) == 1

    def test_link_first_n_exceeds_length(self):
        """link-first-n with n > len should return all anchors."""
        anchors = ["first", "second"]
        rule = {"type": "link-first-n", "n": 10}

        result = apply_anchor_rule(anchors, rule)
        assert result == anchors
        assert len(result) == 2

    def test_link_range_rule(self):
        """link-range should return anchors in specified range."""
        anchors = ["first", "second", "third", "fourth", "fifth"]
        rule = {"type": "link-range", "start": 1, "end": 3}

        result = apply_anchor_rule(anchors, rule)
        assert result == ["second", "third"]
        assert len(result) == 2

    def test_link_range_start_zero(self):
        """link-range with start=0 should include first element."""
        anchors = ["first", "second", "third"]
        rule = {"type": "link-range", "start": 0, "end": 2}

        result = apply_anchor_rule(anchors, rule)
        assert result == ["first", "second"]

    def test_link_range_end_equals_length(self):
        """link-range with end=len should include up to last element."""
        anchors = ["first", "second", "third"]
        rule = {"type": "link-range", "start": 1, "end": 3}

        result = apply_anchor_rule(anchors, rule)
        assert result == ["second", "third"]

    def test_link_range_exceeds_bounds(self):
        """link-range with out-of-bounds values should clamp to valid range."""
        anchors = ["first", "second", "third"]
        rule = {"type": "link-range", "start": -1, "end": 10}

        result = apply_anchor_rule(anchors, rule)
        assert result == anchors  # Should clamp to [0:3]

    def test_empty_anchor_list(self):
        """All rules should handle empty anchor list gracefully."""
        anchors = []

        # Test all rule types
        assert apply_anchor_rule(anchors, {"type": "link-none"}) == []
        assert apply_anchor_rule(anchors, {"type": "link-all"}) == []
        assert apply_anchor_rule(anchors, {"type": "link-first-n", "n": 3}) == []
        assert apply_anchor_rule(anchors, {"type": "link-range", "start": 0, "end": 5}) == []

    def test_unknown_rule_type_defaults_to_link_all(self):
        """Unknown rule type should default to link-all."""
        anchors = ["first", "second", "third"]
        rule = {"type": "unknown-rule"}

        result = apply_anchor_rule(anchors, rule)
        assert result == anchors


class TestParseAnchorRuleString:
    """Test parse_anchor_rule_string function."""

    def test_parse_link_none(self):
        """Parse 'link-none' string."""
        result = parse_anchor_rule_string("link-none")
        assert result == {"type": "link-none"}

    def test_parse_link_all(self):
        """Parse 'link-all' string."""
        result = parse_anchor_rule_string("link-all")
        assert result == {"type": "link-all"}

    def test_parse_link_first_n(self):
        """Parse 'link-first-n:N' string."""
        result = parse_anchor_rule_string("link-first-n:3")
        assert result == {"type": "link-first-n", "n": 3}

        result = parse_anchor_rule_string("link-first-n:1")
        assert result == {"type": "link-first-n", "n": 1}

        result = parse_anchor_rule_string("link-first-n:10")
        assert result == {"type": "link-first-n", "n": 10}

    def test_parse_link_range(self):
        """Parse 'link-range:START:END' string."""
        result = parse_anchor_rule_string("link-range:1:3")
        assert result == {"type": "link-range", "start": 1, "end": 3}

        result = parse_anchor_rule_string("link-range:0:5")
        assert result == {"type": "link-range", "start": 0, "end": 5}

    def test_invalid_format_defaults_to_link_all(self):
        """Invalid format should default to link-all."""
        result = parse_anchor_rule_string("invalid-format")
        assert result == {"type": "link-all"}


class TestAnchorRuleIntegration:
    """Integration tests combining parsing and applying rules."""

    def test_full_workflow_link_first_n(self):
        """Test full workflow: parse string → apply rule."""
        anchors = ["API security", "secure APIs", "API protection", "API best practices"]
        rule_string = "link-first-n:2"

        rule = parse_anchor_rule_string(rule_string)
        result = apply_anchor_rule(anchors, rule)

        assert result == ["API security", "secure APIs"]

    def test_full_workflow_link_range(self):
        """Test full workflow: parse string → apply rule."""
        anchors = ["first", "second", "third", "fourth", "fifth"]
        rule_string = "link-range:2:4"

        rule = parse_anchor_rule_string(rule_string)
        result = apply_anchor_rule(anchors, rule)

        assert result == ["third", "fourth"]

    def test_realistic_scenario(self):
        """Test realistic scenario with multiple anchor texts."""
        # Simulate link library entry with 5 anchor text variations
        anchors = [
            "OAuth 2.0",
            "OAuth 2.0 authentication",
            "OAuth authentication",
            "OAuth 2.0 guide",
            "OAuth 2.0 tutorial"
        ]

        # User wants to link first 3 variations
        rule_string = "link-first-n:3"
        rule = parse_anchor_rule_string(rule_string)
        selected_anchors = apply_anchor_rule(anchors, rule)

        assert selected_anchors == [
            "OAuth 2.0",
            "OAuth 2.0 authentication",
            "OAuth authentication"
        ]
        assert len(selected_anchors) == 3

