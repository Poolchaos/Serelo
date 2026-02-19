# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Source file management API endpoints."""
from datetime import datetime
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status

from app.api.v1.users import get_current_user
from app.core.s3 import s3_client
from app.core.strings import SOURCE_STRINGS, ERROR_STRINGS
from app.db.mongodb import get_database
from app.models.source import SourceStatus, SourceType
from app.models.job import JobType, JobStatus
from app.schemas.source import (
    SourceDeleteResponse,
    SourceListResponse,
    SourceResponse,
    SourceUploadResponse,
    SourceUpdateRequest,
)
from app.services.audit_log_service import AuditLogService, AuditEventType, AuditAction
from app.tasks.parsing import parse_document

router = APIRouter(prefix="/sources", tags=["Sources"])

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter

# File size limit: 20MB (per roadmap.md Release 0.3)
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB in bytes

# Allowed file types and their MIME types
ALLOWED_FILE_TYPES = {
    "docx": [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ],
    "pdf": ["application/pdf"],
    "md": ["text/markdown", "text/plain", "application/octet-stream"],  # Browsers often send octet-stream for .md
    "csv": ["text/csv", "application/csv", "text/plain", "application/octet-stream"],  # CSV can be text/plain too
    "txt": ["text/plain", "application/octet-stream"],  # TXT support (matches frontend claim)
}


def get_file_extension(filename: str) -> Optional[str]:
    """Extract file extension from filename."""
    if "." in filename:
        return filename.rsplit(".", 1)[1].lower()
    return None


def validate_file_type(filename: str, content_type: str) -> SourceType:
    """
    Validate file type and return SourceType enum.

    Raises:
        HTTPException: If file type is not supported
    """
    ext = get_file_extension(filename)

    # Check extension
    if ext not in ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=SOURCE_STRINGS["INVALID_FILE_TYPE"],
        )

    # Verify content type matches extension
    allowed_content_types = ALLOWED_FILE_TYPES[ext]
    if content_type not in allowed_content_types:
        # Be lenient with markdown files (often uploaded as text/plain)
        if ext == "md" and content_type in ["text/plain", "text/markdown"]:
            return SourceType.MARKDOWN

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=SOURCE_STRINGS["INVALID_FILE_TYPE"],
        )

    # Map extension to SourceType
    ext_to_type = {
        "docx": SourceType.DOCX,
        "pdf": SourceType.PDF,
        "md": SourceType.MARKDOWN,
        "csv": SourceType.CSV,
        "txt": SourceType.MARKDOWN,  # Treat TXT as markdown (plain text)
    }

    return ext_to_type[ext]


@router.post(
    "/projects/{project_id}/sources",
    response_model=SourceUploadResponse,
    status_code=status.HTTP_201_CREATED,
    response_model_by_alias=True,
    summary="Upload source file to project",
    responses={
        201: {"description": "Source file uploaded successfully"},
        400: {"description": "Invalid file type or size"},
        404: {"description": "Project not found"},
    },
)
async def upload_source(
    project_id: str,
    file: UploadFile = File(..., description="Source file to upload"),
    current_user: dict = Depends(get_current_user),
):
    """
    Upload a source file to a project.

    Supported file types: DOCX, PDF, Markdown, CSV
    Maximum file size: 20MB

    The file will be:
    1. Validated for type and size
    2. Uploaded to S3/MinIO storage
    3. Saved to MongoDB with metadata
    4. Queued for parsing (future: async with Celery)
    """
    db = get_database()

    # Validate project exists and user owns it
    try:
        project_oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_STRINGS["PROJECT_NOT_FOUND"],
        )

    project = await db.projects.find_one(
        {"_id": project_oid, "userId": ObjectId(current_user["_id"])}
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_STRINGS["PROJECT_NOT_FOUND"],
        )

    # Validate file is provided
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=SOURCE_STRINGS["FILE_REQUIRED"],
        )

    # S2-01 Fix: Get file size without reading entire file into memory
    # Use the underlying SpooledTemporaryFile which handles large files efficiently
    # SpooledTemporaryFile keeps small files in memory, spools to disk for large files
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()  # Get position (= file size)
    file.file.seek(0)  # Reset to beginning

    # Fallback: check if UploadFile has size attribute (from Content-Length)
    if file_size == 0 and hasattr(file, 'size') and file.size:
        file_size = file.size

    # Validate file size
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=SOURCE_STRINGS["FILE_TOO_LARGE"],
        )

    # Validate file type
    file_type = validate_file_type(file.filename, file.content_type or "")

    # Generate S3 key and upload to storage
    s3_key = s3_client.generate_s3_key(project_id, file.filename)

    try:
        # S2-01 Fix: Stream directly to S3 using the file's underlying file object
        # This avoids buffering the entire file in API process memory
        await s3_client.upload_file(
            file_data=file.file,  # Pass the SpooledTemporaryFile directly
            s3_key=s3_key,
            content_type=file.content_type or "application/octet-stream",
            file_size=file_size,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=SOURCE_STRINGS["UPLOAD_FAILED"],
        )

    # Create source document in MongoDB
    source_doc = {
        "projectId": project_oid,
        "userId": ObjectId(current_user["_id"]),
        "filename": file.filename,
        "fileType": file_type.value,
        "fileSize": file_size,
        "s3Key": s3_key,
        "status": SourceStatus.UPLOADED.value,
        "parsedText": None,
        "errorMessage": None,
        "createdAt": datetime.utcnow(),
    }

    result = await db.sources.insert_one(source_doc)
    source_id = str(result.inserted_id)

    # Create job for parsing
    job_doc = {
        "userId": ObjectId(current_user["_id"]),
        "projectId": project_oid,
        "jobType": JobType.DOCUMENT_PARSING.value,
        "status": JobStatus.PENDING.value,
        "celeryTaskId": None,
        "progress": 0,
        "totalItems": 1,
        "completedItems": 0,
        "result": None,
        "resultPostIds": [],
        "errorMessage": None,
        "logs": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "completedAt": None,
    }
    job_result = await db.jobs.insert_one(job_doc)
    job_id = str(job_result.inserted_id)

    # Enqueue parsing task with Celery
    task = parse_document.apply_async(
        args=[source_id, job_id, s3_key, file_type.value],
        queue="parsing"
    )

    # Update job with Celery task ID
    await db.jobs.update_one(
        {"_id": job_result.inserted_id},
        {"$set": {"celeryTaskId": task.id}}
    )

    return SourceUploadResponse(
        id=source_id,
        project_id=project_id,
        user_id=str(current_user["_id"]),
        filename=file.filename,
        file_type=file_type,
        file_size=file_size,
        s3_key=s3_key,
        status=SourceStatus.UPLOADED,
        created_at=source_doc["createdAt"],
    )


@router.get(
    "/projects/{project_id}/sources",
    response_model=SourceListResponse,
    response_model_by_alias=True,
    summary="List sources in a project",
    responses={
        200: {"description": "List of sources with pagination"},
        404: {"description": "Project not found"},
        429: {"description": "Too many requests"},
    },
)
@limiter.limit("100/minute")
async def list_sources(
    request: Request,
    project_id: str,
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(
        default=20, ge=1, le=100, alias="pageSize", description="Items per page"
    ),
    status_filter: Optional[SourceStatus] = Query(
        None, alias="status", description="Filter by parsing status"
    ),
    file_type_filter: Optional[SourceType] = Query(
        None, alias="file_type", description="Filter by file type"
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    List all source files in a project with pagination.

    Supports:
    - Pagination: page (1-indexed), pageSize (1-100, default 20)
    - Filtering: status (uploaded/parsing/parsed/failed), file_type (docx/pdf/markdown/csv)

    Results are sorted by creation date (newest first).
    """
    db = get_database()

    # Validate project exists and user owns it
    try:
        project_oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_STRINGS["PROJECT_NOT_FOUND"],
        )

    project = await db.projects.find_one(
        {"_id": project_oid, "userId": ObjectId(current_user["_id"])}
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_STRINGS["PROJECT_NOT_FOUND"],
        )

    # Build query filter
    query = {
        "projectId": project_oid,
        "userId": ObjectId(current_user["_id"]),
    }

    if status_filter:
        query["status"] = status_filter.value

    if file_type_filter:
        query["fileType"] = file_type_filter.value

    # Get total count
    total = await db.sources.count_documents(query)

    # Calculate pagination
    skip = (page - 1) * page_size

    # Query sources with pagination
    cursor = db.sources.find(query).sort("createdAt", -1).skip(skip).limit(page_size)
    sources = await cursor.to_list(length=page_size)

    # Convert to response models
    source_responses = [
        SourceResponse(
            id=str(source["_id"]),
            project_id=str(source["projectId"]),
            user_id=str(source["userId"]),
            filename=source["filename"],
            file_type=SourceType(source["fileType"]),
            file_size=source["fileSize"],
            s3_key=source["s3Key"],
            status=SourceStatus(source["status"]),
            parsed_text=source.get("parsedText"),
            word_count=source.get("wordCount"),
            error_message=source.get("errorMessage"),
            created_at=source["createdAt"],
        )
        for source in sources
    ]

    return SourceListResponse(
        sources=source_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{source_id}",
    response_model=SourceResponse,
    response_model_by_alias=True,
    summary="Get source details",
    responses={
        200: {"description": "Source details"},
        404: {"description": "Source not found"},
    },
)
async def get_source(
    source_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Get detailed information about a source file.

    Includes parsed text if available.
    """
    db = get_database()

    # Validate source ID
    try:
        source_oid = ObjectId(source_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Query source with ownership validation
    source = await db.sources.find_one(
        {"_id": source_oid, "userId": ObjectId(current_user["_id"])}
    )

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    return SourceResponse(
        id=str(source["_id"]),
        project_id=str(source["projectId"]),
        user_id=str(source["userId"]),
        filename=source["filename"],
        file_type=SourceType(source["fileType"]),
        file_size=source["fileSize"],
        s3_key=source["s3Key"],
        status=SourceStatus(source["status"]),
        parsed_text=source.get("parsedText"),
        word_count=source.get("wordCount"),
        error_message=source.get("errorMessage"),
        created_at=source["createdAt"],
    )


@router.put(
    "/{source_id}",
    response_model=SourceResponse,
    response_model_by_alias=True,
    summary="Update source file metadata",
    responses={
        200: {"description": "Source updated successfully"},
        400: {"description": "Invalid filename or extension change not allowed"},
        404: {"description": "Source not found"},
    },
)
async def update_source(
    source_id: str,
    request: SourceUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Update source file metadata (filename only).

    Note: Only the filename can be updated. The file extension must remain the same
    to maintain consistency with the actual file type in S3 storage.

    Ownership validation ensures users can only update their own sources.
    """
    db = get_database()

    # Validate source ID
    try:
        source_oid = ObjectId(source_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Query source with ownership validation
    source = await db.sources.find_one(
        {"_id": source_oid, "userId": ObjectId(current_user["_id"])}
    )

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Extract extensions from old and new filenames
    old_filename = source["filename"]
    old_ext = old_filename.rsplit(".", 1)[1].lower() if "." in old_filename else ""
    new_ext = request.filename.rsplit(".", 1)[1].lower() if "." in request.filename else ""

    # Prevent changing file extension (maintains consistency with actual file type)
    if old_ext != new_ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "EXTENSION_CHANGE_NOT_ALLOWED",
                "message": f"Cannot change file extension from '.{old_ext}' to '.{new_ext}'",
            },
        )

    # Update source document
    update_result = await db.sources.find_one_and_update(
        {"_id": source_oid},
        {
            "$set": {
                "filename": request.filename,
                "updatedAt": datetime.utcnow(),
            }
        },
        return_document=True,
    )

    if not update_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Return updated source
    return SourceResponse(
        id=str(update_result["_id"]),
        project_id=str(update_result["projectId"]),
        user_id=str(update_result["userId"]),
        filename=update_result["filename"],
        file_type=SourceType(update_result["fileType"]),
        file_size=update_result["fileSize"],
        s3_key=update_result["s3Key"],
        status=SourceStatus(update_result["status"]),
        parsed_text=update_result.get("parsedText"),
        word_count=update_result.get("wordCount"),
        error_message=update_result.get("errorMessage"),
        created_at=update_result["createdAt"],
    )


@router.get(
    "/{source_id}/download",
    summary="Download source file",
    responses={
        200: {"description": "Presigned download URL"},
        404: {"description": "Source not found"},
    },
)
async def download_source(
    source_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Get a presigned URL to download the source file from S3/MinIO storage.

    Returns a presigned URL that the client can use to download directly from storage.
    This is much faster than streaming through the API.
    """
    db = get_database()

    # Validate source ID
    try:
        source_oid = ObjectId(source_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Query source with ownership validation
    source = await db.sources.find_one(
        {"_id": source_oid, "userId": ObjectId(current_user["_id"])}
    )

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Generate presigned URL for direct download from S3
    try:
        # Verify file exists first
        exists = await s3_client.file_exists(source["s3Key"])
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found in storage",
            )

        # Generate presigned URL (valid for 1 hour)
        download_url = await s3_client.get_presigned_url(
            s3_key=source["s3Key"],
            filename=source["filename"]
        )

        return {"downloadUrl": download_url, "filename": source["filename"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate download URL: {str(e)}",
        )


@router.delete(
    "/{source_id}",
    response_model=SourceDeleteResponse,
    response_model_by_alias=True,
    summary="Delete source file",
    responses={
        200: {"description": "Source deleted successfully"},
        404: {"description": "Source not found"},
    },
)
async def delete_source(
    source_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Delete a source file.

    This will:
    1. Remove the file from S3/MinIO storage
    2. Delete the source record from MongoDB
    """
    db = get_database()

    # Validate source ID
    try:
        source_oid = ObjectId(source_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Query source with ownership validation
    source = await db.sources.find_one(
        {"_id": source_oid, "userId": ObjectId(current_user["_id"])}
    )

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=SOURCE_STRINGS["SOURCE_NOT_FOUND"],
        )

    # Delete from S3 first
    try:
        await s3_client.delete_file(source["s3Key"])
    except Exception as e:
        # Log error but continue with MongoDB deletion
        print(f"Warning: Failed to delete S3 file {source['s3Key']}: {e}")

    # Delete from MongoDB
    await db.sources.delete_one({"_id": source_oid})

    # Audit log the deletion
    await AuditLogService.log_event(
        event_type=AuditEventType.SOURCE_DELETED,
        action=AuditAction.ALLOW,
        user_id=str(current_user["_id"]),
        details={
            "source_id": source_id,
            "filename": source.get("fileName", "unknown"),
            "s3_key": source.get("s3Key", "unknown"),
        },
    )

    return SourceDeleteResponse(
        message=SOURCE_STRINGS["SOURCE_DELETED"],
        deleted_id=source_id,
    )
