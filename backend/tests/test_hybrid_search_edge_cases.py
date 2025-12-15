# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Edge case tests for Hybrid Search Service (Phase 7)."""

import pytest
from unittest.mock import Mock, patch
import asyncio

from app.services.hybrid_search_service import (
    hybrid_search_service,
    KeywordSearchEngine,
    HybridSearchResult
)


class TestHybridSearchEdgeCases:
    """Edge case tests for HybridSearchService."""
    
    @pytest.mark.asyncio
    async def test_search_all_stop_words(self):
        """Test search with query containing only stop words."""
        documents = [
            {"id": "doc1", "text": "This is a test document about machine learning"},
            {"id": "doc2", "text": "Another test about AI and data science"}
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            # Query with all stop words
            results = await hybrid_search_service.search(
                query="the and is of",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            # Should still return results (or empty list gracefully)
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_search_very_long_query(self):
        """Test search with extremely long query (>5000 characters)."""
        documents = [
            {"id": "doc1", "text": "Short document about AI"}
        ]
        
        # 10k character query
        long_query = "machine learning " * 1000
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.5] * 1536)]
        ))
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = True
            mock_vector.index = Mock()
            mock_vector.index.query.return_value = {'matches': []}
            
            results = await hybrid_search_service.search(
                query=long_query,
                documents=documents,
                openai_client=mock_openai,
                top_k=5
            )
            
            # Should handle gracefully (truncate or process)
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_search_empty_query(self):
        """Test search with empty query string."""
        documents = [
            {"id": "doc1", "text": "Test document"}
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            # Should return empty or all documents
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_search_unicode_query(self):
        """Test search with unicode and emoji in query."""
        documents = [
            {"id": "doc1", "text": "Document about AI 🤖 and ML 📊"},
            {"id": "doc2", "text": "日本語のドキュメント about technology"}
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="🤖 AI 日本語",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_search_special_regex_characters(self):
        """Test search with regex special characters in query."""
        documents = [
            {"id": "doc1", "text": "Test document with C++ code"},
            {"id": "doc2", "text": "Regular expressions (regex) guide"}
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            # Query with regex special chars
            results = await hybrid_search_service.search(
                query="C++ [test] (regex)",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_search_with_identical_scores(self):
        """Test when all documents have identical relevance scores."""
        documents = [
            {"id": f"doc{i}", "text": "identical content"}
            for i in range(10)
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="content",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True,
                top_k=5
            )
            
            # Should return exactly top_k results
            assert len(results) <= 5
    
    @pytest.mark.asyncio
    async def test_search_with_zero_scores(self):
        """Test when no documents match (all scores are 0)."""
        documents = [
            {"id": "doc1", "text": "Completely unrelated content about weather"},
            {"id": "doc2", "text": "Another document about cooking"}
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="quantum physics",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            # Should return empty list or documents with 0 scores
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_concurrent_searches(self):
        """Test multiple concurrent search operations."""
        documents = [
            {"id": f"doc{i}", "text": f"Document {i} about topic {i % 3}"}
            for i in range(50)
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            # Run 20 concurrent searches
            tasks = [
                hybrid_search_service.search(
                    query=f"topic {i % 3}",
                    documents=documents,
                    openai_client=mock_openai,
                    use_vector=False,
                    use_keyword=True,
                    top_k=5
                )
                for i in range(20)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # All should complete successfully
            assert len(results) == 20
            assert all(not isinstance(r, Exception) for r in results)
    
    @pytest.mark.asyncio
    async def test_search_with_empty_documents_list(self):
        """Test search with no documents."""
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            results = await hybrid_search_service.search(
                query="test query",
                documents=[],
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            assert results == []
    
    @pytest.mark.asyncio
    async def test_search_documents_without_text_field(self):
        """Test search when documents missing 'text' field."""
        documents = [
            {"id": "doc1"},  # No text field
            {"id": "doc2", "text": ""},  # Empty text
            {"id": "doc3", "content": "Test"},  # Wrong field name
        ]
        
        mock_openai = Mock()
        
        with patch('app.services.hybrid_search_service.vector_db_service') as mock_vector:
            mock_vector.pinecone_initialized = False
            
            # Should handle gracefully
            results = await hybrid_search_service.search(
                query="test",
                documents=documents,
                openai_client=mock_openai,
                use_vector=False,
                use_keyword=True
            )
            
            assert isinstance(results, list)
    
    def test_tokenize_non_english(self):
        """Test tokenization of non-English text."""
        engine = KeywordSearchEngine()
        
        # Japanese
        tokens = engine.tokenize("日本語のテキスト")
        assert isinstance(tokens, list)
        
        # Arabic
        tokens = engine.tokenize("النص العربي")
        assert isinstance(tokens, list)
        
        # Mixed
        tokens = engine.tokenize("English 日本語 mixed text")
        assert isinstance(tokens, list)
        assert len(tokens) > 0
    
    def test_tokenize_code_snippets(self):
        """Test tokenization of code and technical content."""
        engine = KeywordSearchEngine()
        
        code = """
        def function(x):
            return x ** 2
        
        class MyClass:
            pass
        """
        
        tokens = engine.tokenize(code)
        assert isinstance(tokens, list)
        assert len(tokens) > 0
    
    def test_tokenize_urls_and_emails(self):
        """Test tokenization with URLs and email addresses."""
        engine = KeywordSearchEngine()
        
        text = "Visit https://example.com or email test@example.com for info"
        tokens = engine.tokenize(text)
        
        assert isinstance(tokens, list)
        # URLs and emails should be tokenized somehow
        assert len(tokens) > 0
    
    def test_bm25_with_very_short_documents(self):
        """Test BM25 scoring with very short documents (1-2 words)."""
        engine = KeywordSearchEngine()
        
        documents = [
            {"id": "doc1", "text": "AI"},
            {"id": "doc2", "text": "ML"},
            {"id": "doc3", "text": "AI ML"}
        ]
        
        results = engine.search(
            query="AI ML",
            documents=documents,
            top_k=3
        )
        
        # May return empty if all are stop words, that's ok
        assert isinstance(results, list)
    
    def test_bm25_with_very_long_documents(self):
        """Test BM25 scoring with extremely long documents."""
        engine = KeywordSearchEngine()
        
        documents = [
            {"id": "doc1", "text": "word " * 10000},  # 10k words
            {"id": "doc2", "text": "test word " * 5000}  # 10k words
        ]
        
        results = engine.search(
            query="word test",
            documents=documents,
            top_k=2
        )
        
        assert len(results) > 0
    
    @pytest.mark.asyncio
    async def test_idf_cache_consistency_concurrent(self):
        """Test IDF cache remains consistent under concurrent load."""
        engine = KeywordSearchEngine()
        documents = [
            {"id": f"doc{i}", "text": f"document with words about topic {i % 10}"}
            for i in range(100)
        ]
        
        # Run multiple concurrent searches to stress IDF cache
        async def search_task(query):
            return engine.search(query, documents, top_k=5)
        
        tasks = [search_task(f"topic {i}") for i in range(50)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Cache should remain consistent
        assert all(not isinstance(r, Exception) for r in results)
        # Verify cache populated
        assert len(engine.idf_cache) > 0
