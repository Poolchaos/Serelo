"""Pytest configuration and fixtures."""
import asyncio
import os
from typing import AsyncGenerator, Generator

import pytest
from httpx import AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient

from app.main import app
from app.core.config import settings
from app.db.mongodb import connect_to_mongo, close_mongo_connection, get_database


# Set test environment
os.environ["JWT_SECRET_KEY"] = "test_secret_key_for_testing_only"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def close_db_at_session_end():
    """Close database connection at the end of the test session."""
    yield
    # Teardown: close the connection after all tests
    await close_mongo_connection()


@pytest.fixture(scope="function")
async def test_db():
    """Set up test database and clean up after each test."""
    # Connect to test database
    await connect_to_mongo()

    yield

    # Clean up: drop all collections after each test
    db = get_database()
    await db.users.delete_many({})
    await db.projects.delete_many({})

    # Note: We don't close the connection here because other fixtures
    # may still need it. Connection will be closed at session end.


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
    }
