# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Enhanced error helpers with actionable suggestions and documentation links."""
from enum import Enum
from typing import Dict, Any, Optional, List


class ErrorCategory(str, Enum):
    """Error categories for better user guidance."""
    VALIDATION = "validation"
    MODERATION = "moderation"
    QUOTA = "quota"
    SYSTEM = "system"
    MISSING_DATA = "missing_data"


class ErrorSeverity(str, Enum):
    """Error severity levels."""
    ERROR = "error"  # Blocks generation
    WARNING = "warning"  # Generation proceeds with defaults


class CSVErrorHelper:
    """Helper to generate user-friendly error messages with suggestions."""

    # Base documentation URL
    DOCS_BASE = "/help-center/articles"

    @classmethod
    def get_error_suggestion(cls, error_type: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get actionable suggestion and docs link for specific error type.

        Args:
            error_type: Type of error (e.g., 'missing_topic', 'invalid_voice')
            context: Error context (value, allowed_values, etc.)

        Returns:
            Dict with: {suggestion, docsUrl, category, severity}
        """
        suggestions = {
            "missing_topic": {
                "suggestion": "Each row must have a topic. Add a topic in this row or remove the empty row.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#required-columns",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.ERROR
            },
            "invalid_voice": {
                "suggestion": f"Use one of these exact voice names: {', '.join(context.get('allowed_voices', []))}. Voice names are case-sensitive.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#voice-options",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.WARNING  # Falls back to project default
            },
            "topic_too_long": {
                "suggestion": f"Shorten your topic to 200 characters or less. Current length: {context.get('length', 'unknown')} characters.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#topic-guidelines",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.ERROR
            },
            "instructions_too_long": {
                "suggestion": f"Reduce custom instructions to 2,000 characters or less. Current length: {context.get('length', 'unknown')} characters.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#custom-instructions",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.ERROR
            },
            "missing_column": {
                "suggestion": f"Your CSV must have a 'topic' column. Check that your first row has the correct header names.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#csv-format",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.ERROR
            },
            "missing_source": {
                "suggestion": f"Source file '{context.get('filename', '')}' not found in this project. Upload the source first or remove it from the CSV.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#source-files",
                "category": ErrorCategory.MISSING_DATA,
                "severity": ErrorSeverity.ERROR
            },
            "content_policy_violation": {
                "suggestion": "This content violates our content policy. Review our acceptable use guidelines and revise your topic.",
                "docsUrl": f"{cls.DOCS_BASE}/content-policy",
                "category": ErrorCategory.MODERATION,
                "severity": ErrorSeverity.ERROR
            },
            "quota_exceeded": {
                "suggestion": "You've reached your plan's quota limit. Upgrade your plan or wait until next billing cycle.",
                "docsUrl": f"{cls.DOCS_BASE}/14-troubleshooting-issues#quota-issues",
                "category": ErrorCategory.QUOTA,
                "severity": ErrorSeverity.ERROR
            },
            "template_variable_missing": {
                "suggestion": f"Your CSV is missing required column(s) for this template: {', '.join(context.get('missing_variables', []))}.",
                "docsUrl": f"{cls.DOCS_BASE}/09-using-templates#template-variables",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.ERROR
            },
            "bulk_limit_exceeded": {
                "suggestion": f"Your plan allows {context.get('limit', 'N/A')} posts per bulk upload. You have {context.get('count', 'N/A')} rows. Split into multiple CSVs or upgrade.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#plan-limits",
                "category": ErrorCategory.QUOTA,
                "severity": ErrorSeverity.ERROR
            },
            "malformed_csv": {
                "suggestion": "Your CSV file has formatting issues. Save as 'CSV UTF-8' from Excel or use our template. Check for unclosed quotes.",
                "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv#troubleshooting",
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.ERROR
            }
        }

        return suggestions.get(error_type, {
            "suggestion": "Please check your CSV format and try again. Download our template for reference.",
            "docsUrl": f"{cls.DOCS_BASE}/08-bulk-generation-csv",
            "category": ErrorCategory.SYSTEM,
            "severity": ErrorSeverity.ERROR
        })

    @classmethod
    def enhance_csv_error(cls, error: Dict[str, Any], allowed_voices: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Enhance a CSV validation error with suggestions and docs links.

        Args:
            error: Original error dict with {row, column, message}
            allowed_voices: List of allowed voice presets (for context)

        Returns:
            Enhanced error dict with additional fields
        """
        # Determine error type from message
        message_lower = error.get("message", "").lower()

        error_type = "unknown"
        context: Dict[str, Any] = {}

        if "topic" in error.get("column", "").lower() and ("empty" in message_lower or "required" in message_lower):
            error_type = "missing_topic"
        elif "voice" in error.get("column", "").lower() and "invalid" in message_lower:
            error_type = "invalid_voice"
            context["allowed_voices"] = allowed_voices or []
        elif "topic" in message_lower and "too long" in message_lower:
            error_type = "topic_too_long"
        elif "instructions" in message_lower and "too long" in message_lower:
            error_type = "instructions_too_long"
        elif "source" in message_lower and "not found" in message_lower:
            error_type = "missing_source"

        suggestion_data = cls.get_error_suggestion(error_type, context)

        return {
            **error,
            **suggestion_data
        }

    @classmethod
    def create_error_summary(cls, errors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create summary statistics for errors.

        Args:
            errors: List of enhanced error dicts

        Returns:
            Summary dict with counts by category and severity
        """
        total = len(errors)
        by_category: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}
        affected_rows = set()

        for error in errors:
            category = error.get("category", ErrorCategory.SYSTEM)
            severity = error.get("severity", ErrorSeverity.ERROR)
            row = error.get("row")

            by_category[category] = by_category.get(category, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1
            if row:
                affected_rows.add(row)

        return {
            "total": total,
            "errors": by_severity.get(ErrorSeverity.ERROR, 0),
            "warnings": by_severity.get(ErrorSeverity.WARNING, 0),
            "affected_rows": len(affected_rows),
            "by_category": by_category,
            "by_severity": by_severity
        }
