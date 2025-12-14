# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
RAG (Retrieval-Augmented Generation) Service for source-grounded content generation.

This service extracts and processes source documents to provide context for AI generation,
enabling source-grounded generation with [NEEDS_INPUT] markers for insufficient data.

Enhanced with Phase 7 features:
- Vector database integration for semantic search
- Hybrid search (vector + keyword)
- Knowledge graph enrichment
- Semantic caching
"""

import logging
import re
from typing import List, Dict, Optional, Any, Tuple
from bson import ObjectId

from app.db.mongodb import get_database
from app.services.vector_db_service import vector_db_service
from app.services.hybrid_search_service import hybrid_search_service
from app.services.knowledge_graph_service import knowledge_graph_service

logger = logging.getLogger(__name__)


class RAGService:
    """Service for retrieval-augmented generation operations with advanced features."""
    
    def __init__(self):
        """Initialize RAG service."""
        self.use_advanced_retrieval = False  # Enable after Pinecone setup

    async def get_source_context(
        self,
        source_ids: List[str],
        topic: str,
        max_tokens: int = 8000
    ) -> Dict[str, Any]:
        """
        Fetch and concatenate parsed source content for generation.

        Args:
            source_ids: List of source document IDs
            topic: Topic/title for the post (for future semantic filtering)
            max_tokens: Maximum token budget for combined sources

        Returns:
            Dictionary containing:
                - sources: List of source documents
                - combined_text: Concatenated source content with separators
                - token_count: Estimated token count
                - truncated: Whether content was truncated
                - source_filenames: List of source filenames

        Raises:
            ValueError: If source_ids is empty or invalid
        """
        if not source_ids or len(source_ids) == 0:
            raise ValueError("source_ids cannot be empty")

        try:
            db = get_database()

            # Convert string IDs to ObjectIds
            object_ids = [ObjectId(sid) for sid in source_ids]

            # Query for parsed sources
            cursor = db.sources.find({
                "_id": {"$in": object_ids},
                "status": "parsed",
                "parsedText": {"$exists": True, "$ne": None}
            })

            sources = await cursor.to_list(length=None)

            if not sources:
                logger.warning(f"No parsed sources found for IDs: {source_ids}")
                return {
                    "sources": [],
                    "combined_text": "",
                    "token_count": 0,
                    "truncated": False,
                    "source_filenames": []
                }

            # Concatenate sources with separators
            combined_parts = []
            source_filenames = []

            for i, source in enumerate(sources, 1):
                filename = source.get("filename", f"Source {i}")
                source_filenames.append(filename)
                parsed_text = source.get("parsedText", "")

                separator = f"\n\n{'=' * 60}\n=== SOURCE {i}: {filename} ===\n{'=' * 60}\n\n"
                combined_parts.append(separator + parsed_text)

            combined_text = "".join(combined_parts)

            # Estimate token count (rough: 1 token ≈ 4 characters)
            token_count = len(combined_text) // 4
            truncated = False

            # Truncate if exceeds max_tokens
            if token_count > max_tokens:
                truncated = True
                target_chars = max_tokens * 4
                combined_text = combined_text[:target_chars] + "\n\n[...CONTENT TRUNCATED...]"
                token_count = max_tokens
                logger.info(f"Source content truncated from {len(combined_text)} to {target_chars} chars")

            logger.info(
                f"Loaded {len(sources)} source(s) with {token_count} tokens "
                f"(truncated: {truncated})"
            )

            return {
                "sources": sources,
                "combined_text": combined_text,
                "token_count": token_count,
                "truncated": truncated,
                "source_filenames": source_filenames
            }

        except Exception as e:
            logger.error(f"Error in get_source_context: {str(e)}", exc_info=True)
            raise

    async def check_source_coverage(
        self,
        source_text: str,
        required_topics: List[str]
    ) -> Dict[str, Any]:
        """
        Check if source text covers required topics (simple keyword matching for V1).

        Args:
            source_text: Combined source text content
            required_topics: List of topics/keywords to check for

        Returns:
            Dictionary containing:
                - coverage_score: Float 0-1 indicating coverage percentage
                - covered_topics: List of topics found in sources
                - missing_topics: List of topics not found in sources

        Raises:
            ValueError: If source_text is empty or required_topics is invalid
        """
        if not source_text:
            raise ValueError("source_text cannot be empty")

        if not required_topics or not isinstance(required_topics, list):
            raise ValueError("required_topics must be a non-empty list")

        try:
            # Normalize source text to lowercase for matching
            normalized_text = source_text.lower()

            covered_topics = []
            missing_topics = []

            for topic in required_topics:
                # Simple keyword matching (case-insensitive)
                if topic.lower() in normalized_text:
                    covered_topics.append(topic)
                else:
                    missing_topics.append(topic)

            coverage_score = len(covered_topics) / len(required_topics) if required_topics else 0.0

            logger.info(
                f"Coverage check: {len(covered_topics)}/{len(required_topics)} topics covered "
                f"(score: {coverage_score:.2f})"
            )

            return {
                "coverage_score": coverage_score,
                "covered_topics": covered_topics,
                "missing_topics": missing_topics
            }

        except Exception as e:
            logger.error(f"Error in check_source_coverage: {str(e)}", exc_info=True)
            raise

    def parse_needs_input_markers(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse [NEEDS_INPUT: ...] markers from generated content.

        Args:
            text: Markdown content to parse

        Returns:
            List of dictionaries containing:
                - marker_text: Full marker text
                - reason: Explanation extracted from marker
                - location: Character position in text

        Raises:
            ValueError: If text is empty
        """
        if not text:
            raise ValueError("text cannot be empty")

        try:
            # Regex pattern to match [NEEDS_INPUT: explanation]
            # Case-insensitive, flexible whitespace
            pattern = r'\[NEEDS_INPUT:\s*([^\]]+)\]'

            markers = []
            for match in re.finditer(pattern, text, re.IGNORECASE):
                markers.append({
                    "marker_text": match.group(0),
                    "reason": match.group(1).strip(),
                    "location": match.start()
                })

            logger.info(f"Found {len(markers)} [NEEDS_INPUT] marker(s)")
            return markers

        except Exception as e:
            logger.error(f"Error in parse_needs_input_markers: {str(e)}", exc_info=True)
            raise

    def extract_section_from_location(
        self,
        markdown: str,
        location: int
    ) -> Optional[str]:
        """
        Find the section heading (H2 or H3) that contains the given character position.

        Args:
            markdown: Full markdown content
            location: Character position to search from

        Returns:
            Section heading text (without ## or ###), or None if not found

        Raises:
            ValueError: If markdown is empty or location is invalid
        """
        if not markdown:
            raise ValueError("markdown cannot be empty")

        if location < 0 or location > len(markdown):
            raise ValueError(f"location {location} out of bounds (text length: {len(markdown)})")

        try:
            # Get text before the location
            text_before = markdown[:location]

            # Find all headings (H2 or H3) before the marker
            heading_pattern = r'^(#{2,3})\s+(.+)$'
            headings = []

            for match in re.finditer(heading_pattern, text_before, re.MULTILINE):
                heading_level = len(match.group(1))  # 2 for ##, 3 for ###
                heading_text = match.group(2).strip()
                heading_position = match.start()

                headings.append({
                    "level": heading_level,
                    "text": heading_text,
                    "position": heading_position
                })

            # Return the most recent heading (closest to the location)
            if headings:
                closest_heading = headings[-1]
                logger.debug(
                    f"Found heading at position {closest_heading['position']}: "
                    f"{closest_heading['text']}"
                )
                return closest_heading["text"]

            logger.debug(f"No heading found before location {location}")
            return None

        except Exception as e:
            logger.error(f"Error in extract_section_from_location: {str(e)}", exc_info=True)
            raise
    
    async def get_source_context_advanced(
        self,
        source_ids: List[str],
        topic: str,
        query: str,
        openai_client: Any,
        project_id: Optional[str] = None,
        max_tokens: int = 8000,
        use_knowledge_graph: bool = True
    ) -> Dict[str, Any]:
        """
        Advanced source context retrieval using hybrid search and knowledge graph.
        
        This method uses vector + keyword search to find the most relevant chunks,
        then enriches with knowledge graph data for better context.
        
        Args:
            source_ids: List of source document IDs
            topic: Topic/title for the post
            query: Specific query or outline for semantic search
            openai_client: OpenAI client for embeddings
            project_id: Project ID for knowledge graph
            max_tokens: Maximum token budget
            use_knowledge_graph: Whether to enrich with knowledge graph
            
        Returns:
            Dictionary with enhanced context data
        """
        if not self.use_advanced_retrieval or not vector_db_service.pinecone_initialized:
            logger.info("Advanced retrieval not available, falling back to basic method")
            return await self.get_source_context(source_ids, topic, max_tokens)
        
        try:
            db = get_database()
            
            # Convert string IDs to ObjectIds
            object_ids = [ObjectId(sid) for sid in source_ids]
            
            # Get source documents
            cursor = db.sources.find({
                "_id": {"$in": object_ids},
                "status": "parsed",
                "parsedText": {"$exists": True, "$ne": None}
            })
            
            sources = await cursor.to_list(length=None)
            
            if not sources:
                logger.warning(f"No parsed sources found for IDs: {source_ids}")
                return {
                    "sources": [],
                    "combined_text": "",
                    "token_count": 0,
                    "truncated": False,
                    "source_filenames": [],
                    "method": "advanced",
                    "chunks_retrieved": 0
                }
            
            # Prepare documents for hybrid search
            documents = []
            for source in sources:
                doc_id = str(source["_id"])
                text = source.get("parsedText", "")
                
                # Chunk text for search
                chunks = await vector_db_service.chunk_text(text, chunk_size=500, overlap=50)
                
                for i, chunk in enumerate(chunks):
                    chunk_id = vector_db_service.generate_chunk_id(doc_id, chunk, i)
                    documents.append({
                        "chunk_id": chunk_id,
                        "document_id": doc_id,
                        "text": chunk,
                        "filename": source.get("filename", f"Source {i+1}"),
                        "page_number": None  # Could extract from metadata
                    })
            
            logger.info(f"Prepared {len(documents)} chunks from {len(sources)} documents")
            
            # Hybrid search for relevant chunks
            search_results = await hybrid_search_service.search_with_fallback(
                query=f"{topic}. {query}",
                documents=documents,
                openai_client=openai_client,
                top_k=20,  # Get top 20 chunks
                filter_dict={"project_id": project_id} if project_id else None
            )
            
            # Build combined text from search results
            combined_parts = []
            source_filenames = list(set(r.filename for r in search_results))
            
            for i, result in enumerate(search_results, 1):
                separator = (
                    f"\n\n{'=' * 60}\n"
                    f"=== CHUNK {i}: {result.filename} ===\n"
                    f"=== Relevance: {result.combined_score:.2f} "
                    f"(vector: {result.vector_score:.2f}, keyword: {result.keyword_score:.2f}) ===\n"
                    f"{'=' * 60}\n\n"
                )
                combined_parts.append(separator + result.text)
            
            combined_text = "".join(combined_parts)
            
            # Enrich with knowledge graph if enabled
            if use_knowledge_graph and project_id:
                try:
                    combined_text = await knowledge_graph_service.enrich_context_with_graph(
                        query=query,
                        base_context=combined_text,
                        project_id=project_id,
                        max_entities=5
                    )
                    logger.info("Context enriched with knowledge graph data")
                except Exception as e:
                    logger.warning(f"Knowledge graph enrichment failed: {str(e)}")
            
            # Estimate token count and truncate if needed
            token_count = len(combined_text) // 4
            truncated = False
            
            if token_count > max_tokens:
                truncated = True
                target_chars = max_tokens * 4
                combined_text = combined_text[:target_chars] + "\n\n[...CONTENT TRUNCATED...]"
                token_count = max_tokens
                logger.info(f"Context truncated from {len(combined_text)} to {target_chars} chars")
            
            logger.info(
                f"Advanced retrieval: {len(search_results)} chunks, {token_count} tokens "
                f"(truncated: {truncated})"
            )
            
            return {
                "sources": sources,
                "combined_text": combined_text,
                "token_count": token_count,
                "truncated": truncated,
                "source_filenames": source_filenames,
                "method": "advanced",
                "chunks_retrieved": len(search_results),
                "search_results": [
                    {
                        "filename": r.filename,
                        "relevance": r.combined_score,
                        "text_preview": r.text[:100]
                    }
                    for r in search_results[:5]  # Top 5 for debugging
                ]
            }
            
        except Exception as e:
            logger.error(f"Advanced retrieval failed: {str(e)}", exc_info=True)
            # Fallback to basic method
            return await self.get_source_context(source_ids, topic, max_tokens)
    
    async def enable_advanced_retrieval(self, openai_api_key: str, pinecone_api_key: str) -> bool:
        """
        Enable advanced retrieval features by initializing vector database.
        
        Args:
            openai_api_key: OpenAI API key for embeddings
            pinecone_api_key: Pinecone API key
            
        Returns:
            True if successful
        """
        try:
            # Initialize Pinecone
            success = await vector_db_service.initialize(
                api_key=pinecone_api_key,
                environment="us-east-1"
            )
            
            if success:
                self.use_advanced_retrieval = True
                logger.info("Advanced RAG retrieval enabled")
                return True
            
            logger.warning("Failed to enable advanced retrieval")
            return False
            
        except Exception as e:
            logger.error(f"Failed to enable advanced retrieval: {str(e)}", exc_info=True)
            return False


# Singleton instance
rag_service = RAGService()
