# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-02/RT-06/RT-07/RT-08 Exploit Tests: Advanced RAG access control.

RT-02: IDOR — Any user can vectorize another user's document.
RT-06: Search returns documents from ALL users (no userId filter).
RT-07: Knowledge graph entities shared globally (no user scoping).
RT-08: Global RAG stats exposed to non-admin users.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from httpx import AsyncClient, ASGITransport

from app.api.v1.users import get_current_user as real_get_current_user

# ── Fixtures ──

USER_A_ID = str(ObjectId())
USER_B_ID = str(ObjectId())
DOC_BELONGS_TO_A = str(ObjectId())
PROJECT_A = str(ObjectId())


def _make_user(user_id: str, role: str = "user") -> dict:
    """Create a mock user document."""
    return {
        "_id": ObjectId(user_id),
        "email": f"{user_id[:8]}@test.com",
        "role": role,
        "first_name": "Test",
        "last_name": "User",
    }


USER_A = _make_user(USER_A_ID)
USER_B = _make_user(USER_B_ID)


def _make_source_doc(doc_id: str, owner_id: str) -> dict:
    """Create a mock source document."""
    return {
        "_id": ObjectId(doc_id),
        "userId": ObjectId(owner_id),
        "status": "parsed",
        "parsedText": "Legitimate content about cloud computing.",
        "fileName": "test.pdf",
        "fileType": "pdf",
        "projectId": ObjectId(PROJECT_A),
    }


def _override_user(user: dict):
    """Create an async dependency override for get_current_user."""
    async def _dep():
        return user
    return _dep


class TestRT02VectorizeIDOR:
    """RT-02: Vectorize endpoint must enforce document ownership."""

    @pytest.mark.asyncio
    async def test_user_b_cannot_vectorize_user_a_document(self):
        """User B tries to vectorize a document owned by User A → 403."""
        from app.main import app

        app.dependency_overrides[real_get_current_user] = _override_user(USER_B)

        # Mock DB to return document owned by User A (userId != User B)
        mock_db = AsyncMock()
        mock_source = _make_source_doc(DOC_BELONGS_TO_A, USER_A_ID)
        # find_one with userId=UserB won't match doc owned by UserA → returns None
        mock_db.sources.find_one = AsyncMock(return_value=None)

        try:
            with patch("app.api.v1.advanced_rag.get_database", return_value=mock_db):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.post(
                        "/api/v1/advanced-rag/vectorize",
                        json={
                            "document_id": DOC_BELONGS_TO_A,
                            "project_id": PROJECT_A,
                        },
                        headers={"Authorization": "Bearer fake-token"},
                    )
        finally:
            app.dependency_overrides.clear()

        # The fix: should return 403 (not 200/500)
        assert response.status_code == 403, (
            f"IDOR: User B was able to access User A's document. "
            f"Got status {response.status_code}: {response.text}"
        )


class TestRT06SearchUserIsolation:
    """RT-06: Search must only return the requesting user's documents."""

    @pytest.mark.asyncio
    async def test_search_filters_by_current_user(self):
        """Search query must include userId filter for current user."""
        from app.main import app

        app.dependency_overrides[real_get_current_user] = _override_user(USER_B)

        mock_db = AsyncMock()
        # The mock cursor returns no documents — we're checking the query
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])
        mock_db.sources.find = MagicMock(return_value=mock_cursor)

        try:
            with patch("app.api.v1.advanced_rag.get_database", return_value=mock_db):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.post(
                        "/api/v1/advanced-rag/search",
                        json={"query": "cloud computing", "top_k": 5},
                        headers={"Authorization": "Bearer fake-token"},
                    )
        finally:
            app.dependency_overrides.clear()

        # Verify the DB query included a userId filter
        call_args = mock_db.sources.find.call_args
        query_filter = call_args[0][0] if call_args[0] else call_args[1].get("filter", {})

        assert "userId" in query_filter, (
            f"Search query did NOT include userId filter. "
            f"Query was: {query_filter}"
        )
        assert query_filter["userId"] == ObjectId(USER_B_ID), (
            f"userId filter doesn't match current user. "
            f"Expected {ObjectId(USER_B_ID)}, got {query_filter.get('userId')}"
        )


class TestRT08StatsAdminOnly:
    """RT-08: Global RAG stats must require admin role."""

    @pytest.mark.asyncio
    async def test_non_admin_cannot_access_stats(self):
        """Regular user requesting /stats → 403."""
        from app.main import app

        app.dependency_overrides[real_get_current_user] = _override_user(USER_B)

        try:
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.get(
                    "/api/v1/advanced-rag/stats",
                    headers={"Authorization": "Bearer fake-token"},
                )
        finally:
            app.dependency_overrides.clear()

        assert response.status_code == 403, (
            f"Non-admin accessed global stats! "
            f"Got status {response.status_code}: {response.text}"
        )
