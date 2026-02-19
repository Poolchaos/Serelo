# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-10 Exploit Test: No data export/portability endpoint.

GDPR Art. 20 and POPIA s. 23 require a data portability mechanism.
The system must expose a GET /me/export-data endpoint that returns
user data in a machine-readable format (JSON).
"""
import asyncio
import pytest
from bson import ObjectId
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock

from app.main import app
from app.api.v1.users import get_current_user as real_get_current_user
from app.db.mongodb import get_database as real_get_database


USER_ID = str(ObjectId())
USER = {
    "_id": ObjectId(USER_ID),
    "email": "export-test@test.com",
    "name": "Export Test User",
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


class TestRT10DataExport:
    """A data export endpoint must exist for GDPR/POPIA compliance."""

    def test_export_endpoint_exists(self):
        """GET /api/v1/users/me/export-data must exist."""
        route_paths = [r.path for r in app.routes if hasattr(r, "path")]
        assert "/api/v1/users/me/export-data" in route_paths, (
            "Data export endpoint not found — GDPR Art. 20 violation"
        )

    def test_export_returns_required_sections(self):
        """Export endpoint source must include all required data sections."""
        import inspect
        from app.api.v1 import users as users_mod
        source = inspect.getsource(users_mod.export_user_data)

        required_sections = [
            "profile", "projects", "posts", "sources",
            "templates", "connected_accounts", "subscriptions",
            "export_date",
        ]
        for section in required_sections:
            assert section in source, (
                f"Export endpoint missing required section: '{section}'"
            )
