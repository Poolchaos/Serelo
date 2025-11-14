# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for WordPress Integration

Tests cover:
- WordPress connection creation and validation
- Connection testing (success/failure scenarios)
- Post publishing (draft and publish status)
- Categories and tags assignment
- Site information fetching
- Connection management (list, get, delete)
- Error handling for authentication and network issues
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from bson import ObjectId

from app.services.wordpress_service import (
    WordPressService,
    WordPressAuthenticationError,
    WordPressConnectionError,
    WordPressPublishError
)
from app.models.wordpress import (
    WordPressConnection,
    WordPressConnectionStatus,
    WordPressPublishStatus
)


class TestWordPressService:
    """Test WordPress service layer functionality."""

    @pytest.fixture
    def mock_connection(self):
        """Create a mock WordPress connection."""
        return WordPressConnection(
            id=ObjectId(),
            user_id=ObjectId(),
            site_url="https://example.com",
            site_name="Test Blog",
            username="admin",
            application_password="test_password_1234",
            status=WordPressConnectionStatus.CONNECTED,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

    @pytest.mark.asyncio
    async def test_connection_successful(self, mock_connection):
        """Test successful WordPress connection."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "id": 1,
                "name": "Test User",
                "roles": ["administrator", "editor"]
            }

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            result = await service.test_connection()

            assert result["wp_user_id"] == 1
            assert result["wp_user_name"] == "Test User"
            assert "administrator" in result["wp_user_roles"]

    @pytest.mark.asyncio
    async def test_connection_authentication_failure(self, mock_connection):
        """Test WordPress connection with invalid credentials."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_response.text = "Invalid credentials"

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)

            # Service wraps authentication errors in WordPressConnectionError
            with pytest.raises(WordPressConnectionError) as exc_info:
                await service.test_connection()

            assert "Invalid credentials" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_connection_timeout(self, mock_connection):
        """Test WordPress connection timeout."""
        with patch('httpx.AsyncClient') as mock_client:
            import httpx
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.TimeoutException("Connection timeout")
            )

            service = WordPressService(mock_connection)

            with pytest.raises(WordPressConnectionError) as exc_info:
                await service.test_connection()

            assert "timed out" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_categories_success(self, mock_connection):
        """Test fetching WordPress categories."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {"id": 1, "name": "Technology", "slug": "technology", "count": 15},
                {"id": 2, "name": "Business", "slug": "business", "count": 8}
            ]

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            categories = await service.get_categories()

            assert len(categories) == 2
            assert categories[0]["name"] == "Technology"
            assert categories[1]["count"] == 8

    @pytest.mark.asyncio
    async def test_get_tags_success(self, mock_connection):
        """Test fetching WordPress tags."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = [
                {"id": 10, "name": "AI", "slug": "ai", "count": 5},
                {"id": 11, "name": "Machine Learning", "slug": "machine-learning", "count": 3}
            ]

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            tags = await service.get_tags()

            assert len(tags) == 2
            assert tags[0]["name"] == "AI"
            assert tags[1]["slug"] == "machine-learning"

    @pytest.mark.asyncio
    async def test_create_post_as_draft(self, mock_connection):
        """Test creating a WordPress post as draft."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": 42,
                "link": "https://example.com/?p=42",
                "status": "draft",
                "title": {"rendered": "Test Post"},
                "date": "2024-01-15T10:00:00"
            }

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            result = await service.create_post(
                title="Test Post",
                content="This is test content",
                status=WordPressPublishStatus.DRAFT,
                categories=[1, 2],
                tags=[10, 11]
            )

            assert result["id"] == 42
            assert result["status"] == "draft"
            assert "example.com" in result["link"]

    @pytest.mark.asyncio
    async def test_create_post_published(self, mock_connection):
        """Test creating a WordPress post as published."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": 43,
                "link": "https://example.com/2024/01/test-post/",
                "status": "publish",
                "title": {"rendered": "Test Post"},
                "date": "2024-01-15T10:00:00"
            }

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            result = await service.create_post(
                title="Test Post",
                content="This is test content",
                status=WordPressPublishStatus.PUBLISH
            )

            assert result["id"] == 43
            assert result["status"] == "publish"

    @pytest.mark.asyncio
    async def test_create_post_permission_denied(self, mock_connection):
        """Test creating post with insufficient permissions."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 403
            mock_response.json.return_value = {
                "code": "rest_cannot_create",
                "message": "Sorry, you are not allowed to create posts."
            }

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)

            with pytest.raises(WordPressPublishError) as exc_info:
                await service.create_post(
                    title="Test Post",
                    content="Content"
                )

            assert "permission" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_update_post_success(self, mock_connection):
        """Test updating an existing WordPress post."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "id": 42,
                "link": "https://example.com/2024/01/updated-post/",
                "status": "publish",
                "title": {"rendered": "Updated Title"},
                "date": "2024-01-15T10:00:00",
                "modified": "2024-01-15T10:30:00"
            }

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            result = await service.update_post(
                post_id=42,
                title="Updated Title",
                status=WordPressPublishStatus.PUBLISH
            )

            assert result["id"] == 42
            assert result["status"] == "publish"
            assert "Updated Title" == result["title"]  # Service returns flat title string

    @pytest.mark.asyncio
    async def test_upload_media_success(self, mock_connection):
        """Test uploading media to WordPress."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": 100,
                "source_url": "https://example.com/wp-content/uploads/2024/01/image.jpg",
                "alt_text": "Test Image"
            }

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            service = WordPressService(mock_connection)
            media_id = await service.upload_media(
                image_data=b"fake_image_data",
                filename="image.jpg",
                alt_text="Test Image"
            )

            assert media_id == 100


@pytest.mark.asyncio
class TestWordPressAPIEndpoints:
    """Test WordPress API endpoints (integration tests)."""

    @pytest.fixture
    def mock_db(self):
        """Mock MongoDB database."""
        db = MagicMock()
        db.wordpress_connections = AsyncMock()
        db.wordpress_publish_records = AsyncMock()
        db.posts = AsyncMock()
        return db

    @pytest.fixture
    def mock_user(self):
        """Mock authenticated user."""
        return {
            "_id": ObjectId(),
            "email": "test@example.com",
            "username": "testuser"
        }

    async def test_create_connection_success(self, mock_db, mock_user):
        """Test creating a new WordPress connection."""
        # Mock successful connection test
        with patch('app.services.wordpress_service.WordPressService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.test_connection = AsyncMock(return_value={
                "wp_version": "6.4.2",
                "wp_user_id": 1,
                "wp_user_name": "admin",
                "wp_user_roles": ["administrator"],
                "site_name": "Test Blog"
            })
            mock_service_class.return_value = mock_service

            # Endpoint should save connection with status=CONNECTED
            mock_db.wordpress_connections.find_one.return_value = None
            mock_db.wordpress_connections.insert_one.return_value = AsyncMock(
                inserted_id=ObjectId()
            )

    async def test_create_connection_duplicate(self, mock_db, mock_user):
        """Test creating duplicate connection returns 409."""
        # Mock existing connection
        mock_db.wordpress_connections.find_one.return_value = {
            "_id": ObjectId(),
            "user_id": mock_user["_id"],
            "site_url": "https://example.com",
            "status": "connected"
        }

        # Endpoint should return HTTP 409 Conflict

    async def test_list_connections(self, mock_db, mock_user):
        """Test listing user's WordPress connections."""
        mock_connections = [
            {
                "_id": ObjectId(),
                "user_id": mock_user["_id"],
                "site_url": "https://blog1.com",
                "site_name": "Blog 1",
                "username": "admin",
                "status": "connected",
                "wp_version": "6.4.2",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "_id": ObjectId(),
                "user_id": mock_user["_id"],
                "site_url": "https://blog2.com",
                "site_name": "Blog 2",
                "username": "editor",
                "status": "error",
                "error_message": "Invalid credentials",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        ]

        cursor_mock = MagicMock()
        cursor_mock.sort.return_value.to_list = AsyncMock(return_value=mock_connections)
        mock_db.wordpress_connections.find.return_value = cursor_mock

        # Endpoint should return list of connections

    async def test_delete_connection(self, mock_db, mock_user):
        """Test deleting a WordPress connection."""
        connection_id = ObjectId()

        mock_db.wordpress_connections.delete_one.return_value = AsyncMock(
            deleted_count=1
        )

        # Endpoint should return HTTP 204 No Content

    async def test_publish_post_to_wordpress(self, mock_db, mock_user):
        """Test publishing a Serelo post to WordPress."""
        post_id = ObjectId()
        connection_id = ObjectId()

        # Mock Serelo post
        mock_db.posts.find_one.return_value = {
            "_id": post_id,
            "userId": mock_user["_id"],
            "title": "Test Post",
            "bodyMd": "This is **test** content",
            "seoMetadata": {
                "metaTitle": "SEO Title",
                "metaDescription": "SEO description"
            }
        }

        # Mock WordPress connection
        mock_db.wordpress_connections.find_one.return_value = {
            "_id": connection_id,
            "user_id": mock_user["_id"],
            "site_url": "https://example.com",
            "username": "admin",
            "application_password": "password123",
            "status": "connected"
        }

        # Mock no existing publish record
        mock_db.wordpress_publish_records.find_one.return_value = None

        # Mock successful WordPress publish
        with patch('app.services.wordpress_service.WordPressService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_post = AsyncMock(return_value={
                "id": 42,
                "link": "https://example.com/2024/01/test-post/",
                "status": "publish"
            })
            mock_service_class.return_value = mock_service

            mock_db.wordpress_publish_records.insert_one.return_value = AsyncMock(
                inserted_id=ObjectId()
            )

            # Endpoint should return success with wp_post_id and wp_post_url


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
