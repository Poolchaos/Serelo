# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Edge case tests for Vector DB Service (Phase 7)."""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import asyncio
import numpy as np

from app.services.vector_db_service import vector_db_service, VectorMetadata


class TestVectorDBEdgeCases:
    """Edge case tests for VectorDBService."""
    
    @pytest.mark.asyncio
    async def test_chunk_text_very_large_document(self):
        """Test chunking extremely large documents (>10MB)."""
        # 10MB+ of text
        large_text = "This is a test sentence. " * 500000  # ~12MB
        
        chunks = await vector_db_service.chunk_text(
            text=large_text,
            chunk_size=500,
            overlap=50
        )
        
        assert len(chunks) > 1000
        assert all(isinstance(chunk, str) for chunk in chunks)
        # Verify no chunk is too large
        assert all(len(chunk) < 3000 for chunk in chunks)
    
    @pytest.mark.asyncio
    async def test_chunk_text_unicode_emoji(self):
        """Test chunking text with unicode and emoji."""
        text = """
        This is a test with emoji 😀 🎉 🚀 and unicode characters.
        日本語のテキスト (Japanese text)
        العربية (Arabic text)
        Ελληνικά (Greek text)
        עברית (Hebrew - RTL text)
        """
        
        chunks = await vector_db_service.chunk_text(text)
        
        assert len(chunks) >= 1
        # Verify emoji preserved
        assert any('😀' in chunk or '🎉' in chunk or '🚀' in chunk for chunk in chunks)
    
    @pytest.mark.asyncio
    async def test_chunk_text_special_characters(self):
        """Test chunking with special characters and formatting."""
        text = """
        Code: `function test() { return true; }`
        Math: ∑(x²) = ∫f(x)dx
        Symbols: © ® ™ € £ ¥
        Arrows: → ← ↑ ↓ ⇒ ⇐
        """
        
        chunks = await vector_db_service.chunk_text(text)
        
        assert len(chunks) >= 1
        assert all(isinstance(chunk, str) for chunk in chunks)
    
    @pytest.mark.asyncio
    async def test_chunk_text_empty_input(self):
        """Test chunking empty or whitespace-only text."""
        chunks = await vector_db_service.chunk_text("")
        assert len(chunks) == 0
        
        chunks = await vector_db_service.chunk_text("   \n\n\t  ")
        assert len(chunks) == 0 or (len(chunks) == 1 and chunks[0].strip() == "")
    
    @pytest.mark.asyncio
    async def test_chunk_text_single_long_word(self):
        """Test chunking text with extremely long words (no spaces)."""
        # 5000 character word
        long_word = "a" * 5000
        text = f"Start. {long_word} End."
        
        chunks = await vector_db_service.chunk_text(
            text=text,
            chunk_size=500,
            overlap=50
        )
        
        # Should still create chunks even with long words
        assert len(chunks) >= 1
    
    @pytest.mark.asyncio
    async def test_embed_text_empty_string(self):
        """Test embedding generation for empty string."""
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.0] * 1536)]
        ))
        
        embedding = await vector_db_service.embed_text("", mock_openai)
        
        # Should still return embedding even for empty string
        assert embedding is not None
        assert len(embedding) == 1536
    
    @pytest.mark.asyncio
    async def test_embed_text_very_long_text(self):
        """Test embedding generation for text exceeding token limits."""
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.1] * 1536)]
        ))
        
        # Text longer than typical token limit
        long_text = "word " * 10000  # ~10k words
        
        embedding = await vector_db_service.embed_text(long_text, mock_openai)
        
        # Should truncate and still work
        assert embedding is not None
        assert len(embedding) == 1536
    
    @pytest.mark.asyncio
    async def test_search_with_null_metadata(self):
        """Test search when documents have null/missing metadata."""
        # Mock index already initialized
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        
        # Mock search results with missing metadata
        vector_db_service.index.query.return_value = {
            'matches': [
                {'id': 'chunk_1', 'score': 0.95, 'metadata': None},
                {'id': 'chunk_2', 'score': 0.85, 'metadata': {}},
                {'id': 'chunk_3', 'score': 0.75, 'metadata': {'text': 'test'}}
            ]
        }
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.5] * 1536)]
        ))
        
        results = await vector_db_service.search(
            query_text="test query",
            openai_client=mock_openai,
            top_k=10
        )
        
        # Should handle null metadata gracefully
        assert len(results) == 3
    
    @pytest.mark.asyncio
    async def test_concurrent_upsert_operations(self):
        """Test multiple simultaneous upsert operations."""
        # Mock Pinecone
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        vector_db_service.index.upsert = Mock()
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.1] * 1536)]
        ))
        
        # Run 10 concurrent upserts
        tasks = []
        for i in range(10):
            task = vector_db_service.upsert_document(
                document_id=f"doc_{i}",
                text=f"Document {i} content",
                metadata={"index": i},
                openai_client=mock_openai
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All should complete without errors
        assert all(not isinstance(r, Exception) for r in results)
    
    @pytest.mark.asyncio
    async def test_concurrent_search_operations(self):
        """Test multiple simultaneous search operations."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        vector_db_service.index.query.return_value = {'matches': []}
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.5] * 1536)]
        ))
        
        # Run 20 concurrent searches
        tasks = [
            vector_db_service.search(
                query_text=f"query {i}",
                openai_client=mock_openai,
                top_k=5
            )
            for i in range(20)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All should complete
        assert len(results) == 20
        assert all(not isinstance(r, Exception) for r in results)
    
    @pytest.mark.asyncio
    async def test_search_with_extreme_score_threshold(self):
        """Test search with min_score thresholds at extremes."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        
        # Mock results with varying scores
        vector_db_service.index.query.return_value = {
            'matches': [
                {'id': 'c1', 'score': 0.99, 'metadata': {'text': 'perfect'}},
                {'id': 'c2', 'score': 0.50, 'metadata': {'text': 'medium'}},
                {'id': 'c3', 'score': 0.01, 'metadata': {'text': 'poor'}},
            ]
        }
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.5] * 1536)]
        ))
        
        # Test with very high threshold (0.98)
        results = await vector_db_service.search(
            query_text="test",
            openai_client=mock_openai,
            min_score=0.98
        )
        assert len(results) == 1
        
        # Test with very low threshold (0.0)
        results = await vector_db_service.search(
            query_text="test",
            openai_client=mock_openai,
            min_score=0.0
        )
        assert len(results) == 3
        
        # Test with threshold of 1.0 (impossible)
        results = await vector_db_service.search(
            query_text="test",
            openai_client=mock_openai,
            min_score=1.0
        )
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_upsert_with_1000_chunks(self):
        """Test upserting document that generates 1000+ chunks."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        vector_db_service.index.upsert = Mock()
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        
        # Create mock embeddings for each call
        def create_embedding_response(*args, **kwargs):
            return Mock(data=[Mock(embedding=[0.1] * 1536)])
        
        mock_openai.embeddings.create = Mock(side_effect=create_embedding_response)
        
        # Very large document
        huge_text = "Sentence with content. " * 50000  # ~1000+ chunks
        
        result = await vector_db_service.upsert_document(
            document_id="huge_doc",
            text=huge_text,
            metadata={"type": "huge"},
            openai_client=mock_openai,
            chunk_size=500,
            overlap=50
        )
        
        # Should complete successfully
        assert result is True
        # Should have called upsert multiple times (batching)
        assert vector_db_service.index.upsert.call_count > 10
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_document(self):
        """Test deleting a document that doesn't exist."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        vector_db_service.index.delete = Mock()
        
        # Should not raise error
        result = await vector_db_service.delete_document("nonexistent_doc_id")
        
        assert result is True
        vector_db_service.index.delete.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_network_timeout_handling(self):
        """Test handling of network timeouts."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = Mock()
        
        # Mock timeout error
        import socket
        vector_db_service.index.query.side_effect = socket.timeout("Connection timeout")
        
        mock_openai = Mock()
        mock_openai.embeddings = Mock()
        mock_openai.embeddings.create = Mock(return_value=Mock(
            data=[Mock(embedding=[0.5] * 1536)]
        ))
        
        with pytest.raises(Exception):
            await vector_db_service.search(
                query_text="test",
                openai_client=mock_openai
            )
    
    @pytest.mark.asyncio
    async def test_stats_when_not_initialized(self):
        """Test getting stats when Pinecone not initialized."""
        vector_db_service.pinecone_initialized = False
        vector_db_service.index = None
        
        stats = await vector_db_service.get_stats()
        
        # Should return empty/default stats
        assert stats is not None
        assert stats.get("error") or stats.get("total_vectors") == 0
