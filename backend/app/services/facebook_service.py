# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Facebook Graph API Integration

Provides OAuth authentication and publishing capabilities for Facebook Pages.

Features:
- OAuth 2.0 authentication for Facebook Pages
- Page selection and management
- Post publishing with text, links, and images
- Long-lived token exchange (60-day tokens)
- Graph API v18.0 support

References:
- Graph API: https://developers.facebook.com/docs/graph-api/
- Pages API: https://developers.facebook.com/docs/pages/
- Publishing: https://developers.facebook.com/docs/pages/publishing
"""

import os
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.oauth_service import OAuthService
from app.models.social_media import AccountType


logger = logging.getLogger(__name__)


class FacebookAPIError(Exception):
    """Exception raised for Facebook API errors."""
    pass


class FacebookService:
    """
    Facebook Graph API service for page management and publishing.
    """

    GRAPH_API_VERSION = "v18.0"
    BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

    def __init__(self, oauth_service: OAuthService):
        """
        Initialize Facebook service.

        Args:
            oauth_service: OAuth service for token management
        """
        self.oauth_service = oauth_service
        self.http_client = httpx.AsyncClient(timeout=30.0)

    async def get_user_pages(self, access_token: str) -> List[Dict[str, Any]]:
        """
        Get all Facebook Pages managed by the user.

        Args:
            access_token: User's Facebook access token

        Returns:
            List of page data dictionaries
        """
        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/me/accounts",
                params={"access_token": access_token}
            )
            response.raise_for_status()
            data = response.json()

            pages = data.get("data", [])
            logger.info(f"Retrieved {len(pages)} Facebook pages")
            return pages

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get Facebook pages: {e.response.text}")
            raise FacebookAPIError(f"Failed to retrieve pages: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting Facebook pages: {e}")
            raise FacebookAPIError(f"Error retrieving pages: {str(e)}")

    async def get_page_info(self, page_id: str, page_access_token: str) -> Dict[str, Any]:
        """
        Get detailed information about a Facebook Page.

        Args:
            page_id: Facebook Page ID
            page_access_token: Page-specific access token

        Returns:
            Page information dictionary
        """
        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/{page_id}",
                params={
                    "access_token": page_access_token,
                    "fields": "id,name,picture,category,followers_count,fan_count"
                }
            )
            response.raise_for_status()
            page_data = response.json()

            logger.info(f"Retrieved info for Facebook page: {page_data.get('name')}")
            return page_data

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get page info for {page_id}: {e.response.text}")
            raise FacebookAPIError(f"Failed to get page info: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting page info: {e}")
            raise FacebookAPIError(f"Error getting page info: {str(e)}")

    async def exchange_for_long_lived_token(self, short_lived_token: str) -> Dict[str, Any]:
        """
        Exchange short-lived token (1 hour) for long-lived token (60 days).

        Args:
            short_lived_token: Short-lived user access token

        Returns:
            Token data with access_token and expires_in
        """
        client_id = os.getenv("FACEBOOK_CLIENT_ID")
        client_secret = os.getenv("FACEBOOK_CLIENT_SECRET")

        if not client_id or not client_secret:
            raise FacebookAPIError("Missing Facebook OAuth credentials")

        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/oauth/access_token",
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "fb_exchange_token": short_lived_token,
                }
            )
            response.raise_for_status()
            token_data = response.json()

            logger.info("Exchanged for long-lived Facebook token")
            return token_data

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to exchange token: {e.response.text}")
            raise FacebookAPIError(f"Token exchange failed: {e.response.text}")
        except Exception as e:
            logger.error(f"Error exchanging token: {e}")
            raise FacebookAPIError(f"Error exchanging token: {str(e)}")

    async def publish_post(
        self,
        page_id: str,
        page_access_token: str,
        message: str,
        link: Optional[str] = None,
        scheduled_publish_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Publish a post to a Facebook Page.

        Args:
            page_id: Facebook Page ID
            page_access_token: Page-specific access token
            message: Post text content
            link: Optional URL to attach
            scheduled_publish_time: Optional future publish time

        Returns:
            Post data with id and post_url
        """
        data = {
            "message": message,
            "access_token": page_access_token,
        }

        # Add link if provided
        if link:
            data["link"] = link

        # Add scheduling if provided
        if scheduled_publish_time:
            # Must be at least 10 minutes in future, max 75 days
            now = datetime.utcnow()
            if scheduled_publish_time <= now + timedelta(minutes=10):
                raise FacebookAPIError("Scheduled time must be at least 10 minutes in future")
            if scheduled_publish_time > now + timedelta(days=75):
                raise FacebookAPIError("Scheduled time cannot be more than 75 days in future")

            data["published"] = "false"
            data["scheduled_publish_time"] = int(scheduled_publish_time.timestamp())

        try:
            response = await self.http_client.post(
                f"{self.BASE_URL}/{page_id}/feed",
                data=data
            )
            response.raise_for_status()
            post_data = response.json()

            post_id = post_data.get("id")
            post_url = f"https://www.facebook.com/{post_id}" if post_id else None

            logger.info(f"Published post to Facebook page {page_id}: {post_id}")

            return {
                "id": post_id,
                "post_url": post_url,
                "scheduled": scheduled_publish_time is not None,
            }

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to publish post: {e.response.text}")
            raise FacebookAPIError(f"Failed to publish post: {e.response.text}")
        except Exception as e:
            logger.error(f"Error publishing post: {e}")
            raise FacebookAPIError(f"Error publishing post: {str(e)}")

    async def publish_photo(
        self,
        page_id: str,
        page_access_token: str,
        image_url: str,
        caption: str,
    ) -> Dict[str, Any]:
        """
        Publish a photo post to a Facebook Page.

        Args:
            page_id: Facebook Page ID
            page_access_token: Page-specific access token
            image_url: Public URL of image to post
            caption: Post caption/message

        Returns:
            Photo post data with id and post_url
        """
        data = {
            "url": image_url,
            "caption": caption,
            "access_token": page_access_token,
        }

        try:
            response = await self.http_client.post(
                f"{self.BASE_URL}/{page_id}/photos",
                data=data
            )
            response.raise_for_status()
            photo_data = response.json()

            photo_id = photo_data.get("id")
            post_id = photo_data.get("post_id")
            post_url = f"https://www.facebook.com/{post_id}" if post_id else None

            logger.info(f"Published photo to Facebook page {page_id}: {photo_id}")

            return {
                "id": photo_id,
                "post_id": post_id,
                "post_url": post_url,
            }

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to publish photo: {e.response.text}")
            raise FacebookAPIError(f"Failed to publish photo: {e.response.text}")
        except Exception as e:
            logger.error(f"Error publishing photo: {e}")
            raise FacebookAPIError(f"Error publishing photo: {str(e)}")

    async def delete_post(
        self,
        post_id: str,
        page_access_token: str,
    ) -> bool:
        """
        Delete a post from a Facebook Page.

        Args:
            post_id: Facebook post ID
            page_access_token: Page-specific access token

        Returns:
            True if successfully deleted
        """
        try:
            response = await self.http_client.delete(
                f"{self.BASE_URL}/{post_id}",
                params={"access_token": page_access_token}
            )
            response.raise_for_status()

            logger.info(f"Deleted Facebook post: {post_id}")
            return True

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to delete post {post_id}: {e.response.text}")
            raise FacebookAPIError(f"Failed to delete post: {e.response.text}")
        except Exception as e:
            logger.error(f"Error deleting post: {e}")
            raise FacebookAPIError(f"Error deleting post: {str(e)}")

    async def get_post_engagement(
        self,
        post_id: str,
        page_access_token: str,
    ) -> Dict[str, int]:
        """
        Get engagement metrics for a post.

        Args:
            post_id: Facebook post ID
            page_access_token: Page-specific access token

        Returns:
            Engagement data with likes, comments, shares
        """
        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/{post_id}",
                params={
                    "access_token": page_access_token,
                    "fields": "likes.summary(true),comments.summary(true),shares"
                }
            )
            response.raise_for_status()
            post_data = response.json()

            engagement = {
                "likes": post_data.get("likes", {}).get("summary", {}).get("total_count", 0),
                "comments": post_data.get("comments", {}).get("summary", {}).get("total_count", 0),
                "shares": post_data.get("shares", {}).get("count", 0),
            }

            logger.info(f"Retrieved engagement for post {post_id}")
            return engagement

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get engagement for {post_id}: {e.response.text}")
            raise FacebookAPIError(f"Failed to get engagement: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting engagement: {e}")
            raise FacebookAPIError(f"Error getting engagement: {str(e)}")

    async def handle_oauth_callback(
        self,
        code: str,
        redirect_uri: str,
        state: str,
        user_id: str,
        db: AsyncIOMotorDatabase,
    ) -> List[Dict[str, Any]]:
        """
        Complete OAuth flow and save connected pages.

        Args:
            code: Authorization code from Facebook
            redirect_uri: OAuth redirect URI
            state: OAuth state parameter for validation
            user_id: User connecting the account
            db: Database instance

        Returns:
            List of connected page accounts
        """
        # Validate state
        if not self.oauth_service.state_manager.validate_state(state, user_id):
            raise FacebookAPIError("Invalid OAuth state parameter")

        # Exchange code for short-lived token
        token_data = await self.oauth_service.exchange_code_for_token(
            "facebook",
            code,
            redirect_uri
        )

        short_lived_token = token_data["access_token"]

        # Exchange for long-lived token
        long_lived_data = await self.exchange_for_long_lived_token(short_lived_token)
        long_lived_token = long_lived_data["access_token"]
        expires_in = long_lived_data.get("expires_in", 5184000)  # Default 60 days

        # Get user's pages
        pages = await self.get_user_pages(long_lived_token)

        connected_accounts = []

        # Save each page as a connected account
        for page in pages:
            page_id = page["id"]
            page_name = page["name"]
            page_access_token = page["access_token"]  # Page-specific token

            # Get detailed page info
            try:
                page_info = await self.get_page_info(page_id, page_access_token)
                profile_image_url = page_info.get("picture", {}).get("data", {}).get("url")
            except FacebookAPIError:
                profile_image_url = None

            # Save connected account
            account = await self.oauth_service.save_connected_account(
                user_id=user_id,
                platform="facebook",
                access_token=page_access_token,  # Save page token, not user token
                token_expires_in=expires_in,
                account_data={
                    "id": page_id,
                    "name": page_name,
                    "account_type": "page",
                    "profile_image_url": profile_image_url,
                    "scopes": ["pages_manage_posts", "pages_read_engagement"],
                },
            )

            connected_accounts.append({
                "id": str(account.id),
                "platform": "facebook",
                "account_name": page_name,
                "account_id": page_id,
                "profile_image_url": profile_image_url,
            })

        logger.info(f"Connected {len(connected_accounts)} Facebook pages for user {user_id}")
        return connected_accounts


# Singleton instance
_facebook_service: Optional[FacebookService] = None


def get_facebook_service(oauth_service: OAuthService) -> FacebookService:
    """Get or create Facebook service singleton."""
    global _facebook_service

    if _facebook_service is None:
        _facebook_service = FacebookService(oauth_service)

    return _facebook_service
