# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-03 Exploit Test: Consent withdrawal mechanism.

GDPR Art. 7(3) / POPIA s. 11(2)(b) require that withdrawal of consent
be as easy as giving it.
"""
import asyncio
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from datetime import datetime
from httpx import AsyncClient, ASGITransport


USER_ID = str(ObjectId())


def _active_user() -> dict:
    return {
        "_id": ObjectId(USER_ID),
        "email": "test@example.com",
        "role": "user",
        "first_name": "Test",
        "last_name": "User",
        "status": "active",
        "tos_accepted_at": datetime(2025, 1, 1),
    }


def _mock_db():
    mock = AsyncMock()
    mock.users.update_one = AsyncMock(return_value=MagicMock(modified_count=1))
    return mock


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _call_endpoint(json_body: dict):
    from app.main import app
    from app.api.v1.users import get_current_user as real_dep
    from app.db.mongodb import get_database as real_db_dep

    user = _active_user()
    mock_db = _mock_db()

    async def dep(): return user
    app.dependency_overrides[real_dep] = dep
    app.dependency_overrides[real_db_dep] = lambda: mock_db

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/users/me/withdraw-consent",
                json=json_body,
                headers={"Authorization": "Bearer fake-token"},
            )
    finally:
        app.dependency_overrides.clear()

    return response, mock_db


class TestRT03ConsentWithdrawal:

    def test_withdraw_consent_endpoint_exists(self):
        response, _ = _run(_call_endpoint({"reason": "No longer wish to use service", "confirm": True}))
        assert response.status_code != 404, "Consent withdrawal endpoint does not exist"
        assert response.status_code != 405, "Method not allowed"
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

    def test_withdraw_consent_clears_tos_accepted(self):
        response, mock_db = _run(_call_endpoint({"reason": "Privacy concerns", "confirm": True}))
        assert response.status_code == 200
        data = response.json()
        assert data.get("consent_withdrawn") is True
        assert "consent_withdrawn_at" in data

        update_call = mock_db.users.update_one.call_args
        update_doc = update_call[0][1]
        set_fields = update_doc.get("$set", {})
        assert set_fields.get("tos_accepted_at") is None, "tos_accepted_at was not cleared"
        assert "consent_withdrawn_at" in set_fields, "consent_withdrawn_at was not set"

    def test_withdraw_consent_requires_confirmation(self):
        response, _ = _run(_call_endpoint({"confirm": False}))
        assert response.status_code == 400, f"Should reject without confirmation. Got {response.status_code}: {response.text}"
