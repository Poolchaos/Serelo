# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Citation tracking and source attribution API endpoints."""
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field

from app.api.v1.users import get_current_user
from app.services.citation_service import citation_tracker, Citation, ContentWithCitations
from app.db.mongodb import get_database
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/citations", tags=["Citations"])


# Request/Response Models

class CitationRequest(BaseModel):
    """Request to create a citation."""
    text_snippet: str = Field(..., description="Generated text that references the source")
    source_document_id: str = Field(..., description="Source document ID")
    source_document_name: str = Field(..., description="Source document filename")
    page_number: Optional[int] = Field(None, description="Page number in source")
    paragraph_index: Optional[int] = Field(None, description="Paragraph index")
    confidence_score: float = Field(default=0.9, description="Confidence score (0-1)", ge=0, le=1)
    context: Optional[str] = Field(None, description="Source context")


class AddCitationsRequest(BaseModel):
    """Request to add citations to content."""
    content: str = Field(..., description="Generated content")
    citations: List[CitationRequest] = Field(..., description="Citations to add")
    format_style: str = Field(default="standard", description="Citation format (standard, apa, mla, chicago, bluebook)")


class ValidateCitationsRequest(BaseModel):
    """Request to validate citations."""
    citations: List[CitationRequest] = Field(..., description="Citations to validate")
    project_id: str = Field(..., description="Project ID containing source documents")


class CitationValidationResponse(BaseModel):
    """Response for citation validation."""
    valid: bool = Field(..., description="Whether all citations are valid")
    valid_citations: List[dict] = Field(..., description="Valid citations")
    errors: List[str] = Field(..., description="Validation errors")


# Endpoints

@router.post(
    "/add",
    response_model=ContentWithCitations,
    summary="Add citations to content",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        400: {"description": "Bad request - invalid citations"},
    },
)
async def add_citations(
    request: AddCitationsRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ContentWithCitations:
    """
    Add inline citations and footnotes to generated content.
    
    Transforms plain content into content with citation markers [^1], [^2], etc.
    and generates a formatted footnotes section.
    
    Args:
        request: Content and citations to add
        current_user: Authenticated user
        
    Returns:
        ContentWithCitations with inline markers and footnotes
    """
    try:
        # Convert request citations to Citation objects
        citations = [
            citation_tracker.create_citation(
                text_snippet=c.text_snippet,
                source_document_id=c.source_document_id,
                source_document_name=c.source_document_name,
                page_number=c.page_number,
                paragraph_index=c.paragraph_index,
                confidence_score=c.confidence_score,
                context=c.context
            )
            for c in request.citations
        ]
        
        # Add citations to content
        result = citation_tracker.add_citations_to_content(
            content=request.content,
            citations=citations,
            format_style=request.format_style
        )
        
        logger.info(
            f"Added {len(citations)} citations to content for user {current_user['_id']}, "
            f"format: {request.format_style}"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to add citations: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add citations: {str(e)}"
        )


@router.post(
    "/validate",
    response_model=CitationValidationResponse,
    summary="Validate citations against source documents",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        404: {"description": "Project not found"},
    },
)
async def validate_citations(
    request: ValidateCitationsRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> CitationValidationResponse:
    """
    Validate citations against project source documents.
    
    Checks:
    - Source documents exist
    - Page numbers are valid
    - Confidence scores are acceptable
    
    Args:
        request: Citations and project ID
        current_user: Authenticated user
        
    Returns:
        Validation results with errors
    """
    db = get_database()
    user_id = ObjectId(current_user["_id"])
    
    # Get project and verify ownership
    project = await db.projects.find_one({
        "_id": ObjectId(request.project_id),
        "userId": user_id
    })
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Get source documents
    sources = await db.sources.find({
        "projectId": ObjectId(request.project_id)
    }).to_list(None)
    
    # Format sources for validation
    source_docs = [
        {
            "id": str(source["_id"]),
            "filename": source.get("filename", "Unknown"),
            "total_pages": source.get("totalPages", 0)
        }
        for source in sources
    ]
    
    # Convert request citations to Citation objects
    citations = [
        citation_tracker.create_citation(
            text_snippet=c.text_snippet,
            source_document_id=c.source_document_id,
            source_document_name=c.source_document_name,
            page_number=c.page_number,
            paragraph_index=c.paragraph_index,
            confidence_score=c.confidence_score,
            context=c.context
        )
        for c in request.citations
    ]
    
    # Validate
    valid_citations, errors = citation_tracker.validate_citations(
        citations=citations,
        source_documents=source_docs
    )
    
    logger.info(
        f"Validated {len(citations)} citations for project {request.project_id}: "
        f"{len(valid_citations)} valid, {len(errors)} errors"
    )
    
    return CitationValidationResponse(
        valid=len(errors) == 0,
        valid_citations=[c.dict() for c in valid_citations],
        errors=errors
    )


@router.get(
    "/formats",
    response_model=List[dict],
    summary="Get available citation formats",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
    },
)
async def get_citation_formats(
    current_user: Annotated[dict, Depends(get_current_user)]
) -> List[dict]:
    """
    Get list of available citation formats with descriptions.
    
    Returns:
        List of citation formats
    """
    formats = [
        {
            "style": "standard",
            "name": "Standard",
            "description": "Simple format with document name and page number",
            "example": "[^1]: research.pdf, page 12"
        },
        {
            "style": "apa",
            "name": "APA (American Psychological Association)",
            "description": "Academic format common in social sciences",
            "example": "[^1]: research.pdf, p. 12"
        },
        {
            "style": "mla",
            "name": "MLA (Modern Language Association)",
            "description": "Academic format common in humanities",
            "example": "[^1]: research.pdf. 12"
        },
        {
            "style": "chicago",
            "name": "Chicago Manual of Style",
            "description": "Academic and professional format",
            "example": "[^1]: research.pdf, 12."
        },
        {
            "style": "bluebook",
            "name": "Bluebook (Legal Citation)",
            "description": "Standard legal citation format",
            "example": "[^1]: research.pdf at 12."
        }
    ]
    
    return formats


@router.post(
    "/extract",
    response_model=List[dict],
    summary="Extract citations from generated content (experimental)",
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        501: {"description": "Not implemented - requires semantic similarity model"},
    },
)
async def extract_citations(
    content: str = Query(..., description="Generated content"),
    project_id: str = Query(..., description="Project ID"),
    min_confidence: float = Query(0.7, description="Minimum confidence score", ge=0, le=1),
    current_user: Annotated[dict, Depends(get_current_user)] = None
) -> List[dict]:
    """
    Automatically extract citations from content by matching to sources.
    
    **Note**: This is an experimental feature that requires semantic
    similarity models. Currently returns placeholder implementation.
    
    Args:
        content: Generated content to analyze
        project_id: Project ID containing sources
        min_confidence: Minimum confidence threshold
        current_user: Authenticated user
        
    Returns:
        List of automatically extracted citations
    """
    # TODO: Implement with semantic similarity model (sentence transformers, etc.)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=(
            "Automatic citation extraction requires semantic similarity models. "
            "This feature will be available in a future update. "
            "For now, citations must be provided explicitly via the /add endpoint."
        )
    )
