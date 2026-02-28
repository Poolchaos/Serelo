# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-07 Exploit Test: Knowledge graph shared globally - no user scoping.

Knowledge graph operations (store, query, enrich) have no userId
filtering. Any authenticated user can read another user's entities
and relationships.
"""
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.api.v1.users import get_current_user as real_get_current_user
from app.db.mongodb import get_database as real_get_database

USER_A_ID = str(ObjectId())
USER_B_ID = str(ObjectId())

USER_A = {
    "_id": ObjectId(USER_A_ID),
    "email": "alice@test.com",
    "role": "user",
    "status": "active",
    "subscription": {"plan": "professional"},
}
USER_B = {
    "_id": ObjectId(USER_B_ID),
    "email": "bob@test.com",
    "role": "user",
    "status": "active",
    "subscription": {"plan": "professional"},
}


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class TestRT07KnowledgeGraphScoping:
    """Knowledge graph entities must be scoped to the owning user."""

    def test_query_knowledge_graph_user_isolation(self):
        """User B must NOT see User A's knowledge graph entities."""
        async def _inner():
            # User A stores an entity, User B tries to query it
            mock_db = MagicMock()
            entity_id = "entity-alice-secret"

            # Simulate: User B queries for User A's entity
            # The query MUST include userId filter so User B gets nothing
            mock_cursor = AsyncMock()
            mock_cursor.to_list = AsyncMock(return_value=[])
            mock_db.knowledge_graph_relationships.find = MagicMock(return_value=mock_cursor)

            entity_cursor = AsyncMock()
            entity_cursor.to_list = AsyncMock(return_value=[])
            mock_db.knowledge_graph_entities.find = MagicMock(return_value=entity_cursor)

            from app.services.knowledge_graph_service import KnowledgeGraphService
            service = KnowledgeGraphService.__new__(KnowledgeGraphService)
            service.nlp = None
            service.db = mock_db

            with patch("app.services.knowledge_graph_service.get_database", return_value=mock_db):
                result = await service.get_related_entities(
                    entity_id=entity_id,
                    max_depth=1,
                    user_id=USER_B_ID,
                )

            # Verify the DB query included userId filter
            call_args = mock_db.knowledge_graph_relationships.find.call_args
            query_filter = call_args[0][0] if call_args[0] else call_args[1].get("filter", {})

            assert "user_id" in str(query_filter), (
                f"get_related_entities query does NOT include user_id filter! "
                f"Query: {query_filter}"
            )

        _run(_inner())

    def test_store_graph_includes_user_id(self):
        """store_graph must store user_id in entity and relationship documents."""
        async def _inner():
            from app.services.knowledge_graph_service import (
                KnowledgeGraphService, Entity, EntityType
            )
            import inspect
            sig = inspect.signature(KnowledgeGraphService.store_graph)
            assert "user_id" in sig.parameters, (
                "store_graph() must accept user_id parameter"
            )

        _run(_inner())

    def test_extract_entities_endpoint_passes_user_id(self):
        """The extract-entities endpoint must pass user_id to store_graph."""
        async def _inner():
            import inspect
            from app.api.v1 import advanced_rag as rag_mod
            source = inspect.getsource(rag_mod.extract_entities)

            assert "user_id" in source, (
                "extract_entities endpoint does NOT pass user_id to knowledge graph service"
            )

        _run(_inner())
