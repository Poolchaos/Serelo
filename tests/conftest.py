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

import asyncio
from typing import AsyncGenerator, Generator

import pytest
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


@pytest.fixture(scope="function")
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
    await db.posts.delete_many({})  # Release 0.5: Clean up posts collection
    await db.templates.delete_many({})  # Content Templates: Clean up templates collection

    # Note: We don't close the connection here because other fixtures
    # may still need it. Connection will be closed at session end.


@pytest.fixture
async def db(test_db):
    """Alias for test_db fixture for backward compatibility."""
    return test_db


@pytest.fixture
async def client(test_db) -> AsyncGenerator:
    """Create async HTTP client for testing."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def test_user_data():
    """Provide test user data."""
    return {
        "email": "test@example.com",
        "password": "SecurePass123!",
        "first_name": "Test",
        "last_name": "User",
    }


@pytest.fixture
async def test_user(client: AsyncClient, test_user_data: dict):
    """Create a test user in the database and return user data."""
    # Register the user
    await client.post("/api/v1/auth/register", json=test_user_data)
    return test_user_data


@pytest.fixture
async def authenticated_client(test_db) -> AsyncGenerator:
    """Create an authenticated HTTP client for testing."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Register user
        await ac.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "SecurePass123!",
                "first_name": "Test",
                "last_name": "User",
            },
        )

        # Login to get token
        login_response = await ac.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                "password": "SecurePass123!",
            },
        )

        token = login_response.json()["access_token"]
        ac.headers.update({"Authorization": f"Bearer {token}"})

        yield ac

        await ac.aclose()


@pytest.fixture
async def test_user_with_id(authenticated_client, db):
    """Get the test user from database with _id (must be used after authenticated_client)."""
    user = await db.users.find_one({"email": "test@example.com"})
    return user


@pytest.fixture
async def sample_user(authenticated_client, db):
    """Alias for test_user_with_id for compatibility with calendar tests."""
    user = await db.users.find_one({"email": "test@example.com"})
    return user


@pytest.fixture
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


@pytest.fixture
async def test_project(authenticated_client):
    """Create a test project for the authenticated user."""
    response = await authenticated_client.post(
        "/api/v1/projects",
        json={
            "name": "Test Project",
            "description": "A test project for integration tests"
        }
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
async def second_user_project(second_user_client):
    """Create a test project for the second user."""
    response = await second_user_client.post(
        "/api/v1/projects",
        json={
            "name": "Second User Project",
            "description": "A test project for the second user"
        }
    )
    assert response.status_code == 201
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
