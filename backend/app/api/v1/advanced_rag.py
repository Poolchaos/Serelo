# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Advanced RAG API endpoints for Phase 7 features.

Endpoints for vector search, knowledge graph, and semantic caching.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.v1.users import get_current_user
from app.services.vector_db_service import vector_db_service
from app.services.hybrid_search_service import hybrid_search_service
from app.services.knowledge_graph_service import knowledge_graph_service, EntityType, RelationType
from app.services.semantic_cache_service import semantic_cache_service
from app.services.rag_service import rag_service
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)

router = APIRouter(tags=["advanced-rag"], prefix="/advanced-rag")


# === Request/Response Models ===

class VectorizeDocumentRequest(BaseModel):
    """Request to vectorize a document."""
    document_id: str = Field(..., description="Source document ID")
    project_id: str = Field(..., description="Project ID")
    chunk_size: int = Field(500, description="Chunk size in tokens")
    overlap: int = Field(50, description="Overlap between chunks in tokens")


class VectorizeResponse(BaseModel):
    """Response from vectorization."""
    document_id: str
    chunks_processed: int
    message: str


class SearchRequest(BaseModel):
    """Request for hybrid search."""
    query: str = Field(..., description="Search query")
    project_id: Optional[str] = Field(None, description="Filter by project")
    top_k: int = Field(10, description="Number of results")
    min_score: float = Field(0.5, description="Minimum relevance score")
    use_vector: bool = Field(True, description="Enable vector search")
    use_keyword: bool = Field(True, description="Enable keyword search")


class SearchResultResponse(BaseModel):
    """Search result."""
    chunk_id: str
    document_id: str
    text: str
    vector_score: float
    keyword_score: float
    combined_score: float
    filename: str
    page_number: Optional[int] = None


class SearchResponse(BaseModel):
    """Response from search."""
    results: List[SearchResultResponse]
    total_results: int
    method: str  # "hybrid", "vector-only", "keyword-only"


class ExtractEntitiesRequest(BaseModel):
    """Request to extract entities from text."""
    text: str = Field(..., description="Text to analyze")
    document_id: str = Field(..., description="Source document ID")
    project_id: str = Field(..., description="Project ID")


class EntityResponse(BaseModel):
    """Entity response."""
    entity_id: str
    name: str
    type: str
    mentions: int


class ExtractEntitiesResponse(BaseModel):
    """Response from entity extraction."""
    entities: List[EntityResponse]
    relationships: List[Dict[str, Any]]
    total_entities: int
    total_relationships: int


class KnowledgeGraphQueryRequest(BaseModel):
    """Request to query knowledge graph."""
    entity_id: str = Field(..., description="Starting entity ID")
    max_depth: int = Field(2, description="Maximum relationship depth")


class CacheStatsResponse(BaseModel):
    """Cache statistics."""
    enabled: bool
    total_cached_responses: Optional[int] = None
    total_contexts: Optional[int] = None
    total_accesses: Optional[int] = None
    hit_rate: Optional[float] = None


# === Endpoints ===

@router.post("/vectorize", response_model=VectorizeResponse)
async def vectorize_document(
    request: VectorizeDocumentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Vectorize a document and store embeddings in Pinecone.

    This endpoint chunks the document and generates vector embeddings
    for semantic search.
    """
    try:
        # Get document from MongoDB — ownership check FIRST (Zero Trust)
        db = get_database()
        from bson import ObjectId

        # RT-02 FIX: Enforce document ownership — filter by current user's ID
        user_id = current_user["_id"]
        document = await db.sources.find_one({
            "_id": ObjectId(request.document_id),
            "userId": ObjectId(user_id),
            "status": "parsed"
        })

        if not document:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Document not found, not parsed, or access denied"
            )

        if not vector_db_service.pinecone_initialized:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Vector database not initialized"
            )

        text = document.get("parsedText", "")
        if not text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document has no parsed text"
            )

        # Vectorize document
        from app.services.llm_service import llm_service
        openai_client = await llm_service.get_openai_client()

        result = await vector_db_service.upsert_document(
            document_id=request.document_id,
            text=text,
            metadata={
                "document_id": request.document_id,
                "project_id": request.project_id,
                "filename": document.get("filename", "Unknown"),
                "file_type": document.get("fileType", "unknown"),
                "user_id": str(current_user["_id"])
            },
            openai_client=openai_client,
            chunk_size=request.chunk_size,
            overlap=request.overlap
        )

        return VectorizeResponse(
            document_id=request.document_id,
            chunks_processed=result["chunks_processed"],
            message=f"Document vectorized successfully: {result['chunks_processed']} chunks"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Vectorization failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Vectorization failed: {str(e)}"
        )


@router.post("/search", response_model=SearchResponse)
async def hybrid_search(
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Perform hybrid vector + keyword search across documents.

    Combines semantic similarity (vector search) with keyword matching
    for optimal results.
    """
    try:
        # Get user's documents for keyword search
        db = get_database()
        from bson import ObjectId

        # RT-06 FIX: Always filter by current user's ID
        user_id = current_user["_id"]
        query_filter = {"status": "parsed", "userId": ObjectId(user_id)}
        if request.project_id:
            query_filter["projectId"] = ObjectId(request.project_id)

        cursor = db.sources.find(query_filter)
        documents_list = await cursor.to_list(length=100)  # Limit to 100 docs

        # Prepare documents for search
        documents = []
        for doc in documents_list:
            text = doc.get("parsedText", "")
            if text:
                documents.append({
                    "chunk_id": str(doc["_id"]),
                    "document_id": str(doc["_id"]),
                    "text": text,
                    "filename": doc.get("filename", "Unknown")
                })

        # Perform hybrid search
        from app.services.llm_service import llm_service
        openai_client = await llm_service.get_openai_client()

        results = await hybrid_search_service.search(
            query=request.query,
            documents=documents,
            openai_client=openai_client,
            top_k=request.top_k,
            filter_dict={"project_id": request.project_id} if request.project_id else None,
            min_score=request.min_score,
            use_vector=request.use_vector,
            use_keyword=request.use_keyword
        )

        # Determine method used
        method = "hybrid"
        if not request.use_vector:
            method = "keyword-only"
        elif not request.use_keyword:
            method = "vector-only"

        return SearchResponse(
            results=[
                SearchResultResponse(
                    chunk_id=r.chunk_id,
                    document_id=r.document_id,
                    text=r.text[:500],  # Truncate for response
                    vector_score=r.vector_score,
                    keyword_score=r.keyword_score,
                    combined_score=r.combined_score,
                    filename=r.filename,
                    page_number=r.page_number
                )
                for r in results
            ],
            total_results=len(results),
            method=method
        )

    except Exception as e:
        logger.error(f"Search failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.post("/extract-entities", response_model=ExtractEntitiesResponse)
async def extract_entities(
    request: ExtractEntitiesRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Extract entities and relationships from text for knowledge graph.

    Identifies people, organizations, locations, and their relationships.
    """
    try:
        # Extract entities
        entities = await knowledge_graph_service.extract_entities(
            text=request.text,
            document_id=request.document_id,
            project_id=request.project_id
        )

        # Extract relationships
        relationships = await knowledge_graph_service.extract_relationships(
            text=request.text,
            entities=entities,
            document_id=request.document_id
        )

        # Store in database (RT-07: pass user_id for tenant isolation)
        user_id = str(current_user["_id"])
        if entities or relationships:
            result = await knowledge_graph_service.store_graph(
                entities=entities,
                relationships=relationships,
                project_id=request.project_id,
                user_id=user_id,
            )

            logger.info(
                f"Stored knowledge graph: {result['entities']} entities, "
                f"{result['relationships']} relationships"
            )

        return ExtractEntitiesResponse(
            entities=[
                EntityResponse(
                    entity_id=e.entity_id,
                    name=e.name,
                    type=e.type.value,
                    mentions=e.mentions
                )
                for e in entities
            ],
            relationships=[
                {
                    "source": r.source_entity_id,
                    "target": r.target_entity_id,
                    "type": r.type.value,
                    "confidence": r.confidence
                }
                for r in relationships
            ],
            total_entities=len(entities),
            total_relationships=len(relationships)
        )

    except Exception as e:
        logger.error(f"Entity extraction failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Entity extraction failed: {str(e)}"
        )


@router.post("/knowledge-graph/query")
async def query_knowledge_graph(
    request: KnowledgeGraphQueryRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Query knowledge graph to find related entities.

    Performs breadth-first search to find entities connected to the
    starting entity within the specified depth.
    """
    try:
        # RT-07: scope query to current user
        user_id = str(current_user["_id"])
        result = await knowledge_graph_service.get_related_entities(
            entity_id=request.entity_id,
            max_depth=request.max_depth,
            user_id=user_id,
        )

        return {
            "entity_id": request.entity_id,
            "max_depth": request.max_depth,
            "entities": result["entities"],
            "relationships": result["relationships"],
            "total_entities": len(result["entities"]),
            "total_relationships": len(result["relationships"])
        }

    except Exception as e:
        logger.error(f"Knowledge graph query failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Knowledge graph query failed: {str(e)}"
        )


@router.get("/cache/stats", response_model=CacheStatsResponse)
async def get_cache_stats(
    current_user: dict = Depends(get_current_user)
):
    """
    Get semantic cache statistics.

    Returns cache usage metrics including hit rate and total cached responses.
    """
    try:
        stats = await semantic_cache_service.get_stats()

        # Calculate hit rate if we have the data
        hit_rate = None
        if stats.get("total_accesses") and stats.get("total_cached_responses"):
            # Approximate hit rate (simplified calculation)
            hit_rate = min(
                stats["total_accesses"] / (stats["total_cached_responses"] * 2),
                1.0
            )

        return CacheStatsResponse(
            enabled=stats.get("enabled", False),
            total_cached_responses=stats.get("total_cached_responses"),
            total_contexts=stats.get("total_contexts"),
            total_accesses=stats.get("total_accesses"),
            hit_rate=hit_rate
        )

    except Exception as e:
        logger.error(f"Failed to get cache stats: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cache stats: {str(e)}"
        )


@router.get("/stats")
async def get_advanced_rag_stats(
    current_user: dict = Depends(get_current_user)
):
    """
    Get overall Advanced RAG statistics.

    Returns stats for vector DB, knowledge graph, and semantic cache.
    Requires admin role.
    """
    # RT-08 FIX: Only admins can view global platform stats
    user_role = current_user.get("role", "user")
    if isinstance(user_role, str):
        is_admin = user_role.lower() == "admin"
    else:
        is_admin = getattr(user_role, "value", str(user_role)).lower() == "admin"
    if not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to view global statistics"
        )
    try:
        vector_stats = await vector_db_service.get_stats()
        cache_stats = await semantic_cache_service.get_stats()

        # Get knowledge graph stats
        db = get_database()
        entity_count = await db.knowledge_graph_entities.count_documents({})
        relationship_count = await db.knowledge_graph_relationships.count_documents({})

        return {
            "vector_database": vector_stats,
            "knowledge_graph": {
                "total_entities": entity_count,
                "total_relationships": relationship_count
            },
            "semantic_cache": cache_stats,
            "advanced_retrieval_enabled": rag_service.use_advanced_retrieval
        }

    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get stats: {str(e)}"
        )
