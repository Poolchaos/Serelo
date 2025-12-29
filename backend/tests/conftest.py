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
os.environ["SMTP_DISABLED"] = "true"  # Disable real SMTP connections in tests

# Generate valid Fernet key for WordPress password encryption tests (avoid hardcoding keys in repo)
from cryptography.fernet import Fernet
os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode()

# Disable Sentry and PostHog in tests to prevent shutdown logging errors
os.environ["SENTRY_DSN"] = ""  # Empty DSN disables Sentry
os.environ["POSTHOG_API_KEY"] = ""  # Empty key disables PostHog
os.environ["POSTHOG_HOST"] = ""

os.environ["CELERY_TASK_ALWAYS_EAGER"] = "True"  # Run Celery tasks synchronously in tests
os.environ["MONGODB_DB_NAME"] = "serelo_test_db"  # Use separate test database

# Mock external API keys for T&S services
os.environ["OPENAI_API_KEY"] = "sk-test-mock-key-for-testing-only"  # Required for ModerationService
os.environ["HCAPTCHA_SECRET_KEY"] = "0x0000000000000000000000000000000000000000"  # Test key from hCaptcha docs

# Disable CAPTCHA verification in tests
os.environ["TANDS_CAPTCHA_ENABLED"] = "false"

# Mock email service to prevent real email sending during tests
# This must be done BEFORE importing any app modules
import sys
from pathlib import Path

# Add backend directory to Python path for app imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Replace real email service with mock BEFORE importing app
from tests.mocks.email_service import mock_email_service
import app.services.email_service as email_service_module
email_service_module.email_service = mock_email_service

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient

from app.main import app
from app.core.config import settings
from app.db.mongodb import connect_to_mongo, close_mongo_connection, get_database

# CRITICAL: Patch email service in all modules that import it
# This must happen AFTER app import so the modules are loaded
import app.services.account_deletion_service as account_deletion_module
account_deletion_module.email_service = mock_email_service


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
@pytest.fixture(scope="function", autouse=True)
def cleanup_between_tests():
    """Ensure proper cleanup between tests to prevent event loop issues."""
    yield
    # Brief delay to allow async resources to clean up
    import time
    time.sleep(0.1)  # 100ms delay for cleanup


@pytest.fixture(scope="function", autouse=True)
def reset_singletons():
    """Reset singleton instances between tests to prevent event loop issues."""
    # Reset email mock
    mock_email_service.reset()

    # Re-patch email service in all modules to ensure fresh mock
    import app.services.email_service as email_service_module
    import app.services.account_deletion_service as account_deletion_module
    email_service_module.email_service = mock_email_service
    account_deletion_module.email_service = mock_email_service

    # Reset AuditLogService
    from app.services import audit_log_service
    audit_log_service._audit_log_service = None

    # Reset AccountLockoutService
    from app.services import account_lockout_service
    account_lockout_service._lockout_service = None

    # Reset SessionManager
    from app.services import session_manager
    session_manager._session_manager = None

    yield

    # Post-test cleanup: Force garbage collection to clean up any lingering async resources
    import gc
    gc.collect()


@pytest_asyncio.fixture(scope="function")
async def test_db():
    """Set up test database with fresh connection for each test.

    Forces MongoDB reconnection to bind to current event loop.
    """
    # Force close any existing connection
    await close_mongo_connection()
    import asyncio
    await asyncio.sleep(0.05)

    # Connect to test database with fresh client bound to current event loop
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

    # Close connection after cleanup to ensure fresh connection next test
    await close_mongo_connection()

    # Small delay to ensure connection fully closes
    await asyncio.sleep(0.05)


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
    """Create Redis client for testing with fresh connection.

    Forces Redis reconnection to bind to current event loop.
    """
    from app.db.redis_client import get_redis_client
    from app.db.redis import connect_to_redis, close_redis_connection

    # Force close any existing connection
    await close_redis_connection()
    import asyncio
    await asyncio.sleep(0.05)

    # Initialize the client used by app.db.redis_client
    client = await get_redis_client()

    # Initialize the client used by app.db.redis (used by middleware/auth)
    try:
        await connect_to_redis()
    except Exception as e:
        print(f"Warning: Failed to initialize app.db.redis: {e}")

    yield client

    # Cleanup - close both redis connections
    await close_redis_connection()
    if hasattr(client, 'aclose'):
        await client.aclose()
    elif hasattr(client, 'close'):
        await client.close()

    # Small delay to ensure cleanup completes
    await asyncio.sleep(0.05)
    # No cleanup needed for get_redis_client as it manages its own connection



@pytest.fixture
def test_user_data():
    """Provide test user data."""
    return {
        "email": "test@example.com",
        "password": "SecurePass123!",
        "first_name": "Test",
        "last_name": "User",
        "accepted_terms": True,
        "captcha_token": "test_captcha_token",  # For test mode
    }


@pytest_asyncio.fixture
async def test_user(client: AsyncClient, test_user_data: dict):
    """Create a test user in the database and return user data."""
    # Register the user
    await client.post("/api/v1/auth/register", json=test_user_data)
    return test_user_data


@pytest_asyncio.fixture(scope="function")
async def authenticated_client(test_db, redis) -> AsyncGenerator:
    """Create an authenticated HTTP client for testing.

    Uses a unique email per test to avoid conflicts and ensures
    proper async cleanup to prevent event loop issues.
    """
    import uuid

    unique_email = f"test-{uuid.uuid4().hex[:8]}@example.com"

    print(f"\n[DEBUG] Creating authenticated_client with email: {unique_email}")

    # Create AsyncClient WITHOUT context manager to control lifecycle explicitly
    ac = AsyncClient(app=app, base_url="http://test")

    try:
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

    finally:
        # Explicit cleanup
        await ac.aclose()
        print(f"[DEBUG] Cleaned up authenticated_client for {unique_email}")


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
        register_response = await ac.post(
            "/api/v1/auth/register",
            json={
                "email": "second@example.com",
                "password": "SecurePass456!",
                "first_name": "Second",
                "last_name": "User",
                "accepted_terms": True,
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

        # Check for login error (could happen without Redis)
        login_data = login_response.json()
        if "access_token" not in login_data:
            print(f"[ERROR] Login failed: {login_data}")
            raise ValueError(f"Login failed for second user: {login_data}")

        token = login_data["access_token"]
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


# =============================================================================
# OAuth Test Fixtures
# =============================================================================

@pytest.fixture
def oauth_state_token():
    """Generate a mock OAuth state token."""
    return "test_state_token_abc123xyz"


@pytest.fixture
def oauth_code_verifier():
    """Generate a mock PKCE code verifier."""
    return "test_code_verifier_long_random_string_abc123xyz789"


@pytest.fixture
def oauth_code_challenge():
    """Generate a mock PKCE code challenge."""
    return "test_code_challenge_base64url_encoded_sha256"


@pytest.fixture
def oauth_authorization_code():
    """Generate a mock OAuth authorization code."""
    return "test_authorization_code_from_provider"


@pytest.fixture
def oauth_access_token():
    """Generate a mock OAuth access token."""
    return "test_access_token_bearer_abc123"


@pytest.fixture
def oauth_refresh_token():
    """Generate a mock OAuth refresh token."""
    return "test_refresh_token_for_renewal"


@pytest.fixture
def mock_oauth_token_response(oauth_access_token, oauth_refresh_token):
    """Mock OAuth token exchange response."""
    return {
        "access_token": oauth_access_token,
        "token_type": "Bearer",
        "expires_in": 3600,
        "refresh_token": oauth_refresh_token,
        "scope": "openid email profile"
    }


@pytest.fixture
def mock_google_user_info():
    """Mock Google OAuth user info response."""
    return {
        "id": "google_user_123456",
        "email": "testuser@gmail.com",
        "verified_email": True,
        "given_name": "Test",
        "family_name": "User",
        "name": "Test User",
        "picture": "https://lh3.googleusercontent.com/a/default-user"
    }


@pytest.fixture
def mock_github_user_info():
    """Mock GitHub OAuth user info response."""
    return {
        "id": 98765432,
        "login": "testuser",
        "name": "Test User",
        "email": "testuser@github.com",
        "avatar_url": "https://avatars.githubusercontent.com/u/98765432",
        "bio": "Test developer"
    }


@pytest.fixture
def mock_github_emails():
    """Mock GitHub emails API response."""
    return [
        {
            "email": "secondary@example.com",
            "primary": False,
            "verified": True,
            "visibility": "private"
        },
        {
            "email": "testuser@github.com",
            "primary": True,
            "verified": True,
            "visibility": "private"
        }
    ]


@pytest.fixture
def mock_microsoft_user_info():
    """Mock Microsoft OAuth user info response."""
    return {
        "id": "ms_user_abc123",
        "userPrincipalName": "testuser@outlook.com",
        "mail": "testuser@outlook.com",
        "givenName": "Test",
        "surname": "User",
        "displayName": "Test User"
    }


@pytest.fixture
def oauth_user_data_google(mock_google_user_info):
    """Normalized user data from Google OAuth."""
    return {
        "provider": "google",
        "provider_id": mock_google_user_info["id"],
        "email": mock_google_user_info["email"],
        "first_name": mock_google_user_info["given_name"],
        "last_name": mock_google_user_info["family_name"],
        "avatar_url": mock_google_user_info["picture"],
        "email_verified": mock_google_user_info["verified_email"]
    }


@pytest.fixture
def oauth_user_data_github(mock_github_user_info):
    """Normalized user data from GitHub OAuth."""
    return {
        "provider": "github",
        "provider_id": str(mock_github_user_info["id"]),
        "email": mock_github_user_info["email"],
        "username": mock_github_user_info["login"],
        "first_name": mock_github_user_info["name"].split()[0] if mock_github_user_info["name"] else "",
        "last_name": mock_github_user_info["name"].split()[-1] if mock_github_user_info["name"] and len(mock_github_user_info["name"].split()) > 1 else "",
        "avatar_url": mock_github_user_info["avatar_url"]
    }


@pytest.fixture
def oauth_user_data_microsoft(mock_microsoft_user_info):
    """Normalized user data from Microsoft OAuth."""
    return {
        "provider": "microsoft",
        "provider_id": mock_microsoft_user_info["id"],
        "email": mock_microsoft_user_info["userPrincipalName"],
        "first_name": mock_microsoft_user_info["givenName"],
        "last_name": mock_microsoft_user_info["surname"],
        "email_verified": True
    }


@pytest_asyncio.fixture
async def mock_oauth_service_google(
    mock_oauth_token_response,
    mock_google_user_info,
    oauth_user_data_google
):
    """Mock Google OAuth service with complete flow."""
    from unittest.mock import AsyncMock, Mock
    from httpx import Response

    service = Mock()
    service.provider = "google"
    service.client_id = "test_google_client_id"
    service.client_secret = "test_google_client_secret"
    service.authorization_url = "https://accounts.google.com/o/oauth2/v2/auth"
    service.token_url = "https://oauth2.googleapis.com/token"
    service.user_info_url = "https://www.googleapis.com/oauth2/v2/userinfo"
    service.scopes = ["openid", "email", "profile"]

    # Mock methods
    service.generate_state_token = Mock(return_value="test_state_token")
    service.generate_pkce_pair = Mock(return_value=("verifier", "challenge"))
    service.get_authorization_url = Mock(return_value="https://accounts.google.com/o/oauth2/v2/auth?client_id=test&...")
    service.exchange_code_for_token = AsyncMock(return_value=mock_oauth_token_response)
    service.get_user_info = AsyncMock(return_value=oauth_user_data_google)

    return service


@pytest_asyncio.fixture
async def mock_oauth_service_github(
    mock_oauth_token_response,
    mock_github_user_info,
    oauth_user_data_github
):
    """Mock GitHub OAuth service with complete flow."""
    from unittest.mock import AsyncMock, Mock

    service = Mock()
    service.provider = "github"
    service.client_id = "test_github_client_id"
    service.client_secret = "test_github_client_secret"
    service.authorization_url = "https://github.com/login/oauth/authorize"
    service.token_url = "https://github.com/login/oauth/access_token"
    service.user_info_url = "https://api.github.com/user"
    service.scopes = ["user:email", "read:user"]

    # Mock methods
    service.generate_state_token = Mock(return_value="test_state_token")
    service.generate_pkce_pair = Mock(return_value=("verifier", "challenge"))
    service.get_authorization_url = Mock(return_value="https://github.com/login/oauth/authorize?client_id=test&...")
    service.exchange_code_for_token = AsyncMock(return_value=mock_oauth_token_response)
    service.get_user_info = AsyncMock(return_value=oauth_user_data_github)

    return service


@pytest_asyncio.fixture
async def oauth_state_data(oauth_state_token, oauth_code_verifier):
    """Mock OAuth state data stored in Redis."""
    return {
        "state": oauth_state_token,
        "code_verifier": oauth_code_verifier,
        "provider": "google",
        "timestamp": "2025-11-14T12:00:00Z"
    }


@pytest_asyncio.fixture
async def mock_redis_with_oauth_state(redis, oauth_state_token, oauth_state_data):
    """Mock Redis with OAuth state data."""
    import json
    await redis.setex(
        f"oauth:state:{oauth_state_token}",
        600,  # 10 minutes
        json.dumps(oauth_state_data)
    )
    return redis
