# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Tests for Semantic Cache Service (Phase 7)."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
import json
from datetime import datetime

from app.services.semantic_cache_service import (
    semantic_cache_service,
    CachedResponse
)


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    redis_client = Mock()
    redis_client.ping = Mock()
    redis_client.get = Mock()
    redis_client.setex = Mock()
    redis_client.smembers = Mock(return_value=set())
    redis_client.sadd = Mock()
    redis_client.expire = Mock()
    redis_client.srem = Mock()
    redis_client.delete = Mock()
    redis_client.keys = Mock(return_value=[])
    
    return redis_client


@pytest.fixture
def sample_embedding():
    """Sample embedding vector."""
    return [0.1] * 1536  # 1536-dimensional vector


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client."""
    return AsyncMock()


class TestSemanticCacheService:
    """Test suite for SemanticCacheService."""
    
    def test_initialize_success(self, mock_redis):
        """Test successful Redis initialization."""
        with patch('app.services.semantic_cache_service.redis.from_url', return_value=mock_redis):
            result = semantic_cache_service.initialize(
                redis_url="redis://localhost:6379",
                ttl_hours=168
            )
            
            assert result is True
            assert semantic_cache_service.redis_client is not None
            assert semantic_cache_service.ttl_hours == 168
            mock_redis.ping.assert_called_once()
    
    def test_initialize_connection_failure(self):
        """Test initialization with connection failure."""
        with patch('app.services.semantic_cache_service.redis.from_url', side_effect=Exception("Connection failed")):
            result = semantic_cache_service.initialize(
                redis_url="redis://invalid:6379"
            )
            
            assert result is False
    
    def test_generate_cache_key(self):
        """Test cache key generation."""
        key1 = semantic_cache_service.generate_cache_key(
            query="test query",
            context_hash="abc123"
        )
        
        # Should be consistent
        key2 = semantic_cache_service.generate_cache_key(
            query="test query",
            context_hash="abc123"
        )
        
        assert key1 == key2
        assert key1.startswith("semantic_cache:")
        
        # Different inputs should produce different keys
        key3 = semantic_cache_service.generate_cache_key(
            query="different query",
            context_hash="abc123"
        )
        
        assert key1 != key3
    
    def test_generate_context_hash(self):
        """Test context hash generation."""
        hash1 = semantic_cache_service.generate_context_hash(
            source_ids=["doc1", "doc2"],
            topic="AI Research"
        )
        
        # Should be consistent
        hash2 = semantic_cache_service.generate_context_hash(
            source_ids=["doc1", "doc2"],
            topic="AI Research"
        )
        
        assert hash1 == hash2
        
        # Should sort source IDs (order shouldn't matter)
        hash3 = semantic_cache_service.generate_context_hash(
            source_ids=["doc2", "doc1"],  # Reversed
            topic="AI Research"
        )
        
        assert hash1 == hash3
        
        # Different topic should produce different hash
        hash4 = semantic_cache_service.generate_context_hash(
            source_ids=["doc1", "doc2"],
            topic="Different Topic"
        )
        
        assert hash1 != hash4
    
    def test_cosine_similarity_identical_vectors(self):
        """Test cosine similarity with identical vectors."""
        vec = [1.0, 2.0, 3.0]
        similarity = semantic_cache_service.cosine_similarity(vec, vec)
        
        assert abs(similarity - 1.0) < 0.001  # Should be 1.0
    
    def test_cosine_similarity_orthogonal_vectors(self):
        """Test cosine similarity with orthogonal vectors."""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [0.0, 1.0, 0.0]
        similarity = semantic_cache_service.cosine_similarity(vec1, vec2)
        
        assert abs(similarity) < 0.001  # Should be 0.0
    
    def test_cosine_similarity_opposite_vectors(self):
        """Test cosine similarity with opposite vectors."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [-1.0, -2.0, -3.0]
        similarity = semantic_cache_service.cosine_similarity(vec1, vec2)
        
        assert abs(similarity - (-1.0)) < 0.001  # Should be -1.0
    
    def test_cosine_similarity_zero_vector(self):
        """Test cosine similarity with zero vector."""
        vec1 = [1.0, 2.0, 3.0]
        vec2 = [0.0, 0.0, 0.0]
        similarity = semantic_cache_service.cosine_similarity(vec1, vec2)
        
        assert similarity == 0.0  # Should handle division by zero
    
    @pytest.mark.asyncio
    async def test_get_similar_cached_response_cache_hit(
        self,
        mock_redis,
        sample_embedding,
        mock_openai_client
    ):
        """Test cache hit with similar query."""
        semantic_cache_service.redis_client = mock_redis
        
        # Mock cached data with very similar embedding
        cached_data = {
            "query": "What is machine learning?",
            "response": "Machine learning is...",
            "embedding": sample_embedding,
            "metadata": {},
            "created_at": datetime.utcnow().isoformat(),
            "access_count": 5,
            "last_accessed": datetime.utcnow().isoformat()
        }
        
        cache_key = "semantic_cache:test123"
        mock_redis.smembers.return_value = {cache_key}
        mock_redis.get.return_value = json.dumps(cached_data)
        
        result = await semantic_cache_service.get_similar_cached_response(
            query="What is machine learning?",
            query_embedding=sample_embedding,  # Identical embedding
            context_hash="test_hash",
            openai_client=mock_openai_client
        )
        
        assert result is not None
        assert result["response"] == "Machine learning is..."
        assert result["similarity"] >= 0.92  # Above threshold
    
    @pytest.mark.asyncio
    async def test_get_similar_cached_response_cache_miss(
        self,
        mock_redis,
        sample_embedding,
        mock_openai_client
    ):
        """Test cache miss with dissimilar query."""
        semantic_cache_service.redis_client = mock_redis
        
        # Mock cached data with very different embedding
        cached_data = {
            "query": "What is deep learning?",
            "response": "Deep learning is...",
            "embedding": [-0.5] * 1536,  # Very different
            "metadata": {},
            "created_at": datetime.utcnow().isoformat(),
            "access_count": 5,
            "last_accessed": datetime.utcnow().isoformat()
        }
        
        cache_key = "semantic_cache:test123"
        mock_redis.smembers.return_value = {cache_key}
        mock_redis.get.return_value = json.dumps(cached_data)
        
        result = await semantic_cache_service.get_similar_cached_response(
            query="What is quantum computing?",
            query_embedding=sample_embedding,
            context_hash="test_hash",
            openai_client=mock_openai_client
        )
        
        # Should miss cache due to low similarity
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_similar_cached_response_no_cache_entries(
        self,
        mock_redis,
        sample_embedding,
        mock_openai_client
    ):
        """Test when no cache entries exist."""
        semantic_cache_service.redis_client = mock_redis
        mock_redis.smembers.return_value = set()  # Empty set
        
        result = await semantic_cache_service.get_similar_cached_response(
            query="test query",
            query_embedding=sample_embedding,
            context_hash="test_hash",
            openai_client=mock_openai_client
        )
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_similar_cached_response_updates_access_count(
        self,
        mock_redis,
        sample_embedding,
        mock_openai_client
    ):
        """Test that cache hit updates access count."""
        semantic_cache_service.redis_client = mock_redis
        
        cached_data = {
            "query": "test query",
            "response": "test response",
            "embedding": sample_embedding,
            "metadata": {},
            "created_at": datetime.utcnow().isoformat(),
            "access_count": 5,
            "last_accessed": datetime.utcnow().isoformat()
        }
        
        cache_key = "semantic_cache:test123"
        mock_redis.smembers.return_value = {cache_key}
        mock_redis.get.return_value = json.dumps(cached_data)
        
        result = await semantic_cache_service.get_similar_cached_response(
            query="test query",
            query_embedding=sample_embedding,
            context_hash="test_hash",
            openai_client=mock_openai_client
        )
        
        assert result is not None
        assert result["access_count"] == 6  # Incremented
        mock_redis.setex.assert_called_once()  # Updated in cache
    
    @pytest.mark.asyncio
    async def test_cache_response(self, mock_redis, sample_embedding):
        """Test caching a response."""
        semantic_cache_service.redis_client = mock_redis
        
        result = await semantic_cache_service.cache_response(
            query="test query",
            query_embedding=sample_embedding,
            response="test response",
            context_hash="test_hash",
            metadata={"model": "gpt-4"}
        )
        
        assert result is True
        mock_redis.setex.assert_called_once()
        mock_redis.sadd.assert_called_once()  # Added to index
        mock_redis.expire.assert_called_once()  # Set index TTL
    
    @pytest.mark.asyncio
    async def test_cache_response_not_initialized(self, sample_embedding):
        """Test caching when Redis not initialized."""
        semantic_cache_service.redis_client = None
        
        result = await semantic_cache_service.cache_response(
            query="test query",
            query_embedding=sample_embedding,
            response="test response",
            context_hash="test_hash"
        )
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_invalidate_context(self, mock_redis):
        """Test invalidating all cached responses for a context."""
        semantic_cache_service.redis_client = mock_redis
        
        cache_keys = {"cache_key_1", "cache_key_2", "cache_key_3"}
        mock_redis.smembers.return_value = cache_keys
        
        result = await semantic_cache_service.invalidate_context(
            context_hash="test_hash"
        )
        
        assert result is True
        mock_redis.delete.assert_called()  # Called twice (keys + index)
    
    @pytest.mark.asyncio
    async def test_invalidate_context_empty(self, mock_redis):
        """Test invalidating when no cache entries."""
        semantic_cache_service.redis_client = mock_redis
        mock_redis.smembers.return_value = set()
        
        result = await semantic_cache_service.invalidate_context(
            context_hash="test_hash"
        )
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_get_stats(self, mock_redis):
        """Test getting cache statistics."""
        semantic_cache_service.redis_client = mock_redis
        
        # Mock cache data
        cached_data = {
            "query": "test",
            "response": "response",
            "embedding": [0.1] * 1536,
            "metadata": {},
            "created_at": datetime.utcnow().isoformat(),
            "access_count": 10,
            "last_accessed": datetime.utcnow().isoformat()
        }
        
        mock_redis.keys.side_effect = [
            ["cache_key_1", "cache_key_2"],  # Cache keys
            ["index_key_1"]  # Index keys
        ]
        mock_redis.get.return_value = json.dumps(cached_data)
        
        stats = await semantic_cache_service.get_stats()
        
        assert stats["enabled"] is True
        assert stats["total_cached_responses"] == 2
        assert stats["total_contexts"] == 1
        assert stats["total_accesses"] == 20  # 2 entries × 10 accesses
    
    @pytest.mark.asyncio
    async def test_get_stats_not_initialized(self):
        """Test stats when not initialized."""
        semantic_cache_service.redis_client = None
        
        stats = await semantic_cache_service.get_stats()
        
        assert stats["enabled"] is False
