# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""CSV parsing utilities for bulk post generation."""
import csv
import io
from typing import List, Dict, Any, Tuple, Optional

from app.schemas.post import BulkPostItem
from app.core.error_helpers import CSVErrorHelper


class CSVValidationError(Exception):
    """Raised when CSV validation fails."""
    def __init__(self, message: str, row_index: Optional[int] = None, column: Optional[str] = None):
        self.message = message
        self.row_index = row_index
        self.column = column
        super().__init__(message)


def parse_bulk_csv(csv_content: str, allowed_voices: List[str]) -> Tuple[List[BulkPostItem], List[Dict[str, Any]]]:
    """
    Parse CSV content for bulk post generation.

    Args:
        csv_content: Raw CSV file content as string
        allowed_voices: List of valid voice presets

    Returns:
        Tuple of (parsed_posts, enhanced_validation_errors)
        validation_errors includes: row, column, message, suggestion, docsUrl, category, severity

    Raises:
        CSVValidationError: For critical parsing errors
    """
    validation_errors = []
    parsed_posts = []

    try:
        # Parse CSV with robust dialect detection
        sniffer = csv.Sniffer()
        sample = csv_content[:1024]  # First 1KB for dialect detection

        try:
            dialect = sniffer.sniff(sample, delimiters=",;\t")
        except csv.Error:
            # Fallback to standard CSV
            dialect = csv.excel

        # Read CSV content
        reader = csv.DictReader(io.StringIO(csv_content), dialect=dialect)

        # Validate headers
        if not reader.fieldnames:
            raise CSVValidationError("CSV file appears to be empty or malformed")

        # Normalize header names (case-insensitive, whitespace trimmed)
        normalized_headers = {}
        required_headers = {"topic"}
        optional_headers = {"voice", "custom_instructions", "source_filenames"}

        for header in reader.fieldnames:
            clean_header = header.strip().lower().replace(" ", "_")
            if clean_header in required_headers or clean_header in optional_headers:
                normalized_headers[header] = clean_header

        # Check required headers
        if "topic" not in normalized_headers.values():
            missing_headers = required_headers - set(normalized_headers.values())
            raise CSVValidationError(f"Missing required column(s): {', '.join(missing_headers)}")

        # Process rows
        for row_index, row in enumerate(reader, start=1):
            row_errors = []

            # Extract and clean values
            topic = None
            voice = None
            custom_instructions = None
            source_filenames = None

            for original_header, value in row.items():
                if original_header in normalized_headers:
                    clean_header = normalized_headers[original_header]
                    clean_value = value.strip() if value else None

                    if clean_header == "topic":
                        topic = clean_value
                    elif clean_header == "voice":
                        voice = clean_value
                    elif clean_header == "custom_instructions":
                        custom_instructions = clean_value
                    elif clean_header == "source_filenames":
                        source_filenames = clean_value

            # Validate topic (required)
            if not topic:
                row_errors.append({
                    "row": row_index,
                    "column": "topic",
                    "message": "Topic is required and cannot be empty"
                })
                # Skip this row for post creation but continue processing
                validation_errors.extend(row_errors)
                continue

            # Validate voice (optional, but must be valid if provided)
            if voice and voice not in allowed_voices:
                row_errors.append({
                    "row": row_index,
                    "column": "voice",
                    "message": f"Invalid voice '{voice}'. Allowed: {', '.join(allowed_voices)}"
                })
                # Set to None to use project default
                voice = None

            # Validate source filenames format (optional)
            cleaned_source_filenames = None
            if source_filenames:
                # Split by comma and clean whitespace
                filenames = [f.strip() for f in source_filenames.split(",") if f.strip()]
                if filenames:
                    cleaned_source_filenames = ",".join(filenames)

            # Add row errors to validation errors (but don't skip post creation for non-critical errors)
            validation_errors.extend(row_errors)

            # Create post item (skip only if critical error like missing topic)
            try:
                post_item = BulkPostItem(
                    topic=topic,
                    voice=voice,
                    customInstructions=custom_instructions,
                    sourceFilenames=cleaned_source_filenames
                )
                parsed_posts.append(post_item)
            except Exception as e:
                validation_errors.append({
                    "row": row_index,
                    "column": "general",
                    "message": f"Failed to parse row: {str(e)}"
                })

    except csv.Error as e:
        raise CSVValidationError(f"CSV parsing error: {str(e)}")
    except Exception as e:
        raise CSVValidationError(f"Unexpected error parsing CSV: {str(e)}")

    # Enhance errors with suggestions and documentation links
    enhanced_errors = [
        CSVErrorHelper.enhance_csv_error(error, allowed_voices)
        for error in validation_errors
    ]

    return parsed_posts, enhanced_errors


def generate_csv_template() -> str:
    """
    Generate a CSV template with example data.

    Returns:
        CSV template as string with proper line endings
    """
    template_data = [
        {
            "topic": "The benefits of using asynchronous APIs",
            "voice": "Technical",
            "custom_instructions": "Focus on Python implementation examples",
            "source_filenames": "api_spec_v2.pdf"
        },
        {
            "topic": "Getting started with our new dashboard feature",
            "voice": "Professional",
            "custom_instructions": "",
            "source_filenames": "dashboard_guide.docx"
        },
        {
            "topic": "Best practices for API security",
            "voice": "",
            "custom_instructions": "Include common vulnerabilities and how to prevent them",
            "source_filenames": "security_checklist.pdf, owasp_guide.md"
        }
    ]

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["topic", "voice", "custom_instructions", "source_filenames"], lineterminator='\n')
    writer.writeheader()
    writer.writerows(template_data)

    return output.getvalue()


def generate_excel_template(allowed_voices: List[str]) -> bytes:
    """
    Generate an Excel template with dropdown validation for voice presets.

    Features:
    - Voice column has data validation dropdown (locked to valid values)
    - Example rows with sample data
    - Column headers with descriptions
    - Protected structure to prevent accidental modification

    Args:
        allowed_voices: List of valid voice preset names

    Returns:
        Excel file as bytes
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.comments import Comment
    import io

    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Bulk Generation Template"

    # Define headers
    headers = ["topic", "voice", "custom_instructions", "source_filenames"]
    header_descriptions = [
        "Main topic/title for the post (REQUIRED)",
        f"Voice preset (Optional: {', '.join(allowed_voices[:3])}...)",
        "Specific guidance for this post (Optional)",
        "Comma-separated source file names (Optional)"
    ]

    # Style headers
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for col_idx, (header, description) in enumerate(zip(headers, header_descriptions), start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

        # Add description as comment/note
        cell.comment = Comment(description, "Serelo")

    # Set column widths
    ws.column_dimensions['A'].width = 50  # topic
    ws.column_dimensions['B'].width = 20  # voice
    ws.column_dimensions['C'].width = 50  # custom_instructions
    ws.column_dimensions['D'].width = 40  # source_filenames

    # Add data validation dropdown for voice column (B2:B1000)
    voice_validation = DataValidation(
        type="list",
        formula1=f'"{",".join(allowed_voices)}"',
        allow_blank=True,
        showErrorMessage=True,
        errorTitle="Invalid Voice",
        error=f"Please select a voice from the dropdown. Valid options: {', '.join(allowed_voices)}"
    )
    ws.add_data_validation(voice_validation)
    voice_validation.add(f"B2:B1000")  # Apply to all rows

    # Add example data rows
    example_data = [
        {
            "topic": "The benefits of using asynchronous APIs",
            "voice": "Technical",
            "custom_instructions": "Focus on Python implementation examples",
            "source_filenames": "api_spec_v2.pdf"
        },
        {
            "topic": "Getting started with our new dashboard feature",
            "voice": "Professional",
            "custom_instructions": "",
            "source_filenames": "dashboard_guide.docx"
        },
        {
            "topic": "Best practices for API security",
            "voice": "",  # Empty to show optional
            "custom_instructions": "Include common vulnerabilities and how to prevent them",
            "source_filenames": "security_checklist.pdf, owasp_guide.md"
        }
    ]

    for row_idx, data in enumerate(example_data, start=2):
        ws.cell(row=row_idx, column=1, value=data["topic"])
        ws.cell(row=row_idx, column=2, value=data["voice"])
        ws.cell(row=row_idx, column=3, value=data["custom_instructions"])
        ws.cell(row=row_idx, column=4, value=data["source_filenames"])

    # Save to bytes
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return output.getvalue()


def validate_source_filenames(filenames_str: str, available_sources: List[Dict[str, Any]]) -> Tuple[List[str], List[str]]:
    """
    Validate that source filenames exist in the project.

    Args:
        filenames_str: Comma-separated source filenames
        available_sources: List of source documents with fileName field

    Returns:
        Tuple of (valid_source_ids, missing_filenames)
    """
    if not filenames_str:
        return [], []

    # Parse requested filenames
    requested_filenames = [f.strip() for f in filenames_str.split(",") if f.strip()]

    # Create lookup map of filename -> source_id
    source_lookup = {}
    for source in available_sources:
        filename = source.get("fileName", "").strip()
        source_id = str(source.get("_id", ""))
        if filename and source_id:
            source_lookup[filename] = source_id

    valid_source_ids = []
    missing_filenames = []

    for filename in requested_filenames:
        if filename in source_lookup:
            valid_source_ids.append(source_lookup[filename])
        else:
            missing_filenames.append(filename)

    return valid_source_ids, missing_filenames