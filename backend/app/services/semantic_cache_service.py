# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Semantic Cache Service for caching similar queries and responses.

This service reduces LLM costs and latency by caching responses for semantically
similar queries using vector similarity.
"""

import logging
import hashlib
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import json

import redis
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class CachedResponse(BaseModel):
    """Cached LLM response."""
    query: str
    response: str
    embedding: List[float]
    metadata: Dict[str, Any]
    created_at: str
    access_count: int
    last_accessed: str


class SemanticCacheService:
    """Service for semantic caching of LLM responses."""
    
    def __init__(self):
        """Initialize semantic cache service."""
        self.redis_client: Optional[redis.Redis] = None
        self.cache_prefix = "semantic_cache:"
        self.index_prefix = "cache_index:"
        self.ttl_hours = 24 * 7  # 7 days default
        self.similarity_threshold = 0.92  # 92% similarity required for cache hit
    
    def initialize(self, redis_url: str, ttl_hours: int = 168) -> bool:
        """
        Initialize Redis connection for caching.
        
        Args:
            redis_url: Redis connection URL
            ttl_hours: Time-to-live in hours (default: 7 days)
            
        Returns:
            True if successful
        """
        try:
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            self.ttl_hours = ttl_hours
            
            # Test connection
            self.redis_client.ping()
            
            logger.info(f"Semantic cache initialized (TTL: {ttl_hours}h)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize semantic cache: {str(e)}", exc_info=True)
            return False
    
    def generate_cache_key(self, query: str, context_hash: str) -> str:
        """
        Generate cache key from query and context.
        
        Args:
            query: User query
            context_hash: Hash of source context
            
        Returns:
            Cache key
        """
        combined = f"{query}:{context_hash}"
        hash_value = hashlib.sha256(combined.encode()).hexdigest()
        return f"{self.cache_prefix}{hash_value}"
    
    def generate_context_hash(self, source_ids: List[str], topic: str) -> str:
        """
        Generate hash for source context.
        
        Args:
            source_ids: List of source document IDs
            topic: Topic/title
            
        Returns:
            Context hash
        """
        combined = f"{','.join(sorted(source_ids))}:{topic}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Similarity score (0-1)
        """
        import numpy as np
        
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        
        dot_product = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    async def get_similar_cached_response(
        self,
        query: str,
        query_embedding: List[float],
        context_hash: str,
        openai_client: Any
    ) -> Optional[Dict[str, Any]]:
        """
        Find semantically similar cached response.
        
        Args:
            query: User query
            query_embedding: Query embedding vector
            context_hash: Hash of source context
            openai_client: OpenAI client (for embeddings if needed)
            
        Returns:
            Cached response if found, None otherwise
        """
        if not self.redis_client:
            return None
        
        try:
            # Get all cache keys for this context
            index_key = f"{self.index_prefix}{context_hash}"
            cache_keys = self.redis_client.smembers(index_key)
            
            if not cache_keys:
                logger.debug(f"No cached responses for context {context_hash}")
                return None
            
            best_match = None
            best_similarity = 0.0
            
            # Find most similar cached query
            for cache_key in cache_keys:
                cached_data = self.redis_client.get(cache_key)
                
                if not cached_data:
                    # Remove stale key from index
                    self.redis_client.srem(index_key, cache_key)
                    continue
                
                cached = json.loads(cached_data)
                cached_embedding = cached.get("embedding", [])
                
                if not cached_embedding:
                    continue
                
                # Calculate similarity
                similarity = self.cosine_similarity(query_embedding, cached_embedding)
                
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = cached
            
            # Return if similarity exceeds threshold
            if best_similarity >= self.similarity_threshold and best_match:
                # Update access stats
                cache_key = self.generate_cache_key(best_match["query"], context_hash)
                best_match["access_count"] += 1
                best_match["last_accessed"] = datetime.utcnow().isoformat()
                
                self.redis_client.setex(
                    cache_key,
                    timedelta(hours=self.ttl_hours),
                    json.dumps(best_match)
                )
                
                logger.info(
                    f"Cache HIT: similarity={best_similarity:.3f}, "
                    f"accesses={best_match['access_count']}"
                )
                
                return {
                    "response": best_match["response"],
                    "similarity": best_similarity,
                    "cached_query": best_match["query"],
                    "metadata": best_match.get("metadata", {}),
                    "access_count": best_match["access_count"]
                }
            
            logger.debug(f"Cache MISS: best similarity={best_similarity:.3f}")
            return None
            
        except Exception as e:
            logger.error(f"Cache lookup failed: {str(e)}", exc_info=True)
            return None
    
    async def cache_response(
        self,
        query: str,
        query_embedding: List[float],
        response: str,
        context_hash: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Cache LLM response with embedding.
        
        Args:
            query: User query
            query_embedding: Query embedding vector
            response: LLM response
            context_hash: Hash of source context
            metadata: Additional metadata
            
        Returns:
            True if cached successfully
        """
        if not self.redis_client:
            return False
        
        try:
            cache_key = self.generate_cache_key(query, context_hash)
            index_key = f"{self.index_prefix}{context_hash}"
            
            # Prepare cached data
            cached_data = {
                "query": query,
                "response": response,
                "embedding": query_embedding,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat(),
                "access_count": 0,
                "last_accessed": datetime.utcnow().isoformat()
            }
            
            # Store in Redis with TTL
            self.redis_client.setex(
                cache_key,
                timedelta(hours=self.ttl_hours),
                json.dumps(cached_data)
            )
            
            # Add to index
            self.redis_client.sadd(index_key, cache_key)
            self.redis_client.expire(index_key, timedelta(hours=self.ttl_hours))
            
            logger.info(f"Cached response for query: {query[:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"Failed to cache response: {str(e)}", exc_info=True)
            return False
    
    async def invalidate_context(self, context_hash: str) -> bool:
        """
        Invalidate all cached responses for a context.
        
        Args:
            context_hash: Context hash to invalidate
            
        Returns:
            True if successful
        """
        if not self.redis_client:
            return False
        
        try:
            index_key = f"{self.index_prefix}{context_hash}"
            cache_keys = self.redis_client.smembers(index_key)
            
            # Delete all cache entries
            if cache_keys:
                self.redis_client.delete(*cache_keys)
            
            # Delete index
            self.redis_client.delete(index_key)
            
            logger.info(f"Invalidated {len(cache_keys)} cached responses for context {context_hash}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to invalidate cache: {str(e)}", exc_info=True)
            return False
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Cache stats
        """
        if not self.redis_client:
            return {"enabled": False}
        
        try:
            # Count total cached responses
            cache_keys = self.redis_client.keys(f"{self.cache_prefix}*")
            index_keys = self.redis_client.keys(f"{self.index_prefix}*")
            
            # Calculate total accesses
            total_accesses = 0
            for key in cache_keys:
                data = self.redis_client.get(key)
                if data:
                    cached = json.loads(data)
                    total_accesses += cached.get("access_count", 0)
            
            return {
                "enabled": True,
                "total_cached_responses": len(cache_keys),
                "total_contexts": len(index_keys),
                "total_accesses": total_accesses,
                "ttl_hours": self.ttl_hours,
                "similarity_threshold": self.similarity_threshold
            }
            
        except Exception as e:
            logger.error(f"Failed to get cache stats: {str(e)}", exc_info=True)
            return {"enabled": True, "error": str(e)}


# Singleton instance
semantic_cache_service = SemanticCacheService()
