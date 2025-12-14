# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Vector Database Service for semantic search and retrieval.

This service manages vector embeddings and semantic search using Pinecone,
enabling advanced RAG capabilities with hybrid search (vector + keyword).
"""

import logging
import hashlib
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime
import asyncio

from pydantic import BaseModel
import numpy as np

logger = logging.getLogger(__name__)


class VectorMetadata(BaseModel):
    """Metadata for vector embeddings."""
    document_id: str
    chunk_id: str
    text: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    filename: str
    file_type: str
    created_at: str
    project_id: Optional[str] = None
    user_id: Optional[str] = None


class SearchResult(BaseModel):
    """Result from vector search."""
    chunk_id: str
    document_id: str
    text: str
    score: float
    page_number: Optional[int] = None
    section: Optional[str] = None
    filename: str
    metadata: Dict[str, Any]


class VectorDBService:
    """Service for vector database operations using Pinecone."""
    
    def __init__(self):
        """Initialize vector database service."""
        self.pinecone_initialized = False
        self.index_name = "serelo-vectors"
        self.dimension = 1536  # OpenAI ada-002 dimension
        self.metric = "cosine"
        self.index = None
        
    async def initialize(self, api_key: str, environment: str = "us-east-1") -> bool:
        """
        Initialize Pinecone connection.
        
        Args:
            api_key: Pinecone API key
            environment: Pinecone environment
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import pinecone
            
            # Initialize Pinecone
            pinecone.init(api_key=api_key, environment=environment)
            
            # Create index if it doesn't exist
            existing_indexes = pinecone.list_indexes()
            if self.index_name not in existing_indexes:
                logger.info(f"Creating Pinecone index: {self.index_name}")
                pinecone.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric=self.metric,
                    metadata_config={
                        "indexed": ["document_id", "project_id", "user_id", "file_type"]
                    }
                )
                # Wait for index to be ready
                await asyncio.sleep(5)
            
            # Connect to index
            self.index = pinecone.Index(self.index_name)
            self.pinecone_initialized = True
            
            logger.info(f"Pinecone initialized successfully: {self.index_name}")
            return True
            
        except ImportError:
            logger.warning("Pinecone not installed. Vector search will fall back to keyword search.")
            return False
        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {str(e)}", exc_info=True)
            return False
    
    def generate_chunk_id(self, document_id: str, chunk_text: str, index: int) -> str:
        """
        Generate unique chunk ID.
        
        Args:
            document_id: Source document ID
            chunk_text: Chunk text
            index: Chunk index in document
            
        Returns:
            Unique chunk ID
        """
        content = f"{document_id}:{index}:{chunk_text[:100]}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    async def chunk_text(
        self,
        text: str,
        chunk_size: int = 500,
        overlap: int = 50
    ) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to chunk
            chunk_size: Target chunk size in tokens (approximate)
            overlap: Overlap between chunks in tokens
            
        Returns:
            List of text chunks
        """
        if not text:
            return []
        
        # Approximate: 1 token ≈ 4 characters
        char_chunk_size = chunk_size * 4
        char_overlap = overlap * 4
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + char_chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for period, question mark, or exclamation
                last_sentence = max(
                    chunk.rfind('. '),
                    chunk.rfind('? '),
                    chunk.rfind('! ')
                )
                if last_sentence > char_chunk_size * 0.7:  # At least 70% of chunk
                    chunk = chunk[:last_sentence + 1]
                    end = start + last_sentence + 1
            
            chunks.append(chunk.strip())
            start = end - char_overlap
        
        logger.debug(f"Split text into {len(chunks)} chunks")
        return chunks
    
    async def embed_text(self, text: str, openai_client: Any) -> List[float]:
        """
        Generate embedding for text using OpenAI.
        
        Args:
            text: Text to embed
            openai_client: OpenAI client instance
            
        Returns:
            Embedding vector
        """
        try:
            response = await openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {str(e)}", exc_info=True)
            raise
    
    async def upsert_document(
        self,
        document_id: str,
        text: str,
        metadata: Dict[str, Any],
        openai_client: Any,
        chunk_size: int = 500,
        overlap: int = 50
    ) -> Dict[str, Any]:
        """
        Chunk document and upsert vectors to Pinecone.
        
        Args:
            document_id: Source document ID
            text: Document text
            metadata: Document metadata
            openai_client: OpenAI client
            chunk_size: Chunk size in tokens
            overlap: Overlap between chunks
            
        Returns:
            Summary of upsert operation
        """
        if not self.pinecone_initialized:
            raise RuntimeError("Pinecone not initialized")
        
        try:
            # Chunk text
            chunks = await self.chunk_text(text, chunk_size, overlap)
            
            if not chunks:
                logger.warning(f"No chunks generated for document {document_id}")
                return {"chunks_processed": 0, "chunks_skipped": 0}
            
            # Generate embeddings and upsert
            vectors = []
            for i, chunk in enumerate(chunks):
                chunk_id = self.generate_chunk_id(document_id, chunk, i)
                
                # Generate embedding
                embedding = await self.embed_text(chunk, openai_client)
                
                # Prepare metadata
                chunk_metadata = {
                    **metadata,
                    "chunk_id": chunk_id,
                    "chunk_index": i,
                    "text": chunk[:1000],  # Limit text in metadata
                    "created_at": datetime.utcnow().isoformat()
                }
                
                vectors.append((chunk_id, embedding, chunk_metadata))
            
            # Batch upsert (max 100 vectors per batch)
            batch_size = 100
            chunks_processed = 0
            
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                self.index.upsert(vectors=batch)
                chunks_processed += len(batch)
                logger.debug(f"Upserted batch {i // batch_size + 1} ({len(batch)} vectors)")
            
            logger.info(
                f"Upserted {chunks_processed} chunks for document {document_id}"
            )
            
            return {
                "chunks_processed": chunks_processed,
                "chunks_skipped": 0,
                "document_id": document_id
            }
            
        except Exception as e:
            logger.error(f"Failed to upsert document: {str(e)}", exc_info=True)
            raise
    
    async def search(
        self,
        query_text: str,
        openai_client: Any,
        top_k: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None,
        min_score: float = 0.7
    ) -> List[SearchResult]:
        """
        Semantic search using vector similarity.
        
        Args:
            query_text: Search query
            openai_client: OpenAI client
            top_k: Number of results to return
            filter_dict: Metadata filters (e.g., {"project_id": "123"})
            min_score: Minimum similarity score (0-1)
            
        Returns:
            List of search results sorted by relevance
        """
        if not self.pinecone_initialized:
            logger.warning("Pinecone not initialized, falling back to empty results")
            return []
        
        try:
            # Generate query embedding
            query_embedding = await self.embed_text(query_text, openai_client)
            
            # Search Pinecone
            search_results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                filter=filter_dict,
                include_metadata=True
            )
            
            # Parse results
            results = []
            for match in search_results.matches:
                if match.score >= min_score:
                    metadata = match.metadata
                    results.append(SearchResult(
                        chunk_id=match.id,
                        document_id=metadata.get("document_id", ""),
                        text=metadata.get("text", ""),
                        score=match.score,
                        page_number=metadata.get("page_number"),
                        section=metadata.get("section"),
                        filename=metadata.get("filename", "Unknown"),
                        metadata=metadata
                    ))
            
            logger.info(
                f"Vector search: {len(results)} results above threshold {min_score} "
                f"(from {len(search_results.matches)} total)"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Vector search failed: {str(e)}", exc_info=True)
            return []
    
    async def delete_document(self, document_id: str) -> bool:
        """
        Delete all vectors for a document.
        
        Args:
            document_id: Document ID to delete
            
        Returns:
            True if successful
        """
        if not self.pinecone_initialized:
            return False
        
        try:
            # Delete by metadata filter
            self.index.delete(filter={"document_id": document_id})
            logger.info(f"Deleted vectors for document {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete document vectors: {str(e)}", exc_info=True)
            return False
    
    async def delete_project(self, project_id: str) -> bool:
        """
        Delete all vectors for a project.
        
        Args:
            project_id: Project ID to delete
            
        Returns:
            True if successful
        """
        if not self.pinecone_initialized:
            return False
        
        try:
            self.index.delete(filter={"project_id": project_id})
            logger.info(f"Deleted vectors for project {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete project vectors: {str(e)}", exc_info=True)
            return False
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get index statistics.
        
        Returns:
            Index stats
        """
        if not self.pinecone_initialized:
            return {"initialized": False}
        
        try:
            stats = self.index.describe_index_stats()
            return {
                "initialized": True,
                "total_vectors": stats.total_vector_count,
                "dimension": stats.dimension,
                "index_fullness": stats.index_fullness
            }
        except Exception as e:
            logger.error(f"Failed to get stats: {str(e)}", exc_info=True)
            return {"initialized": True, "error": str(e)}


# Singleton instance
vector_db_service = VectorDBService()
