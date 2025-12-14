# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Hybrid Search Service combining vector and keyword search.

This service provides intelligent search by combining:
1. Vector/semantic search (meaning-based)
2. Keyword/BM25 search (exact matching)
3. Re-ranking for optimal results
"""

import logging
import re
from typing import List, Dict, Optional, Any, Set
from collections import Counter
import math

from pydantic import BaseModel

from app.services.vector_db_service import vector_db_service, SearchResult

logger = logging.getLogger(__name__)


class HybridSearchResult(BaseModel):
    """Result from hybrid search with combined scoring."""
    chunk_id: str
    document_id: str
    text: str
    vector_score: float
    keyword_score: float
    combined_score: float
    page_number: Optional[int] = None
    section: Optional[str] = None
    filename: str
    metadata: Dict[str, Any]


class KeywordSearchEngine:
    """Simple BM25-based keyword search engine."""
    
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        """
        Initialize keyword search engine.
        
        Args:
            k1: BM25 k1 parameter (term frequency saturation)
            b: BM25 b parameter (length normalization)
        """
        self.k1 = k1
        self.b = b
        self.avg_doc_length = 0.0
        self.doc_count = 0
        self.idf_cache: Dict[str, float] = {}
    
    def tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into terms.
        
        Args:
            text: Text to tokenize
            
        Returns:
            List of lowercase tokens
        """
        # Remove punctuation and split
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        tokens = text.split()
        
        # Remove stop words (common English words)
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
        }
        
        return [token for token in tokens if token not in stop_words and len(token) > 2]
    
    def calculate_idf(self, term: str, documents: List[Dict[str, Any]]) -> float:
        """
        Calculate inverse document frequency for a term.
        
        Args:
            term: Search term
            documents: List of documents with 'text' field
            
        Returns:
            IDF score
        """
        if term in self.idf_cache:
            return self.idf_cache[term]
        
        # Count documents containing term
        doc_freq = sum(1 for doc in documents if term in self.tokenize(doc.get('text', '')))
        
        # IDF = log((N - df + 0.5) / (df + 0.5) + 1)
        N = len(documents)
        idf = math.log((N - doc_freq + 0.5) / (doc_freq + 0.5) + 1)
        
        self.idf_cache[term] = idf
        return idf
    
    def calculate_bm25(
        self,
        query_terms: List[str],
        doc_terms: List[str],
        doc_length: int,
        avg_doc_length: float,
        idf_scores: Dict[str, float]
    ) -> float:
        """
        Calculate BM25 score for document.
        
        Args:
            query_terms: Query tokens
            doc_terms: Document tokens
            doc_length: Document length
            avg_doc_length: Average document length
            idf_scores: IDF scores for query terms
            
        Returns:
            BM25 score
        """
        score = 0.0
        term_freq = Counter(doc_terms)
        
        for term in query_terms:
            if term not in term_freq:
                continue
            
            tf = term_freq[term]
            idf = idf_scores.get(term, 0.0)
            
            # BM25 formula
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (1 - self.b + self.b * (doc_length / avg_doc_length))
            
            score += idf * (numerator / denominator)
        
        return score
    
    def search(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Perform keyword search using BM25.
        
        Args:
            query: Search query
            documents: List of documents to search
            top_k: Number of results to return
            
        Returns:
            List of results with BM25 scores
        """
        if not documents:
            return []
        
        # Tokenize query
        query_terms = self.tokenize(query)
        
        if not query_terms:
            return []
        
        # Calculate average document length
        doc_lengths = [len(self.tokenize(doc.get('text', ''))) for doc in documents]
        avg_doc_length = sum(doc_lengths) / len(doc_lengths) if doc_lengths else 1.0
        
        # Calculate IDF scores for query terms
        idf_scores = {term: self.calculate_idf(term, documents) for term in query_terms}
        
        # Score all documents
        results = []
        for doc, doc_length in zip(documents, doc_lengths):
            doc_terms = self.tokenize(doc.get('text', ''))
            
            if not doc_terms:
                continue
            
            score = self.calculate_bm25(
                query_terms,
                doc_terms,
                doc_length,
                avg_doc_length,
                idf_scores
            )
            
            if score > 0:
                results.append({
                    **doc,
                    'bm25_score': score
                })
        
        # Sort by score and return top k
        results.sort(key=lambda x: x['bm25_score'], reverse=True)
        return results[:top_k]


class HybridSearchService:
    """Service for hybrid vector + keyword search."""
    
    def __init__(self):
        """Initialize hybrid search service."""
        self.keyword_engine = KeywordSearchEngine()
        self.vector_weight = 0.7  # 70% weight to vector search
        self.keyword_weight = 0.3  # 30% weight to keyword search
    
    def set_weights(self, vector_weight: float, keyword_weight: float):
        """
        Set relative weights for vector and keyword search.
        
        Args:
            vector_weight: Weight for vector search (0-1)
            keyword_weight: Weight for keyword search (0-1)
        """
        total = vector_weight + keyword_weight
        self.vector_weight = vector_weight / total
        self.keyword_weight = keyword_weight / total
        
        logger.info(
            f"Updated search weights: vector={self.vector_weight:.2f}, "
            f"keyword={self.keyword_weight:.2f}"
        )
    
    async def search(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        openai_client: Any,
        top_k: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None,
        min_score: float = 0.5,
        use_vector: bool = True,
        use_keyword: bool = True
    ) -> List[HybridSearchResult]:
        """
        Perform hybrid search combining vector and keyword methods.
        
        Args:
            query: Search query
            documents: Available documents (for keyword search)
            openai_client: OpenAI client (for vector search)
            top_k: Number of results to return
            filter_dict: Metadata filters for vector search
            min_score: Minimum combined score threshold
            use_vector: Enable vector search
            use_keyword: Enable keyword search
            
        Returns:
            List of hybrid search results sorted by combined score
        """
        vector_results: Dict[str, SearchResult] = {}
        keyword_results: Dict[str, float] = {}
        
        # 1. Vector search
        if use_vector and vector_db_service.pinecone_initialized:
            try:
                logger.info(f"Performing vector search for: {query[:50]}...")
                vector_matches = await vector_db_service.search(
                    query_text=query,
                    openai_client=openai_client,
                    top_k=top_k * 2,  # Get more for re-ranking
                    filter_dict=filter_dict,
                    min_score=0.6  # Lower threshold, will re-rank
                )
                
                vector_results = {r.chunk_id: r for r in vector_matches}
                logger.info(f"Vector search returned {len(vector_results)} results")
                
            except Exception as e:
                logger.error(f"Vector search failed: {str(e)}", exc_info=True)
        
        # 2. Keyword search
        if use_keyword and documents:
            try:
                logger.info(f"Performing keyword search for: {query[:50]}...")
                keyword_matches = self.keyword_engine.search(
                    query=query,
                    documents=documents,
                    top_k=top_k * 2
                )
                
                keyword_results = {
                    doc.get('chunk_id', doc.get('_id', '')): doc.get('bm25_score', 0.0)
                    for doc in keyword_matches
                }
                logger.info(f"Keyword search returned {len(keyword_results)} results")
                
            except Exception as e:
                logger.error(f"Keyword search failed: {str(e)}", exc_info=True)
        
        # 3. Combine results
        all_chunk_ids: Set[str] = set(vector_results.keys()) | set(keyword_results.keys())
        
        if not all_chunk_ids:
            logger.warning("No results from either search method")
            return []
        
        # Normalize scores to 0-1 range
        max_vector_score = max((r.score for r in vector_results.values()), default=1.0)
        max_keyword_score = max(keyword_results.values(), default=1.0)
        
        # Calculate combined scores
        combined_results = []
        
        for chunk_id in all_chunk_ids:
            # Get scores (default to 0 if not found)
            vector_result = vector_results.get(chunk_id)
            vector_score = (vector_result.score / max_vector_score) if vector_result else 0.0
            keyword_score = (keyword_results.get(chunk_id, 0.0) / max_keyword_score)
            
            # Combined score (weighted average)
            combined_score = (
                self.vector_weight * vector_score +
                self.keyword_weight * keyword_score
            )
            
            # Skip if below threshold
            if combined_score < min_score:
                continue
            
            # Get document data (prefer vector result for metadata)
            if vector_result:
                combined_results.append(HybridSearchResult(
                    chunk_id=chunk_id,
                    document_id=vector_result.document_id,
                    text=vector_result.text,
                    vector_score=vector_score,
                    keyword_score=keyword_score,
                    combined_score=combined_score,
                    page_number=vector_result.page_number,
                    section=vector_result.section,
                    filename=vector_result.filename,
                    metadata=vector_result.metadata
                ))
            else:
                # Keyword-only result, find in documents
                doc = next((d for d in documents if d.get('chunk_id') == chunk_id), None)
                if doc:
                    combined_results.append(HybridSearchResult(
                        chunk_id=chunk_id,
                        document_id=doc.get('document_id', ''),
                        text=doc.get('text', ''),
                        vector_score=vector_score,
                        keyword_score=keyword_score,
                        combined_score=combined_score,
                        page_number=doc.get('page_number'),
                        section=doc.get('section'),
                        filename=doc.get('filename', 'Unknown'),
                        metadata=doc
                    ))
        
        # Sort by combined score and return top k
        combined_results.sort(key=lambda x: x.combined_score, reverse=True)
        final_results = combined_results[:top_k]
        
        logger.info(
            f"Hybrid search completed: {len(final_results)} results "
            f"(vector: {len(vector_results)}, keyword: {len(keyword_results)})"
        )
        
        return final_results
    
    async def search_with_fallback(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        openai_client: Any,
        top_k: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[HybridSearchResult]:
        """
        Search with automatic fallback: hybrid → vector → keyword.
        
        Args:
            query: Search query
            documents: Available documents
            openai_client: OpenAI client
            top_k: Number of results
            filter_dict: Metadata filters
            
        Returns:
            Search results
        """
        # Try hybrid search first
        results = await self.search(
            query=query,
            documents=documents,
            openai_client=openai_client,
            top_k=top_k,
            filter_dict=filter_dict,
            use_vector=True,
            use_keyword=True
        )
        
        if results:
            logger.info(f"Hybrid search successful: {len(results)} results")
            return results
        
        # Fallback to vector-only
        logger.warning("Hybrid search failed, trying vector-only")
        results = await self.search(
            query=query,
            documents=documents,
            openai_client=openai_client,
            top_k=top_k,
            filter_dict=filter_dict,
            use_vector=True,
            use_keyword=False
        )
        
        if results:
            logger.info(f"Vector search successful: {len(results)} results")
            return results
        
        # Final fallback to keyword-only
        logger.warning("Vector search failed, trying keyword-only")
        results = await self.search(
            query=query,
            documents=documents,
            openai_client=openai_client,
            top_k=top_k,
            filter_dict=filter_dict,
            use_vector=False,
            use_keyword=True
        )
        
        logger.info(f"Keyword search returned: {len(results)} results")
        return results


# Singleton instance
hybrid_search_service = HybridSearchService()
