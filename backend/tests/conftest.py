# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Pytest configuration and fixtures."""
import os

# Set test environment BEFORE any app imports
# This must be at the top so rate limiter and other modules see TESTING=1 at import time
os.environ["TESTING"] = "1"  # Disable rate limiting in tests
os.environ["JWT_SECRET_KEY"] = "test_secret_key_for_testing_only"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "True"  # Run Celery tasks synchronously in tests
os.environ["MONGODB_DB_NAME"] = "serelo_test_db"  # Use separate test database

# Mock external API keys for T&S services
os.environ["OPENAI_API_KEY"] = "sk-test-mock-key-for-testing-only"  # Required for ModerationService
os.environ["HCAPTCHA_SECRET_KEY"] = "0x0000000000000000000000000000000000000000"  # Test key from hCaptcha docs

# Disable CAPTCHA verification in tests
os.environ["TANDS_CAPTCHA_ENABLED"] = "false"

import sys
from pathlib import Path

# Add backend directory to Python path for app imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient

from app.main import app
from app.core.config import settings
from app.db.mongodb import connect_to_mongo, close_mongo_connection, get_database


@pytest.fixture(scope="session", autouse=True)
async def close_db_at_session_end():
    """Close database connection at the end of the test session."""
    yield
    # Teardown: drop the entire test database and close connection
    try:
        db = get_database()
        client = db.client
        await client.drop_database("serelo_test_db")
        await close_mongo_connection()
        print("\n✨ Test database 'serelo_test_db' dropped after test session")
    except RuntimeError:
        # Database was never initialized (no tests used it)
        pass


@pytest_asyncio.fixture(scope="function", autouse=True)
async def cleanup_between_tests():
    """Ensure proper async cleanup between tests to prevent event loop issues."""
    yield
    # Increased delay to ensure all async resources (Motor, Redis, etc.) are fully cleaned up
    await asyncio.sleep(0.2)  # 200ms delay for complete cleanup


@pytest_asyncio.fixture(scope="function")
async def test_db():
    """Set up test database and clean up after each test."""
    # Connect to test database
    await connect_to_mongo()

    # Get and yield the database
    db = get_database()
    yield db

    # Clean up: drop all collections after each test
    await db.users.delete_many({})
    await db.projects.delete_many({})
    await db.sources.delete_many({})
    await db.jobs.delete_many({})
    await db.posts.delete_many({})
    await db.templates.delete_many({})
    await db.subscriptions.delete_many({})
    await db.payment_transactions.delete_many({})
    await db.audit_logs.delete_many({})
    await db.connected_accounts.delete_many({})
    await db.scheduled_posts.delete_many({})
    await db.usage_records.delete_many({})
    # Organization collections
    await db.organizations.delete_many({})
    await db.organization_members.delete_many({})
    await db.organization_invitations.delete_many({})
    await db.audit_logs.delete_many({})  # Clear org audit logs too

    # Note: We don't close the connection here because other fixtures
    # may still need it. Connection will be closed at session end.


@pytest_asyncio.fixture
async def db(test_db):
    """Alias for test_db fixture for backward compatibility."""
    return test_db


@pytest_asyncio.fixture
async def client(test_db) -> AsyncGenerator:
    """Create async HTTP client for testing."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def async_client(test_db) -> AsyncGenerator:
    """Alias for client fixture for backward compatibility."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def redis() -> AsyncGenerator:
    """Create Redis client for testing.

    Note: Uses actual Redis instance from docker-compose.
    Tests should use test-specific key prefixes to avoid conflicts.
    """
    from app.db.redis_client import get_redis_client

    client = await get_redis_client()
    yield client
    # No cleanup needed - Redis keys will naturally expire
    # or can be cleaned by individual tests as needed


@pytest.fixture
def test_user_data():
    """Provide test user data."""
    return {
        "email": "test@example.com",
        "password": "SecurePass123!",
        "first_name": "Test",
        "last_name": "User",
    }


@pytest_asyncio.fixture
async def test_user(client: AsyncClient, test_user_data: dict):
    """Create a test user in the database and return user data."""
    # Register the user
    await client.post("/api/v1/auth/register", json=test_user_data)
    return test_user_data


@pytest_asyncio.fixture(scope="function")
async def authenticated_client(test_db) -> AsyncGenerator:
    """Create an authenticated HTTP client for testing.

    Uses a unique email per test to avoid conflicts and ensures
    proper async cleanup to prevent event loop issues.
    """
    import uuid

    unique_email = f"test-{uuid.uuid4().hex[:8]}@example.com"

    # Use async context manager properly
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Register user
        register_response = await ac.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
                "first_name": "Test",
                "last_name": "User",
                "accepted_terms": True,
            },
        )

        # Ensure registration succeeded
        if register_response.status_code != 201:
            raise Exception(f"Registration failed: {register_response.status_code} - {register_response.text}")

        # Login to get token
        login_response = await ac.post(
            "/api/v1/auth/login",
            json={
                "email": unique_email,
                "password": "SecurePass123!",
            },
        )

        # Ensure login succeeded
        if login_response.status_code != 200:
            raise Exception(f"Login failed: {login_response.status_code} - {login_response.text}")

        token = login_response.json()["access_token"]
        ac.headers.update({"Authorization": f"Bearer {token}"})

        yield ac
        # Context manager handles cleanup automatically


@pytest_asyncio.fixture
async def test_user_with_id(authenticated_client, db):
    """Get the test user from database with _id (must be used after authenticated_client)."""
    # Extract user ID from the JWT token in the Authorization header
    from app.core.security import decode_token
    from bson import ObjectId

    auth_header = authenticated_client.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]  # Remove "Bearer " prefix
        payload = decode_token(token)
        if payload:
            user_id = ObjectId(payload["sub"])
            user = await db.users.find_one({"_id": user_id})
            return user
    return None


@pytest_asyncio.fixture
async def sample_user(authenticated_client, db):
    """Alias for test_user_with_id for compatibility with calendar tests."""
    # Extract user ID from the JWT token in the Authorization header
    from app.core.security import decode_token
    from bson import ObjectId

    auth_header = authenticated_client.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]  # Remove "Bearer " prefix
        payload = decode_token(token)
        if payload:
            user_id = ObjectId(payload["sub"])
            user = await db.users.find_one({"_id": user_id})
            return user
    return None


@pytest_asyncio.fixture
async def second_user_client(test_db) -> AsyncGenerator:
    """Create a second authenticated HTTP client for ownership testing."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Register second user
        await ac.post(
            "/api/v1/auth/register",
            json={
                "email": "second@example.com",
                "password": "SecurePass456!",
                "first_name": "Second",
                "last_name": "User",
            },
        )

        # Login to get token
        login_response = await ac.post(
            "/api/v1/auth/login",
            json={
                "email": "second@example.com",
                "password": "SecurePass456!",
            },
        )

        token = login_response.json()["access_token"]
        ac.headers.update({"Authorization": f"Bearer {token}"})

        yield ac

        await ac.aclose()


@pytest_asyncio.fixture
async def test_project(authenticated_client):
    """Create a test project for the authenticated user."""
    response = await authenticated_client.post(
        "/api/v1/projects",
        json={
            "name": "Test Project",
            "description": "A test project for integration tests"
        }
    )
    # Accept both 200 and 201 as success
    assert response.status_code in [200, 201], f"Expected 200 or 201, got {response.status_code}: {response.text}"
    return response.json()


@pytest_asyncio.fixture
async def second_user_project(second_user_client):
    """Create a test project for the second user."""
    response = await second_user_client.post(
        "/api/v1/projects",
        json={
            "name": "Second User Project",
            "description": "A test project for the second user"
        }
    )
    # Accept both 200 and 201 as success
    assert response.status_code in [200, 201], f"Expected 200 or 201, got {response.status_code}: {response.text}"
    return response.json()


# Trust & Safety Test Fixtures


@pytest.fixture
def enable_email_validation(monkeypatch):
    """Enable email validation service for testing."""
    monkeypatch.setenv("TANDS_EMAIL_VALIDATION_ENABLED", "true")
    monkeypatch.setenv("TANDS_EMAIL_VALIDATION_BLOCK_DISPOSABLE", "true")
    monkeypatch.setenv("TANDS_EMAIL_VALIDATION_MONITOR_ONLY", "false")
    yield


@pytest.fixture
def enable_captcha(monkeypatch):
    """Enable CAPTCHA service for testing."""
    monkeypatch.setenv("TANDS_CAPTCHA_ENABLED", "true")
    monkeypatch.setenv("TANDS_CAPTCHA_MONITOR_ONLY", "false")
    yield


@pytest.fixture
def enable_moderation(monkeypatch):
    """Enable moderation service for testing."""
    monkeypatch.setenv("TANDS_MODERATION_INPUT", "true")
    monkeypatch.setenv("TANDS_MODERATION_OUTPUT", "true")
    monkeypatch.setenv("TANDS_MODERATION_MONITOR_ONLY", "false")
    yield


@pytest.fixture
def mock_test_db(test_db):
    """Alias for test_db to use in T&S service tests with proper DB initialization."""
    return test_db

# Mock fixtures for unit tests (from backend/tests)
@pytest.fixture
def mock_database():
    from unittest.mock import MagicMock, AsyncMock
    db = MagicMock()
    db.users = AsyncMock()
    db.subscriptions = AsyncMock()
    db.projects = AsyncMock()
    db.posts = AsyncMock()
    db.sources = AsyncMock()
    db.jobs = AsyncMock()
    db.scheduled_posts = AsyncMock()
    db.connected_accounts = AsyncMock()
    db.usage_records = AsyncMock()
    db.payment_transactions = AsyncMock()
    db.audit_logs = AsyncMock()
    db.templates = AsyncMock()
    return db

@pytest.fixture
def mock_db(mock_database):
    """Mock database for unit tests. For integration tests, use the real db fixture."""
    return mock_database

@pytest.fixture
def mock_authenticated_client():
    """Mock authenticated client for unit tests. For integration tests, use the real authenticated_client."""
    from unittest.mock import Mock, AsyncMock
    from bson import ObjectId
    client = AsyncMock()
    client.test_user_id = str(ObjectId())
    def create_mock_response(status_code=200, json_data=None):
        response = Mock()
        response.status_code = status_code
        response.json = Mock(return_value=json_data or {})
        response.text = str(json_data or {})
        response.headers = {}
        return response
    client.get = AsyncMock(return_value=create_mock_response())
    client.post = AsyncMock(return_value=create_mock_response())
    client.put = AsyncMock(return_value=create_mock_response())
    client.patch = AsyncMock(return_value=create_mock_response())
    client.delete = AsyncMock(return_value=create_mock_response())
    return client
