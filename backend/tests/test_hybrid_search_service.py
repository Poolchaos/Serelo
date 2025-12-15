# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Tests for Hybrid Search Service (Phase 7)."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from typing import List

from app.services.hybrid_search_service import (
    hybrid_search_service,
    HybridSearchResult,
    KeywordSearchEngine
)
from app.services.vector_db_service import SearchResult


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client."""
    client = AsyncMock()
    return client


@pytest.fixture
def sample_documents():
    """Sample documents for testing."""
    return [
        {
            "chunk_id": "chunk_1",
            "document_id": "doc_1",
            "text": "Machine learning is a subset of artificial intelligence that focuses on algorithms.",
            "filename": "ml_intro.pdf"
        },
        {
            "chunk_id": "chunk_2",
            "document_id": "doc_2",
            "text": "Deep learning uses neural networks with multiple layers to learn patterns.",
            "filename": "dl_guide.pdf"
        },
        {
            "chunk_id": "chunk_3",
            "document_id": "doc_3",
            "text": "Natural language processing enables computers to understand human language.",
            "filename": "nlp_basics.pdf"
        }
    ]


class TestKeywordSearchEngine:
    """Test suite for KeywordSearchEngine."""
    
    def test_tokenize_basic(self):
        """Test basic tokenization."""
        engine = KeywordSearchEngine()
        tokens = engine.tokenize("This is a test sentence.")
        
        # Stop words and short words should be removed
        assert "test" in tokens
        assert "sentence" in tokens
        assert "this" not in tokens  # Stop word
        assert "is" not in tokens    # Stop word
        assert "a" not in tokens     # Stop word
    
    def test_tokenize_removes_punctuation(self):
        """Test that punctuation is removed."""
        engine = KeywordSearchEngine()
        tokens = engine.tokenize("Hello, world! How are you?")
        
        assert "hello" in tokens
        assert "world" in tokens
        assert "," not in "".join(tokens)
        assert "!" not in "".join(tokens)
    
    def test_tokenize_lowercase(self):
        """Test that tokens are lowercase."""
        engine = KeywordSearchEngine()
        tokens = engine.tokenize("UPPERCASE lowercase MiXeD")
        
        assert all(token.islower() for token in tokens)
    
    def test_search_basic(self, sample_documents):
        """Test basic BM25 search."""
        engine = KeywordSearchEngine()
        
        results = engine.search(
            query="machine learning algorithms",
            documents=sample_documents,
            top_k=3
        )
        
        assert len(results) > 0
        assert all("bm25_score" in r for r in results)
        # Results should be sorted by score
        if len(results) > 1:
            assert results[0]["bm25_score"] >= results[-1]["bm25_score"]
    
    def test_search_relevance(self, sample_documents):
        """Test that search returns relevant results."""
        engine = KeywordSearchEngine()
        
        results = engine.search(
            query="neural networks deep learning",
            documents=sample_documents,
            top_k=3
        )
        
        # Document about deep learning should rank high
        top_result = results[0]
        assert "neural networks" in top_result["text"].lower() or \
               "deep learning" in top_result["text"].lower()
    
    def test_search_no_results(self):
        """Test search with no matching documents."""
        engine = KeywordSearchEngine()
        
        results = engine.search(
            query="quantum computing",
            documents=[
                {"chunk_id": "1", "text": "Machine learning basics"}
            ],
            top_k=5
        )
        
        # Should return empty or very low scores
        assert len(results) == 0 or results[0]["bm25_score"] < 0.1
    
    def test_search_empty_documents(self):
        """Test search with empty documents list."""
        engine = KeywordSearchEngine()
        
        results = engine.search(
            query="test query",
            documents=[],
            top_k=5
        )
        
        assert results == []
    
    def test_calculate_idf_caching(self, sample_documents):
        """Test IDF score caching."""
        engine = KeywordSearchEngine()
        
        # First calculation
        idf1 = engine.calculate_idf("machine", sample_documents)
        
        # Second calculation should use cache
        idf2 = engine.calculate_idf("machine", sample_documents)
        
        assert idf1 == idf2
        assert "machine" in engine.idf_cache


class TestHybridSearchService:
    """Test suite for HybridSearchService."""
    
    def test_set_weights(self):
        """Test setting search weights."""
        hybrid_search_service.set_weights(
            vector_weight=0.8,
            keyword_weight=0.2
        )
        
        assert hybrid_search_service.vector_weight == 0.8
        assert hybrid_search_service.keyword_weight == 0.2
        
        # Reset to defaults
        hybrid_search_service.set_weights(0.7, 0.3)
    
    def test_set_weights_normalization(self):
        """Test that weights are normalized."""
        hybrid_search_service.set_weights(
            vector_weight=3.0,
            keyword_weight=1.0
        )
        
        # Should normalize to 0.75 and 0.25
        assert hybrid_search_service.vector_weight == 0.75
        assert hybrid_search_service.keyword_weight == 0.25
        
        # Reset
        hybrid_search_service.set_weights(0.7, 0.3)
    
    @pytest.mark.asyncio
    async def test_search_keyword_only(self, mock_openai_client, sample_documents):
        """Test keyword-only search."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="machine learning",
                documents=sample_documents,
                openai_client=mock_openai_client,
                top_k=5,
                use_vector=False,
                use_keyword=True
            )
            
            # Results may be empty if no matches, that's ok
            assert isinstance(results, list)
            assert all(isinstance(r, HybridSearchResult) for r in results)
            # Keyword-only should have zero vector scores
            assert all(r.vector_score == 0.0 for r in results)
    
    @pytest.mark.asyncio
    async def test_search_vector_only(self, mock_openai_client, sample_documents):
        """Test vector-only search."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = True
            
            # Mock vector search results
            mock_search_result = SearchResult(
                chunk_id="chunk_1",
                document_id="doc_1",
                text="Machine learning is a subset of AI",
                score=0.85,
                filename="ml_intro.pdf",
                metadata={}
            )
            mock_vector_db.search = AsyncMock(return_value=[mock_search_result])
            
            results = await hybrid_search_service.search(
                query="machine learning",
                documents=sample_documents,
                openai_client=mock_openai_client,
                top_k=5,
                use_vector=True,
                use_keyword=False
            )
            
            assert len(results) > 0
            # Vector-only should have zero keyword scores
            assert all(r.keyword_score == 0.0 for r in results)
    
    @pytest.mark.asyncio
    async def test_search_hybrid(self, mock_openai_client, sample_documents):
        """Test hybrid search combining both methods."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = True
            
            # Mock vector search results
            mock_search_result = SearchResult(
                chunk_id="chunk_1",
                document_id="doc_1",
                text="Machine learning is a subset of AI",
                score=0.85,
                filename="ml_intro.pdf",
                metadata={}
            )
            mock_vector_db.search = AsyncMock(return_value=[mock_search_result])
            
            results = await hybrid_search_service.search(
                query="machine learning",
                documents=sample_documents,
                openai_client=mock_openai_client,
                top_k=5,
                use_vector=True,
                use_keyword=True
            )
            
            assert len(results) > 0
            # Hybrid should have both scores
            for result in results:
                # At least one score should be non-zero
                assert result.vector_score > 0 or result.keyword_score > 0
                # Combined score should be weighted average
                assert result.combined_score >= 0
    
    @pytest.mark.asyncio
    async def test_search_filters_by_min_score(self, mock_openai_client, sample_documents):
        """Test that results below min_score are filtered."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="machine learning",
                documents=sample_documents,
                openai_client=mock_openai_client,
                top_k=10,
                min_score=0.8,  # High threshold
                use_vector=False,
                use_keyword=True
            )
            
            # All results should meet threshold
            assert all(r.combined_score >= 0.8 for r in results)
    
    @pytest.mark.asyncio
    async def test_search_respects_top_k(self, mock_openai_client, sample_documents):
        """Test that search returns at most top_k results."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="learning",
                documents=sample_documents * 5,  # 15 documents
                openai_client=mock_openai_client,
                top_k=3,
                use_vector=False,
                use_keyword=True
            )
            
            assert len(results) <= 3
    
    @pytest.mark.asyncio
    async def test_search_with_fallback_success(self, mock_openai_client, sample_documents):
        """Test successful hybrid search."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = True
            mock_vector_db.search = AsyncMock(return_value=[])
            
            results = await hybrid_search_service.search_with_fallback(
                query="machine learning",
                documents=sample_documents,
                openai_client=mock_openai_client,
                top_k=5
            )
            
            # Should return results (even if just from keyword search)
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_search_empty_documents(self, mock_openai_client):
        """Test search with empty documents."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="test query",
                documents=[],
                openai_client=mock_openai_client,
                top_k=5,
                use_vector=False,
                use_keyword=True
            )
            
            assert results == []
    
    @pytest.mark.asyncio
    async def test_search_combines_scores_correctly(self, mock_openai_client, sample_documents):
        """Test that combined scores are calculated correctly."""
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector_db:
            mock_vector_db.pinecone_initialized = True
            
            # Mock vector result with known score
            mock_search_result = SearchResult(
                chunk_id="chunk_1",
                document_id="doc_1",
                text="Machine learning algorithms",
                score=0.9,  # High vector score
                filename="test.pdf",
                metadata={}
            )
            mock_vector_db.search = AsyncMock(return_value=[mock_search_result])
            
            results = await hybrid_search_service.search(
                query="machine learning algorithms",
                documents=sample_documents,
                openai_client=mock_openai_client,
                top_k=5,
                use_vector=True,
                use_keyword=True
            )
            
            # Find the result
            result = next((r for r in results if r.chunk_id == "chunk_1"), None)
            assert result is not None
            
            # Combined score should be between vector and keyword scores
            assert result.combined_score >= 0
            assert result.combined_score <= 1.0
            
            # Should be weighted average
            expected = (
                hybrid_search_service.vector_weight * result.vector_score +
                hybrid_search_service.keyword_weight * result.keyword_score
            )
            assert abs(result.combined_score - expected) < 0.01
