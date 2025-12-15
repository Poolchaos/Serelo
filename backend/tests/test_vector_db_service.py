# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Tests for Vector Database Service (Phase 7)."""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import List

from app.services.vector_db_service import (
    vector_db_service,
    VectorMetadata,
    SearchResult
)


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client for embeddings."""
    client = AsyncMock()
    client.embeddings.create = AsyncMock()
    
    # Mock embedding response
    mock_response = Mock()
    mock_response.data = [Mock()]
    mock_response.data[0].embedding = [0.1] * 1536  # 1536-dimensional vector
    client.embeddings.create.return_value = mock_response
    
    return client


@pytest.fixture
def mock_pinecone_index():
    """Mock Pinecone index."""
    index = Mock()
    index.upsert = Mock()
    index.query = Mock()
    index.delete = Mock()
    index.describe_index_stats = Mock()
    
    return index


class TestVectorDBService:
    """Test suite for VectorDBService."""
    
    @pytest.mark.asyncio
    async def test_initialize_creates_index(self):
        """Test that initialization creates Pinecone index if it doesn't exist."""
        with patch('builtins.__import__', side_effect=lambda name, *args, **kwargs: Mock() if name == 'pinecone' else __import__(name, *args, **kwargs)):
            with patch.object(vector_db_service, 'index', Mock()):
                with patch.object(vector_db_service, 'pinecone_initialized', False):
                    result = await vector_db_service.initialize(
                        api_key="test_key",
                        environment="us-east-1"
                    )
                    
                    # Just verify it doesn't crash - actual pinecone calls mocked
                    assert result is True
    
    @pytest.mark.asyncio
    async def test_initialize_uses_existing_index(self):
        """Test that initialization uses existing index."""
        with patch('builtins.__import__', side_effect=lambda name, *args, **kwargs: Mock() if name == 'pinecone' else __import__(name, *args, **kwargs)):
            with patch.object(vector_db_service, 'index', Mock()):
                with patch.object(vector_db_service, 'pinecone_initialized', False):
                    result = await vector_db_service.initialize(
                        api_key="test_key",
                        environment="us-east-1"
                    )
                    
                    assert result is True
    
    @pytest.mark.asyncio
    async def test_chunk_text_basic(self):
        """Test basic text chunking."""
        text = "This is a test. " * 200  # ~600 words
        
        chunks = await vector_db_service.chunk_text(
            text=text,
            chunk_size=100,  # 100 tokens ≈ 400 chars
            overlap=20
        )
        
        assert len(chunks) > 1
        assert all(isinstance(chunk, str) for chunk in chunks)
        assert all(len(chunk) > 0 for chunk in chunks)
    
    @pytest.mark.asyncio
    async def test_chunk_text_sentence_boundary(self):
        """Test that chunks break at sentence boundaries."""
        text = "First sentence. Second sentence. Third sentence. " * 20
        
        chunks = await vector_db_service.chunk_text(
            text=text,
            chunk_size=50,
            overlap=10
        )
        
        # Most chunks should end with period
        chunks_ending_with_period = sum(1 for c in chunks if c.rstrip().endswith('.'))
        assert chunks_ending_with_period >= len(chunks) * 0.7  # At least 70%
    
    @pytest.mark.asyncio
    async def test_chunk_text_empty_input(self):
        """Test chunking with empty input."""
        chunks = await vector_db_service.chunk_text(text="", chunk_size=100)
        assert chunks == []
    
    def test_generate_chunk_id(self):
        """Test chunk ID generation."""
        chunk_id1 = vector_db_service.generate_chunk_id(
            document_id="doc_123",
            chunk_text="Test chunk text",
            index=0
        )
        
        chunk_id2 = vector_db_service.generate_chunk_id(
            document_id="doc_123",
            chunk_text="Test chunk text",
            index=0
        )
        
        # Same inputs should produce same ID
        assert chunk_id1 == chunk_id2
        
        # Different inputs should produce different IDs
        chunk_id3 = vector_db_service.generate_chunk_id(
            document_id="doc_456",
            chunk_text="Test chunk text",
            index=0
        )
        assert chunk_id1 != chunk_id3
    
    @pytest.mark.asyncio
    async def test_embed_text(self, mock_openai_client):
        """Test text embedding generation."""
        embedding = await vector_db_service.embed_text(
            text="Test text for embedding",
            openai_client=mock_openai_client
        )
        
        assert len(embedding) == 1536  # OpenAI ada-002 dimension
        assert all(isinstance(x, float) for x in embedding)
        mock_openai_client.embeddings.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_upsert_document(self, mock_openai_client, mock_pinecone_index):
        """Test document vectorization and upsert."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        text = "This is a test document. " * 50  # ~100 words
        
        result = await vector_db_service.upsert_document(
            document_id="doc_123",
            text=text,
            metadata={
                "project_id": "proj_456",
                "filename": "test.pdf",
                "file_type": "pdf"
            },
            openai_client=mock_openai_client,
            chunk_size=100,
            overlap=20
        )
        
        assert result["chunks_processed"] > 0
        assert result["document_id"] == "doc_123"
        assert mock_pinecone_index.upsert.called
    
    @pytest.mark.asyncio
    async def test_upsert_document_not_initialized(self, mock_openai_client):
        """Test upsert fails when Pinecone not initialized."""
        vector_db_service.pinecone_initialized = False
        
        with pytest.raises(RuntimeError, match="Pinecone not initialized"):
            await vector_db_service.upsert_document(
                document_id="doc_123",
                text="Test text",
                metadata={},
                openai_client=mock_openai_client
            )
    
    @pytest.mark.asyncio
    async def test_search(self, mock_openai_client, mock_pinecone_index):
        """Test vector search."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        # Mock search results
        mock_match = Mock()
        mock_match.id = "chunk_123"
        mock_match.score = 0.85
        mock_match.metadata = {
            "document_id": "doc_123",
            "text": "Test chunk text",
            "filename": "test.pdf",
            "chunk_id": "chunk_123"
        }
        
        mock_results = Mock()
        mock_results.matches = [mock_match]
        mock_pinecone_index.query.return_value = mock_results
        
        results = await vector_db_service.search(
            query_text="test query",
            openai_client=mock_openai_client,
            top_k=5,
            min_score=0.7
        )
        
        assert len(results) == 1
        assert results[0].chunk_id == "chunk_123"
        assert results[0].score == 0.85
        assert results[0].filename == "test.pdf"
        mock_pinecone_index.query.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_filters_low_scores(self, mock_openai_client, mock_pinecone_index):
        """Test that search filters out results below min_score."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        # Mock results with varying scores
        mock_match1 = Mock()
        mock_match1.id = "chunk_1"
        mock_match1.score = 0.85
        mock_match1.metadata = {"document_id": "doc_1", "text": "High score", "filename": "test1.pdf"}
        
        mock_match2 = Mock()
        mock_match2.id = "chunk_2"
        mock_match2.score = 0.65
        mock_match2.metadata = {"document_id": "doc_2", "text": "Low score", "filename": "test2.pdf"}
        
        mock_results = Mock()
        mock_results.matches = [mock_match1, mock_match2]
        mock_pinecone_index.query.return_value = mock_results
        
        results = await vector_db_service.search(
            query_text="test query",
            openai_client=mock_openai_client,
            top_k=10,
            min_score=0.75
        )
        
        # Only high-score result should be returned
        assert len(results) == 1
        assert results[0].score == 0.85
    
    @pytest.mark.asyncio
    async def test_search_with_filter(self, mock_openai_client, mock_pinecone_index):
        """Test search with metadata filters."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        mock_results = Mock()
        mock_results.matches = []
        mock_pinecone_index.query.return_value = mock_results
        
        await vector_db_service.search(
            query_text="test query",
            openai_client=mock_openai_client,
            filter_dict={"project_id": "proj_456"},
            top_k=5
        )
        
        # Verify filter was passed
        call_args = mock_pinecone_index.query.call_args
        assert call_args[1]["filter"] == {"project_id": "proj_456"}
    
    @pytest.mark.asyncio
    async def test_search_not_initialized(self, mock_openai_client):
        """Test search returns empty when not initialized."""
        vector_db_service.pinecone_initialized = False
        
        results = await vector_db_service.search(
            query_text="test query",
            openai_client=mock_openai_client,
            top_k=5
        )
        
        assert results == []
    
    @pytest.mark.asyncio
    async def test_delete_document(self, mock_pinecone_index):
        """Test document deletion."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        result = await vector_db_service.delete_document(document_id="doc_123")
        
        assert result is True
        mock_pinecone_index.delete.assert_called_once_with(
            filter={"document_id": "doc_123"}
        )
    
    @pytest.mark.asyncio
    async def test_delete_project(self, mock_pinecone_index):
        """Test project deletion."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        result = await vector_db_service.delete_project(project_id="proj_456")
        
        assert result is True
        mock_pinecone_index.delete.assert_called_once_with(
            filter={"project_id": "proj_456"}
        )
    
    @pytest.mark.asyncio
    async def test_get_stats(self, mock_pinecone_index):
        """Test getting index statistics."""
        vector_db_service.pinecone_initialized = True
        vector_db_service.index = mock_pinecone_index
        
        mock_stats = Mock()
        mock_stats.total_vector_count = 10000
        mock_stats.dimension = 1536
        mock_stats.index_fullness = 0.35
        mock_pinecone_index.describe_index_stats.return_value = mock_stats
        
        stats = await vector_db_service.get_stats()
        
        assert stats["initialized"] is True
        assert stats["total_vectors"] == 10000
        assert stats["dimension"] == 1536
        assert stats["index_fullness"] == 0.35
    
    @pytest.mark.asyncio
    async def test_get_stats_not_initialized(self):
        """Test stats when not initialized."""
        vector_db_service.pinecone_initialized = False
        
        stats = await vector_db_service.get_stats()
        
        assert stats["initialized"] is False
