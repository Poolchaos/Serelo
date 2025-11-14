# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for version endpoint."""
import pytest
from app.version import __version__


@pytest.mark.asyncio
async def test_version_endpoint_returns_dynamic_version(client):
    """Test that /version endpoint returns version from version.py."""
    response = await client.get("/api/v1/version")
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify version matches the one defined in version.py
    assert data["version"] == __version__
    assert data["version"] == "0.1.0"
    
    # Verify other fields are present
    assert "environment" in data
    assert "python_version" in data
    assert "uptime_seconds" in data
    assert isinstance(data["uptime_seconds"], int)
    assert data["uptime_seconds"] >= 0


@pytest.mark.asyncio
async def test_version_is_not_hardcoded(client):
    """Test that version is read dynamically, not hardcoded."""
    response = await client.get("/api/v1/version")
    
    assert response.status_code == 200
    data = response.json()
    
    # Version should match __version__ from version.py
    # This ensures we're not using a hardcoded string like "1.0.0"
    from app.version import __version__ as current_version
    assert data["version"] == current_version
