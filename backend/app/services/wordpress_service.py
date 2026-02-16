# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""WordPress REST API client service.

This service handles communication with WordPress sites via the REST API v2.
Uses Application Passwords for authentication (WordPress 5.6+).

WordPress REST API Documentation:
https://developer.wordpress.org/rest-api/reference/
"""
import logging
import base64
from typing import Optional, Dict, Any, List
import httpx
from datetime import datetime

from app.core.config import settings
from app.core.encryption import get_encryption_service
from app.models.wordpress import (
    WordPressConnection,
    WordPressConnectionStatus,
    WordPressPublishStatus
)

logger = logging.getLogger(__name__)


class WordPressAPIError(Exception):
    """Base exception for WordPress API errors."""
    pass


class WordPressAuthenticationError(WordPressAPIError):
    """Authentication failed with WordPress site."""
    pass


class WordPressConnectionError(WordPressAPIError):
    """Failed to connect to WordPress site."""
    pass


class WordPressPublishError(WordPressAPIError):
    """Failed to publish post to WordPress."""
    pass


class WordPressService:
    """Service for interacting with WordPress REST API."""

    def __init__(self, connection: WordPressConnection):
        """Initialize WordPress service with connection details.

        Args:
            connection: WordPress connection with site URL and credentials
        """
        self.connection = connection
        self.base_url = f"{connection.site_url}/wp-json/wp/v2"
        self.timeout = 30.0  # 30 second timeout for API calls

        # Decrypt the application password
        try:
            encryption_service = get_encryption_service(settings.ENCRYPTION_KEY)
            decrypted_password = encryption_service.decrypt(connection.application_password)
        except Exception as e:
            logger.error(f"Failed to decrypt WordPress password: {e}")
            # Fall back to assuming unencrypted (for backward compatibility during migration)
            decrypted_password = connection.application_password

        # Create Basic Auth header from username:application_password
        credentials = f"{connection.username}:{decrypted_password}"
        encoded = base64.b64encode(credentials.encode()).decode()
        self.headers = {
            "Authorization": f"Basic {encoded}",
            "Content-Type": "application/json",
            "User-Agent": "Serelo/1.0 WordPress Integration"
        }

    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to WordPress site.

        Verifies:
        - Site is reachable
        - REST API is enabled
        - Credentials are valid
        - User has appropriate permissions

        Returns:
            Dict with connection status and WordPress site info

        Raises:
            WordPressConnectionError: If site is unreachable
            WordPressAuthenticationError: If credentials are invalid
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Test authentication by fetching current user
                response = await client.get(
                    f"{self.base_url}/users/me",
                    headers=self.headers
                )

                if response.status_code == 401:
                    raise WordPressAuthenticationError(
                        "Invalid credentials. Check username and application password."
                    )

                if response.status_code == 403:
                    raise WordPressAuthenticationError(
                        "User does not have permission to access REST API."
                    )

                if response.status_code != 200:
                    raise WordPressConnectionError(
                        f"WordPress API returned status {response.status_code}"
                    )

                user_data = response.json()

                # Get WordPress version from root endpoint
                root_response = await client.get(
                    f"{self.connection.site_url}/wp-json",
                    headers={"User-Agent": "Serelo/1.0"}
                )

                root_data = root_response.json() if root_response.status_code == 200 else {}

                # Check WordPress version - namespaces is a list, not a dict
                namespaces = root_data.get("namespaces", [])
                wp_version = None
                if isinstance(namespaces, list):
                    # Find wp/v2 namespace
                    wp_version = "wp/v2" if "wp/v2" in namespaces else None

                # Detect SEO plugin from registered REST namespaces
                seo_plugin = None
                if isinstance(namespaces, list):
                    for ns in namespaces:
                        ns_lower = str(ns).lower()
                        if "rankmath" in ns_lower or "rank-math" in ns_lower:
                            seo_plugin = "rankmath"
                            break
                        elif "yoast" in ns_lower:
                            seo_plugin = "yoast"
                            break
                        elif "aioseo" in ns_lower:
                            seo_plugin = "aioseo"
                            break

                if seo_plugin:
                    logger.info(f"Detected SEO plugin: {seo_plugin}")
                else:
                    logger.info("No SEO plugin detected via REST namespaces")

                return {
                    "status": "connected",
                    "wp_version": wp_version,
                    "wp_user_id": user_data.get("id"),
                    "wp_user_name": user_data.get("name"),
                    "wp_user_roles": user_data.get("roles", []),
                    "site_name": root_data.get("name", self.connection.site_url),
                    "seo_plugin": seo_plugin,
                    "tested_at": datetime.utcnow().isoformat()
                }

        except httpx.ConnectError as e:
            raise WordPressConnectionError(
                f"Could not connect to {self.connection.site_url}. "
                f"Check that the URL is correct and the site is accessible."
            ) from e
        except httpx.TimeoutException as e:
            raise WordPressConnectionError(
                f"Connection to {self.connection.site_url} timed out. "
                f"The site may be slow or unreachable."
            ) from e
        except Exception as e:
            logger.error(f"WordPress connection test failed: {e}", exc_info=True)
            raise WordPressConnectionError(f"Connection test failed: {str(e)}") from e

    async def get_categories(self) -> List[Dict[str, Any]]:
        """Fetch all categories from WordPress site.

        Returns:
            List of category dicts with id, name, slug, count
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/categories",
                    headers=self.headers,
                    params={"per_page": 100}  # Get up to 100 categories
                )
                response.raise_for_status()

                categories = response.json()
                return [
                    {
                        "id": cat["id"],
                        "name": cat["name"],
                        "slug": cat["slug"],
                        "count": cat["count"]
                    }
                    for cat in categories
                ]
        except Exception as e:
            logger.error(f"Failed to fetch WordPress categories: {e}")
            raise WordPressAPIError(f"Failed to fetch categories: {str(e)}") from e

    async def get_tags(self) -> List[Dict[str, Any]]:
        """Fetch all tags from WordPress site.

        Returns:
            List of tag dicts with id, name, slug, count
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/tags",
                    headers=self.headers,
                    params={"per_page": 100}  # Get up to 100 tags
                )
                response.raise_for_status()

                tags = response.json()
                return [
                    {
                        "id": tag["id"],
                        "name": tag["name"],
                        "slug": tag["slug"],
                        "count": tag["count"]
                    }
                    for tag in tags
                ]
        except Exception as e:
            logger.error(f"Failed to fetch WordPress tags: {e}")
            raise WordPressAPIError(f"Failed to fetch tags: {str(e)}") from e

    async def find_or_create_tag(self, name: str) -> int:
        """Find an existing tag by name, or create it if it doesn't exist.

        Args:
            name: Tag name

        Returns:
            WordPress tag ID
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Search for existing tag
                response = await client.get(
                    f"{self.base_url}/tags",
                    headers=self.headers,
                    params={"search": name, "per_page": 10}
                )
                response.raise_for_status()
                tags = response.json()

                # Check for exact name match (case-insensitive)
                for tag in tags:
                    if tag["name"].lower() == name.lower():
                        return tag["id"]

                # Create new tag
                response = await client.post(
                    f"{self.base_url}/tags",
                    headers=self.headers,
                    json={"name": name}
                )
                response.raise_for_status()
                new_tag = response.json()
                logger.info(f"Created WordPress tag: {new_tag['name']} (ID: {new_tag['id']})")
                return new_tag["id"]
        except Exception as e:
            logger.warning(f"Failed to find/create tag '{name}': {e}")
            return None

    async def find_or_create_category(self, name: str) -> int:
        """Find an existing category by name, or create it if it doesn't exist.

        Args:
            name: Category name

        Returns:
            WordPress category ID
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Search for existing category
                response = await client.get(
                    f"{self.base_url}/categories",
                    headers=self.headers,
                    params={"search": name, "per_page": 10}
                )
                response.raise_for_status()
                categories = response.json()

                # Check for exact name match (case-insensitive)
                for cat in categories:
                    if cat["name"].lower() == name.lower():
                        return cat["id"]

                # Create new category
                response = await client.post(
                    f"{self.base_url}/categories",
                    headers=self.headers,
                    json={"name": name}
                )
                response.raise_for_status()
                new_cat = response.json()
                logger.info(f"Created WordPress category: {new_cat['name']} (ID: {new_cat['id']})")
                return new_cat["id"]
        except Exception as e:
            logger.warning(f"Failed to find/create category '{name}': {e}")
            return None

    async def set_rankmath_meta(
        self,
        wp_post_id: int,
        title: str = "",
        description: str = "",
        focus_keyword: str = "",
        canonical_url: str = "",
    ) -> bool:
        """Set Rank Math SEO metadata on a WordPress post via Rank Math REST API.

        Uses /rankmath/v1/updateMeta endpoint which is the correct way to set
        Rank Math data (standard WP post meta field does not work for Rank Math).

        Args:
            wp_post_id: WordPress post ID
            title: SEO title
            description: Meta description
            focus_keyword: Focus keyword for Rank Math analysis
            canonical_url: Optional canonical URL

        Returns:
            True if successful, False otherwise
        """
        try:
            meta = {}
            if title:
                meta["rank_math_title"] = title
            if description:
                meta["rank_math_description"] = description
            if focus_keyword:
                meta["rank_math_focus_keyword"] = focus_keyword
            if canonical_url:
                meta["rank_math_canonical_url"] = canonical_url

            if not meta:
                return True

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.connection.site_url}/wp-json/rankmath/v1/updateMeta",
                    headers=self.headers,
                    json={
                        "objectType": "post",
                        "objectID": wp_post_id,
                        "meta": meta
                    }
                )
                response.raise_for_status()
                logger.info(f"Set Rank Math meta on post {wp_post_id}: {list(meta.keys())}")
                return True
        except Exception as e:
            logger.warning(f"Failed to set Rank Math meta on post {wp_post_id}: {e}")
            return False

    async def upload_media(
        self,
        image_data: bytes,
        filename: str,
        alt_text: Optional[str] = None
    ) -> int:
        """Upload image to WordPress media library.

        Args:
            image_data: Image file bytes
            filename: Original filename
            alt_text: Optional alt text for accessibility

        Returns:
            WordPress media ID

        Raises:
            WordPressAPIError: If upload fails
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:  # Longer timeout for uploads
                # WordPress media endpoint expects multipart/form-data
                files = {
                    "file": (filename, image_data, "image/jpeg")
                }

                headers = {
                    "Authorization": self.headers["Authorization"],
                    "User-Agent": self.headers["User-Agent"]
                }

                response = await client.post(
                    f"{self.base_url}/media",
                    headers=headers,
                    files=files
                )
                response.raise_for_status()

                media_data = response.json()
                media_id = media_data["id"]

                # Update alt text if provided
                if alt_text:
                    await client.post(
                        f"{self.base_url}/media/{media_id}",
                        headers=self.headers,
                        json={"alt_text": alt_text}
                    )

                logger.info(f"Uploaded media to WordPress: {media_id}")
                return media_id

        except Exception as e:
            logger.error(f"Failed to upload media to WordPress: {e}")
            raise WordPressAPIError(f"Media upload failed: {str(e)}") from e

    async def create_post(
        self,
        title: str,
        content: str,
        status: WordPressPublishStatus = WordPressPublishStatus.DRAFT,
        excerpt: Optional[str] = None,
        slug: Optional[str] = None,
        categories: Optional[List[int]] = None,
        tags: Optional[List[int]] = None,
        featured_media: Optional[int] = None,
        meta: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a new post on WordPress.

        Args:
            title: Post title
            content: Post content (HTML)
            status: Publish status (draft, publish, pending, private)
            excerpt: Optional post excerpt
            slug: Optional URL slug
            categories: Optional list of category IDs
            tags: Optional list of tag IDs
            featured_media: Optional media ID for featured image
            meta: Optional metadata dict (for SEO plugins like Yoast)

        Returns:
            Dict with WordPress post data including id, link, status

        Raises:
            WordPressPublishError: If post creation fails
        """
        try:
            post_data = {
                "title": title,
                "content": content,
                "status": status.value,
            }

            if excerpt:
                post_data["excerpt"] = excerpt

            if slug:
                post_data["slug"] = slug

            if categories:
                post_data["categories"] = categories

            if tags:
                post_data["tags"] = tags

            if featured_media:
                post_data["featured_media"] = featured_media

            if meta:
                post_data["meta"] = meta

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/posts",
                    headers=self.headers,
                    json=post_data
                )

                if response.status_code == 403:
                    raise WordPressPublishError(
                        "User does not have permission to create posts. "
                        "Check that the WordPress user has Editor or Administrator role."
                    )

                response.raise_for_status()

                post_response = response.json()

                logger.info(
                    f"Created WordPress post: {post_response['id']} "
                    f"(status: {post_response['status']})"
                )

                return {
                    "id": post_response["id"],
                    "link": post_response["link"],
                    "status": post_response["status"],
                    "title": post_response["title"]["rendered"],
                    "date": post_response["date"]
                }

        except WordPressPublishError:
            raise
        except Exception as e:
            logger.error(f"Failed to create WordPress post: {e}")
            raise WordPressPublishError(f"Post creation failed: {str(e)}") from e

    async def update_post(
        self,
        post_id: int,
        title: Optional[str] = None,
        content: Optional[str] = None,
        status: Optional[WordPressPublishStatus] = None,
        excerpt: Optional[str] = None,
        slug: Optional[str] = None,
        categories: Optional[List[int]] = None,
        tags: Optional[List[int]] = None,
        featured_media: Optional[int] = None,
        meta: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Update an existing WordPress post.

        Args:
            post_id: WordPress post ID to update
            title: Optional new title
            content: Optional new content
            status: Optional new status
            excerpt: Optional new excerpt
            categories: Optional new categories
            tags: Optional new tags
            featured_media: Optional new featured image
            meta: Optional new metadata

        Returns:
            Dict with updated WordPress post data

        Raises:
            WordPressPublishError: If update fails
        """
        try:
            post_data = {}

            if title is not None:
                post_data["title"] = title
            if content is not None:
                post_data["content"] = content
            if status is not None:
                post_data["status"] = status.value
            if excerpt is not None:
                post_data["excerpt"] = excerpt
            if slug is not None:
                post_data["slug"] = slug
            if categories is not None:
                post_data["categories"] = categories
            if tags is not None:
                post_data["tags"] = tags
            if featured_media is not None:
                post_data["featured_media"] = featured_media
            if meta is not None:
                post_data["meta"] = meta

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/posts/{post_id}",
                    headers=self.headers,
                    json=post_data
                )
                response.raise_for_status()

                post_response = response.json()

                logger.info(f"Updated WordPress post: {post_id}")

                return {
                    "id": post_response["id"],
                    "link": post_response["link"],
                    "status": post_response["status"],
                    "title": post_response["title"]["rendered"],
                    "date": post_response["modified"]
                }

        except Exception as e:
            logger.error(f"Failed to update WordPress post {post_id}: {e}")
            raise WordPressPublishError(f"Post update failed: {str(e)}") from e
