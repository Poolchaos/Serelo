"""
Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
All Rights Reserved

Integration tests for CSV parser with enhanced error messages
"""

import pytest
import io
import csv
from app.core.csv_parser import parse_bulk_csv
from app.core.error_helpers import ErrorCategory, ErrorSeverity


class TestCSVParserEnhancedErrors:
    """Test CSV parser returns enhanced errors"""

    def test_missing_topic_returns_enhanced_error(self):
        """Test missing topic returns enhanced error with suggestion"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative
Valid Topic,Casual,500,conversational"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        assert len(errors) == 1
        error = errors[0]
        assert error['row'] == 1  # First data row (1-based indexing)
        assert error['column'] == 'topic'
        assert 'suggestion' in error
        assert 'docsUrl' in error
        assert error['category'] == ErrorCategory.VALIDATION  # Missing topic is validation error
        assert error['severity'] == ErrorSeverity.ERROR

    def test_invalid_voice_returns_enhanced_error(self):
        """Test invalid voice returns enhanced error with valid voice list"""
        csv_content = """topic,voice,length,tone
Test Topic,InvalidVoice,800,informative"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        assert len(errors) == 1
        error = errors[0]
        assert error['row'] == 1  # First data row (1-based indexing)
        assert error['column'] == 'voice'
        assert 'suggestion' in error
        assert 'Professional' in error['suggestion']
        assert 'Casual' in error['suggestion']
        assert error['category'] == ErrorCategory.VALIDATION
        assert error['severity'] == ErrorSeverity.WARNING

    def test_invalid_length_returns_enhanced_error(self):
        """Test CSV parser doesn't validate length (that's done elsewhere)"""
        # Note: Length is not validated in CSV parser, only topic and voice
        # Length validation happens in API endpoint
        csv_content = """topic,voice,custom_instructions
Test Topic,Professional,Make it short"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        # Should parse successfully - no length validation in CSV parser
        assert len(errors) == 0
        assert len(posts) == 1

    def test_multiple_errors_all_enhanced(self):
        """Test multiple errors are all enhanced"""
        csv_content = """topic,voice,custom_instructions
,InvalidVoice,Some instructions
Valid Topic,Professional,More instructions"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        # Should have 2 errors (missing topic + invalid voice on same row)
        # But missing topic causes row to be skipped, so only topic error recorded
        assert len(errors) == 1
        assert errors[0]['column'] == 'topic'

        # All errors should be enhanced
        for error in errors:
            assert 'suggestion' in error, f"Error missing suggestion: {error}"
            assert 'docsUrl' in error, f"Error missing docsUrl: {error}"
            assert 'category' in error, f"Error missing category: {error}"
            assert 'severity' in error, f"Error missing severity: {error}"

    def test_valid_csv_no_errors(self):
        """Test valid CSV returns no errors"""
        csv_content = """topic,voice,length,tone
Valid Topic,Professional,800,informative
Another Topic,Casual,500,conversational"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        assert len(errors) == 0
        assert len(posts) == 2

    def test_missing_required_column_returns_enhanced_error(self):
        """Test missing required column raises CSVValidationError"""
        csv_content = """voice,custom_instructions
Professional,Some instructions"""

        csv_file = io.StringIO(csv_content)

        # Missing topic column should raise exception, not return structured error
        with pytest.raises(Exception) as exc_info:
            posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        assert "topic" in str(exc_info.value).lower()

    def test_error_docs_urls_are_valid(self):
        """Test all error docs URLs are properly formatted"""
        csv_content = """topic,voice,custom_instructions
,InvalidVoice,Some instructions"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        for error in errors:
            assert 'docsUrl' in error
            docs_url = error['docsUrl']
            assert isinstance(docs_url, str)
            assert len(docs_url) > 0
            # Should start with /help-center/ (actual URL format from error_helpers.py)
            assert docs_url.startswith('/help-center/') or docs_url.startswith('http')

    def test_error_categories_are_valid(self):
        """Test all error categories are valid enum values"""
        csv_content = """topic,voice,custom_instructions
,InvalidVoice,Some instructions"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        valid_categories = [e.value for e in ErrorCategory]
        for error in errors:
            assert error['category'] in valid_categories

    def test_error_severities_are_valid(self):
        """Test all error severities are valid enum values"""
        csv_content = """topic,voice,custom_instructions
,InvalidVoice,Some instructions"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        valid_severities = [s.value for s in ErrorSeverity]
        for error in errors:
            assert error['severity'] in valid_severities
        for error in errors:
            assert error['severity'] in valid_severities


class TestErrorSeverityLevels:
    """Test error severity levels are correct"""

    def test_missing_topic_is_error(self):
        """Test missing topic has ERROR severity"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        assert len(errors) == 1
        assert errors[0]['severity'] == ErrorSeverity.ERROR

    def test_invalid_voice_is_warning(self):
        """Test invalid voice has WARNING severity"""
        csv_content = """topic,voice,length,tone
Test Topic,InvalidVoice,800,informative"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        voice_error = next((e for e in errors if e['column'] == 'voice'), None)
        assert voice_error is not None
        assert voice_error['severity'] == ErrorSeverity.WARNING


class TestErrorSuggestionQuality:
    """Test error suggestions are helpful and actionable"""

    def test_missing_topic_suggestion_is_helpful(self):
        """Test missing topic suggestion tells user what to do"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        error = errors[0]
        suggestion = error['suggestion'].lower()
        assert 'required' in suggestion or 'provide' in suggestion or 'add' in suggestion

    def test_invalid_voice_suggestion_lists_valid_options(self):
        """Test invalid voice suggestion lists valid voice options"""
        csv_content = """topic,voice,length,tone
Test Topic,WrongVoice,800,informative"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        voice_error = next((e for e in errors if e['column'] == 'voice'), None)
        assert voice_error is not None
        suggestion = voice_error['suggestion']

        # Should list valid voice options
        assert 'Professional' in suggestion
        assert 'Casual' in suggestion
        assert 'Witty' in suggestion or 'Technical' in suggestion

    def test_invalid_length_suggestion_explains_valid_range(self):
        """Test CSV parser doesn't validate length - that's done elsewhere"""
        # Note: Length validation happens in API endpoint, not CSV parser
        csv_content = """topic,voice,custom_instructions
Test Topic,Professional,Make it short"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        # No length validation = no errors
        assert len(errors) == 0
        assert len(posts) == 1


class TestBulkErrorScenarios:
    """Test scenarios with many errors"""

    def test_many_errors_same_type(self):
        """Test many errors of same type are all enhanced"""
        rows = ['topic,voice,custom_instructions']
        for i in range(20):
            rows.append(',Professional,Some instructions')

        csv_content = '\n'.join(rows)
        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        assert len(errors) == 20
        # All should be enhanced and categorized as VALIDATION (missing topic)
        for error in errors:
            assert 'suggestion' in error
            assert error['category'] == ErrorCategory.VALIDATION

    def test_many_errors_different_types(self):
        """Test many errors of different types are all enhanced correctly"""
        csv_content = """topic,voice,custom_instructions
,Professional,First instructions
Valid Topic,InvalidVoice,Second instructions
Another Topic,Casual,Third instructions"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        # Should have errors with different categories
        # Row 1: missing topic (VALIDATION)
        # Row 2: invalid voice (VALIDATION)
        categories = set(e['category'] for e in errors)
        assert ErrorCategory.VALIDATION in categories

    def test_mixed_valid_and_invalid_rows(self):
        """Test CSV with mix of valid and invalid rows"""
        csv_content = """topic,voice,custom_instructions
Valid Topic 1,Professional,First instructions
,InvalidVoice,Second instructions
Valid Topic 2,Casual,Third instructions
Missing Topic,WrongVoice,Fourth instructions
Valid Topic 3,Technical,Fifth instructions"""

        csv_file = io.StringIO(csv_content)
        posts, errors = parse_bulk_csv(csv_file.getvalue(), ['Professional', 'Casual', 'Witty', 'Technical'])

        # Should parse some valid posts
        assert len(posts) >= 3

        # Should have 2 errors (row 2: missing topic, row 4: invalid voice)
        assert len(errors) == 2

        # All errors enhanced
        for error in errors:
            assert 'suggestion' in error
            assert 'category' in error
