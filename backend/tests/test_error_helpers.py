"""
Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
All Rights Reserved

Tests for error_helpers.py - CSV error enhancement system
"""

import pytest
from app.core.error_helpers import (
    ErrorCategory,
    ErrorSeverity,
    CSVErrorHelper
)


class TestErrorEnums:
    """Test ErrorCategory and ErrorSeverity enums"""

    def test_error_category_values(self):
        """Test all ErrorCategory enum values exist"""
        assert ErrorCategory.VALIDATION == "validation"
        assert ErrorCategory.MODERATION == "moderation"
        assert ErrorCategory.QUOTA == "quota"
        assert ErrorCategory.SYSTEM == "system"
        assert ErrorCategory.MISSING_DATA == "missing_data"

    def test_error_severity_values(self):
        """Test all ErrorSeverity enum values exist"""
        assert ErrorSeverity.ERROR == "error"
        assert ErrorSeverity.WARNING == "warning"


class TestErrorSuggestions:
    """Test error suggestion generation"""

    def test_error_suggestion_has_required_fields(self):
        """Verify generated suggestions have all required fields"""
        required_fields = {'suggestion', 'docsUrl', 'category', 'severity'}

        # Test a few known error types
        error_types = ['missing_topic', 'invalid_voice', 'moderation_flag']

        for error_type in error_types:
            result = CSVErrorHelper.get_error_suggestion(error_type, {})
            assert required_fields.issubset(result.keys()), \
                f"{error_type} missing required fields: {required_fields - result.keys()}"
            assert isinstance(result['suggestion'], str)
            assert isinstance(result['docsUrl'], str)
            assert isinstance(result['category'], ErrorCategory)
            assert isinstance(result['severity'], ErrorSeverity)

    def test_docs_urls_are_valid(self):
        """Verify docs URLs are properly formatted"""
        error_types = ['missing_topic', 'invalid_voice', 'invalid_length']

        for error_type in error_types:
            result = CSVErrorHelper.get_error_suggestion(error_type, {})
            docs_url = result['docsUrl']
            assert docs_url.startswith('/help-center/') or docs_url.startswith('http'), \
                f"{error_type} has invalid docs URL: {docs_url}"


class TestCSVErrorHelper:
    """Test CSVErrorHelper class methods"""

    def test_get_error_suggestion_missing_topic(self):
        """Test suggestion for missing_topic error"""
        result = CSVErrorHelper.get_error_suggestion("missing_topic", {})

        assert result is not None
        assert 'suggestion' in result
        assert 'docsUrl' in result
        assert 'category' in result
        assert 'severity' in result
        assert result['category'] == ErrorCategory.VALIDATION
        assert result['severity'] == ErrorSeverity.ERROR
        assert 'topic' in result['suggestion'].lower()

    def test_get_error_suggestion_invalid_voice(self):
        """Test suggestion for invalid_voice error"""
        context = {'allowed_voices': ['Professional', 'Casual', 'Witty', 'Technical']}
        result = CSVErrorHelper.get_error_suggestion("invalid_voice", context)

        assert result is not None
        assert result['category'] == ErrorCategory.VALIDATION
        assert result['severity'] == ErrorSeverity.WARNING
        assert 'Professional' in result['suggestion']
        assert 'Casual' in result['suggestion']
        assert 'case-sensitive' in result['suggestion']

    def test_get_error_suggestion_content_policy_violation(self):
        """Test suggestion for content_policy_violation error"""
        result = CSVErrorHelper.get_error_suggestion("content_policy_violation", {})

        assert result is not None
        assert result['category'] == ErrorCategory.MODERATION
        assert result['severity'] == ErrorSeverity.ERROR
        assert 'policy' in result['suggestion'].lower()

    def test_get_error_suggestion_quota_exceeded(self):
        """Test suggestion for quota_exceeded error"""
        result = CSVErrorHelper.get_error_suggestion("quota_exceeded", {})

        assert result is not None
        assert result['category'] == ErrorCategory.QUOTA
        assert result['severity'] == ErrorSeverity.ERROR
        assert 'quota' in result['suggestion'].lower() or 'plan' in result['suggestion'].lower()

    def test_get_error_suggestion_unknown_type(self):
        """Test fallback for unknown error type"""
        result = CSVErrorHelper.get_error_suggestion("completely_unknown_error", {})

        assert result is not None
        assert result['category'] == ErrorCategory.SYSTEM
        assert result['severity'] == ErrorSeverity.ERROR
        # Default message asks to check CSV format
        assert 'csv' in result['suggestion'].lower() or 'template' in result['suggestion'].lower()

    def test_enhance_csv_error_with_known_type(self):
        """Test enhancing a CSV error with known error type"""
        original_error = {
            'row': 5,
            'column': 'voice',
            'message': 'Invalid voice: "professional"'
        }

        enhanced = CSVErrorHelper.enhance_csv_error(
            original_error,
            allowed_voices=['Professional', 'Casual', 'Witty', 'Technical']
        )

        assert enhanced['row'] == 5
        assert enhanced['column'] == 'voice'
        assert enhanced['message'] == 'Invalid voice: "professional"'
        assert 'suggestion' in enhanced
        assert 'docsUrl' in enhanced
        assert 'category' in enhanced
        assert 'severity' in enhanced
        assert enhanced['category'] == ErrorCategory.VALIDATION
        assert enhanced['severity'] == ErrorSeverity.WARNING

    def test_enhance_csv_error_preserves_original_fields(self):
        """Test that enhancement preserves all original error fields"""
        original_error = {
            'row': 10,
            'column': 'topic',
            'message': 'Topic is required',
            'extra_field': 'should_be_preserved'
        }

        enhanced = CSVErrorHelper.enhance_csv_error(original_error)

        assert enhanced['row'] == 10
        assert enhanced['column'] == 'topic'
        assert enhanced['message'] == 'Topic is required'
        assert enhanced['extra_field'] == 'should_be_preserved'


class TestCreateErrorSummary:
    """Test create_error_summary statistics generation"""

    def test_create_summary_empty_errors(self):
        """Test summary with no errors"""
        summary = CSVErrorHelper.create_error_summary([])

        assert summary['total'] == 0
        assert summary['errors'] == 0
        assert summary['warnings'] == 0
        assert summary['affected_rows'] == 0
        assert summary['by_category'] == {}
        # by_severity should be empty dict or have 0 counts
        assert summary['by_severity'].get(ErrorSeverity.ERROR, 0) == 0
        assert summary['by_severity'].get(ErrorSeverity.WARNING, 0) == 0

    def test_create_summary_single_error(self):
        """Test summary with single error"""
        errors = [
            {
                'row': 1,
                'message': 'Missing topic',
                'category': ErrorCategory.VALIDATION,
                'severity': ErrorSeverity.ERROR
            }
        ]

        summary = CSVErrorHelper.create_error_summary(errors)

        assert summary['total'] == 1
        assert summary['errors'] == 1
        assert summary['warnings'] == 0
        assert summary['affected_rows'] == 1
        assert summary['by_category'][ErrorCategory.VALIDATION] == 1
        assert summary['by_severity'][ErrorSeverity.ERROR] == 1
        assert summary['by_severity'].get(ErrorSeverity.WARNING, 0) == 0

    def test_create_summary_multiple_errors_same_row(self):
        """Test summary with multiple errors on same row"""
        errors = [
            {
                'row': 5,
                'message': 'Missing topic',
                'category': ErrorCategory.VALIDATION,
                'severity': ErrorSeverity.ERROR
            },
            {
                'row': 5,
                'message': 'Invalid voice',
                'category': ErrorCategory.VALIDATION,
                'severity': ErrorSeverity.WARNING
            }
        ]

        summary = CSVErrorHelper.create_error_summary(errors)

        assert summary['total'] == 2
        assert summary['errors'] == 1
        assert summary['warnings'] == 1
        assert summary['affected_rows'] == 1  # Same row, so only 1 affected
        assert summary['by_category'][ErrorCategory.VALIDATION] == 2

    def test_create_summary_multiple_rows_multiple_categories(self):
        """Test summary with complex error scenario"""
        errors = [
            {'row': 1, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.ERROR},
            {'row': 2, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.WARNING},
            {'row': 3, 'category': ErrorCategory.MODERATION, 'severity': ErrorSeverity.ERROR},
            {'row': 2, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.WARNING},
            {'row': 4, 'category': ErrorCategory.QUOTA, 'severity': ErrorSeverity.ERROR},
        ]

        summary = CSVErrorHelper.create_error_summary(errors)

        assert summary['total'] == 5
        assert summary['errors'] == 3
        assert summary['warnings'] == 2
        assert summary['affected_rows'] == 4  # Rows 1, 2, 3, 4
        assert summary['by_category'][ErrorCategory.VALIDATION] == 3
        assert summary['by_category'][ErrorCategory.MODERATION] == 1
        assert summary['by_category'][ErrorCategory.QUOTA] == 1

    def test_create_summary_all_warnings(self):
        """Test summary with only warnings"""
        errors = [
            {'row': 1, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.WARNING},
            {'row': 2, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.WARNING},
        ]

        summary = CSVErrorHelper.create_error_summary(errors)

        assert summary['total'] == 2
        assert summary['errors'] == 0
        assert summary['warnings'] == 2
        assert summary['affected_rows'] == 2

    def test_create_summary_category_counts(self):
        """Test that category counts are accurate"""
        errors = [
            {'row': 1, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.ERROR},
            {'row': 2, 'category': ErrorCategory.VALIDATION, 'severity': ErrorSeverity.ERROR},
            {'row': 3, 'category': ErrorCategory.MODERATION, 'severity': ErrorSeverity.ERROR},
        ]

        summary = CSVErrorHelper.create_error_summary(errors)

        assert summary['by_category'][ErrorCategory.VALIDATION] == 2
        assert summary['by_category'][ErrorCategory.MODERATION] == 1
        assert ErrorCategory.QUOTA not in summary['by_category']


class TestEdgeCases:
    """Test edge cases and error handling"""

    def test_error_without_row_number(self):
        """Test handling error without row number"""
        error = {'column': 'topic', 'message': 'Invalid format'}
        enhanced = CSVErrorHelper.enhance_csv_error(error)
        assert 'suggestion' in enhanced
        assert 'category' in enhanced

    def test_error_without_column(self):
        """Test handling error without column"""
        error = {'row': 1, 'message': 'General error'}
        enhanced = CSVErrorHelper.enhance_csv_error(error)
        assert 'suggestion' in enhanced

    def test_empty_error_message(self):
        """Test handling empty error message"""
        error = {'row': 1, 'column': 'topic', 'message': ''}
        enhanced = CSVErrorHelper.enhance_csv_error(error)
        assert enhanced['message'] == ''
        assert 'suggestion' in enhanced

    def test_summary_with_missing_category(self):
        """Test summary handles errors without category gracefully"""
        errors = [
            {'row': 1, 'severity': ErrorSeverity.ERROR}
        ]
        summary = CSVErrorHelper.create_error_summary(errors)
        assert summary['errors'] == 1

    def test_summary_with_missing_severity(self):
        """Test summary handles errors without severity gracefully"""
        errors = [
            {'row': 1, 'category': ErrorCategory.VALIDATION}
        ]
        summary = CSVErrorHelper.create_error_summary(errors)
        assert summary['affected_rows'] == 1
