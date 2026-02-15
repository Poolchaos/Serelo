# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Celery tasks for document parsing.

This module contains async tasks for parsing different file types:
- DOCX: Extract text from Word documents
- PDF: Extract text from PDFs (with image-only detection)
- Markdown: Passthrough with minimal processing
- CSV: Parse with column detection
"""
import io
import logging
from typing import Optional, Dict, Any
from bson import ObjectId
from celery import Task
import docx
import pypdf
import pandas as pd
import chardet
from minio import Minio
from minio.error import S3Error as MinioError

from app.core.celery_app import celery_app
from app.core.config import settings
from app.models.source import SourceStatus
from app.models.job import JobStatus
from pymongo import MongoClient

logger = logging.getLogger(__name__)


def _get_mongo_db():
    """Get synchronous MongoDB client for Celery tasks."""
    client = MongoClient(settings.MONGODB_URL)
    return client[settings.MONGODB_DB_NAME]


def _get_s3_client() -> Minio:
    """Get synchronous MinIO client for Celery tasks."""
    endpoint = settings.S3_ENDPOINT.replace("http://", "").replace("https://", "")
    return Minio(
        endpoint=endpoint,
        access_key=settings.S3_ACCESS_KEY,
        secret_key=settings.S3_SECRET_KEY,
        secure=settings.S3_ENDPOINT.startswith("https://"),
    )


def _download_from_s3(s3_key: str) -> bytes:
    """
    Download file from S3/MinIO to temp file, then read (streaming download).

    S2-02 Fix: Stream to temp file instead of buffering entire file in RAM
    during the network transfer. This reduces peak memory usage during downloads.
    """
    import tempfile
    import shutil

    client = _get_s3_client()
    temp_file = None
    try:
        response = client.get_object(settings.S3_BUCKET_NAME, s3_key)

        # Stream to temp file instead of buffering in memory
        temp_file = tempfile.NamedTemporaryFile(delete=False)
        try:
            # Stream in 1MB chunks
            shutil.copyfileobj(response, temp_file, length=1024 * 1024)
            temp_file.flush()
            temp_file.close()

            # Read from temp file (file already on disk, not network buffering)
            with open(temp_file.name, 'rb') as f:
                data = f.read()
            return data
        finally:
            response.close()
            response.release_conn()
    except MinioError as e:
        raise ValueError(f"Failed to download file from S3: {str(e)}")
    finally:
        # Clean up temp file
        if temp_file and hasattr(temp_file, 'name'):
            import os
            try:
                os.unlink(temp_file.name)
            except OSError:
                pass


class CallbackTask(Task):
    """
    Custom Celery task class with callbacks for state changes.
    Updates job status in MongoDB during task lifecycle.
    """

    def on_success(self, retval, task_id, args, kwargs):
        """Called when task succeeds."""
        logger.info(f"Task {task_id} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails."""
        logger.error(f"Task {task_id} failed: {exc}")


def _update_source_status(
    source_id: str,
    status: SourceStatus,
    parsed_text: Optional[str] = None,
    error_message: Optional[str] = None,
    word_count: Optional[int] = None
):
    """Helper function to update source document status in MongoDB."""
    db = _get_mongo_db()
    update_data: Dict[str, Any] = {"status": status.value}

    if parsed_text is not None:
        update_data["parsedText"] = parsed_text
    if error_message is not None:
        update_data["errorMessage"] = error_message
    if word_count is not None:
        update_data["wordCount"] = word_count

    db.sources.update_one(
        {"_id": ObjectId(source_id)},
        {"$set": update_data}
    )


def _update_job_status(
    job_id: str,
    status: JobStatus,
    error_message: Optional[str] = None,
    result: Optional[Dict[str, Any]] = None
):
    """Helper function to update job status in MongoDB."""
    from datetime import datetime

    db = _get_mongo_db()
    update_data: Dict[str, Any] = {
        "status": status.value,
        "updatedAt": datetime.utcnow()
    }

    if error_message is not None:
        update_data["errorMessage"] = error_message
    if result is not None:
        update_data["result"] = result

    if status == JobStatus.COMPLETED:
        update_data["completedAt"] = datetime.utcnow()

    db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {"$set": update_data}
    )


def _parse_docx(file_content: bytes) -> str:
    """
    Extract text from DOCX file.

    Args:
        file_content: Raw bytes of DOCX file

    Returns:
        Extracted text content

    Raises:
        ValueError: If file is corrupted or not a valid DOCX
    """
    try:
        doc = docx.Document(io.BytesIO(file_content))
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        text = "\n\n".join(paragraphs)

        if not text.strip():
            raise ValueError("Document appears to be empty or contains no text")

        return text
    except Exception as e:
        logger.error(f"DOCX parsing error: {e}")
        raise ValueError(f"Failed to parse DOCX file: {str(e)}")


def _parse_pdf(file_content: bytes) -> str:
    """
    Extract text from PDF file.

    Args:
        file_content: Raw bytes of PDF file

    Returns:
        Extracted text content

    Raises:
        ValueError: If PDF is image-only, corrupted, or not a valid PDF
    """
    try:
        pdf_reader = pypdf.PdfReader(io.BytesIO(file_content))

        if len(pdf_reader.pages) == 0:
            raise ValueError("PDF contains no pages")

        text_parts = []
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text.strip():
                text_parts.append(page_text)

        text = "\n\n".join(text_parts)

        # Check if PDF is image-only (very little extractable text)
        if not text.strip() or len(text.strip()) < 50:
            raise ValueError(
                "This PDF appears to be image-based and contains no extractable text. "
                "Please use a PDF with selectable text or convert the images to text first."
            )

        return text
    except pypdf.errors.PdfReadError as e:
        logger.error(f"PDF read error: {e}")
        raise ValueError("Failed to parse PDF: File may be corrupted or password-protected")
    except Exception as e:
        logger.error(f"PDF parsing error: {e}")
        if "image-based" in str(e):
            raise  # Re-raise our custom error message
        raise ValueError(f"Failed to parse PDF file: {str(e)}")


def _parse_markdown(file_content: bytes) -> str:
    """
    Parse Markdown file (minimal processing).

    Args:
        file_content: Raw bytes of Markdown file

    Returns:
        Decoded text content

    Raises:
        ValueError: If encoding detection fails
    """
    try:
        # Detect encoding
        detected = chardet.detect(file_content)
        encoding = detected['encoding'] or 'utf-8'

        text = file_content.decode(encoding)

        if not text.strip():
            raise ValueError("Markdown file appears to be empty")

        return text
    except Exception as e:
        logger.error(f"Markdown parsing error: {e}")
        raise ValueError(f"Failed to parse Markdown file: {str(e)}")


def _parse_csv(file_content: bytes) -> str:
    """
    Parse CSV file and convert to text representation.

    Args:
        file_content: Raw bytes of CSV file

    Returns:
        Text representation with column headers and data summary

    Raises:
        ValueError: If CSV is malformed or empty
    """
    try:
        # Try to detect encoding
        detected = chardet.detect(file_content)
        encoding = detected['encoding'] or 'utf-8'

        # Read CSV
        df = pd.read_csv(io.BytesIO(file_content), encoding=encoding)

        if df.empty:
            raise ValueError("CSV file is empty")

        # Create text representation
        text_parts = [
            f"CSV Data Summary:",
            f"Columns: {', '.join(df.columns.tolist())}",
            f"Total Rows: {len(df)}",
            "",
            "Sample Data (first 5 rows):",
            df.head().to_string(),
            "",
            "Full Data:",
            df.to_string()
        ]

        return "\n".join(text_parts)
    except Exception as e:
        logger.error(f"CSV parsing error: {e}")
        raise ValueError(f"Failed to parse CSV file: {str(e)}")


@celery_app.task(base=CallbackTask, bind=True, max_retries=3)
def parse_document(
    self,
    source_id: str,
    job_id: str,
    s3_key: str,
    file_type: str
) -> Dict[str, Any]:
    """
    Parse a document file and extract text content.

    Args:
        self: Celery task instance (bound)
        source_id: MongoDB _id of source document
        job_id: MongoDB _id of job tracking document
        s3_key: S3 key where file is stored
        file_type: Type of file (docx, pdf, markdown, csv)

    Returns:
        Dictionary with parsing results (text, word_count)

    Raises:
        Exception: If parsing fails after retries
    """
    try:
        # Update job status to running
        _update_job_status(job_id, JobStatus.RUNNING)
        _update_source_status(source_id, SourceStatus.PARSING)

        logger.info(f"Starting parsing for source {source_id}, file type: {file_type}")

        # Download file from S3
        file_content = _download_from_s3(s3_key)
        if not file_content:
            raise ValueError(f"Failed to download file from S3: {s3_key}")

        # Parse based on file type
        if file_type == "docx":
            parsed_text = _parse_docx(file_content)
        elif file_type == "pdf":
            parsed_text = _parse_pdf(file_content)
        elif file_type == "markdown":
            parsed_text = _parse_markdown(file_content)
        elif file_type == "csv":
            parsed_text = _parse_csv(file_content)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

        # Calculate word count
        word_count = len(parsed_text.split())

        # Update source with parsed text
        _update_source_status(
            source_id,
            SourceStatus.PARSED,
            parsed_text=parsed_text,
            word_count=word_count
        )

        # Update job as completed
        result = {
            "source_id": source_id,
            "word_count": word_count,
            "text_preview": parsed_text[:200] + "..." if len(parsed_text) > 200 else parsed_text
        }
        _update_job_status(job_id, JobStatus.COMPLETED, result=result)

        logger.info(f"Successfully parsed source {source_id}, word count: {word_count}")
        return result

    except ValueError as e:
        # User-facing errors (bad file format, image-only PDF, etc.)
        error_msg = str(e)
        logger.warning(f"Parsing failed for source {source_id}: {error_msg}")

        _update_source_status(source_id, SourceStatus.FAILED, error_message=error_msg)
        _update_job_status(job_id, JobStatus.FAILED, error_message=error_msg)

        # Don't retry on validation errors
        raise

    except Exception as e:
        # Unexpected errors - retry
        error_msg = f"Unexpected error during parsing: {str(e)}"
        logger.error(f"Parsing error for source {source_id}: {error_msg}", exc_info=True)

        # Update status on final failure
        if self.request.retries >= self.max_retries:
            _update_source_status(source_id, SourceStatus.FAILED, error_message=error_msg)
            _update_job_status(job_id, JobStatus.FAILED, error_message=error_msg)

        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2 ** self.request.retries)
