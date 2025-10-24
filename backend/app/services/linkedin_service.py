# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
LinkedIn API Integration

Provides OAuth authentication and publishing capabilities for LinkedIn profiles and pages.

Features:
- OAuth 2.0 authentication for LinkedIn
- Profile and Organization Page support
- UGC Posts API for content publishing
- Rich media posts with articles and images
- LinkedIn API v2 support

References:
- LinkedIn API: https://docs.microsoft.com/en-us/linkedin/
- UGC Posts: https://docs.microsoft.com/en-us/linkedin/marketing/integrations/community-management/shares/ugc-post-api
- OAuth 2.0: https://docs.microsoft.com/en-us/linkedin/shared/authentication/authentication
"""

import os
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.oauth_service import OAuthService


logger = logging.getLogger(__name__)


class LinkedInAPIError(Exception):
    """Exception raised for LinkedIn API errors."""
    pass


class LinkedInService:
    """
    LinkedIn API service for profile/page management and publishing.
    """

    BASE_URL = "https://api.linkedin.com/v2"

    def __init__(self, oauth_service: OAuthService):
        """
        Initialize LinkedIn service.

        Args:
            oauth_service: OAuth service for token management
        """
        self.oauth_service = oauth_service
        self.http_client = httpx.AsyncClient(timeout=30.0)

    async def get_user_profile(self, access_token: str) -> Dict[str, Any]:
        """
        Get user's LinkedIn profile information using OpenID Connect.

        Args:
            access_token: LinkedIn access token

        Returns:
            Profile data dictionary
        """
        try:
            # Use OpenID Connect userinfo endpoint
            response = await self.http_client.get(
                f"{self.BASE_URL}/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            profile = response.json()

            logger.info(f"Retrieved LinkedIn profile: {profile.get('name')} ({profile.get('sub')})")
            return profile

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get LinkedIn profile: {e.response.text}")
            raise LinkedInAPIError(f"Failed to retrieve profile: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting LinkedIn profile: {e}")
            raise LinkedInAPIError(f"Error retrieving profile: {str(e)}")

    async def get_organization_access_control(
        self,
        access_token: str,
        person_urn: str,
    ) -> List[Dict[str, Any]]:
        """
        Get organizations the user can post on behalf of.

        Args:
            access_token: LinkedIn access token
            person_urn: Person URN (urn:li:person:{id})

        Returns:
            List of organization access data
        """
        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/organizationAcls",
                headers={"Authorization": f"Bearer {access_token}"},
                params={
                    "q": "roleAssignee",
                    "role": "ADMINISTRATOR",
                    "state": "APPROVED",
                }
            )
            response.raise_for_status()
            data = response.json()

            orgs = data.get("elements", [])
            logger.info(f"Retrieved {len(orgs)} LinkedIn organizations")
            return orgs

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get organization access: {e.response.text}")
            raise LinkedInAPIError(f"Failed to get organizations: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting organizations: {e}")
            raise LinkedInAPIError(f"Error getting organizations: {str(e)}")

    async def get_organization_name(
        self,
        access_token: str,
        org_urn: str,
    ) -> str:
        """
        Get organization name from LinkedIn API.

        Args:
            access_token: LinkedIn access token
            org_urn: Organization URN (urn:li:organization:{id})

        Returns:
            Organization name or generic fallback
        """
        try:
            # Extract org ID from URN
            org_id = org_urn.split(":")[-1]

            response = await self.http_client.get(
                f"{self.BASE_URL}/organizations/{org_id}",
                headers={"Authorization": f"Bearer {access_token}"},
                params={"projection": "(localizedName)"}
            )
            response.raise_for_status()
            data = response.json()

            org_name = data.get("localizedName", f"Organization {org_id}")
            logger.info(f"Retrieved organization name: {org_name}")
            return org_name

        except httpx.HTTPStatusError as e:
            logger.warning(f"Failed to get organization name for {org_urn}: {e.response.text}")
            # Return generic name as fallback
            org_id = org_urn.split(":")[-1]
            return f"Organization {org_id}"
        except Exception as e:
            logger.warning(f"Error getting organization name: {e}")
            org_id = org_urn.split(":")[-1]
            return f"Organization {org_id}"

    async def publish_ugc_post(
        self,
        access_token: str,
        author_urn: str,
        text: str,
        link_url: Optional[str] = None,
        link_title: Optional[str] = None,
        link_description: Optional[str] = None,
        image_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Publish a UGC (User Generated Content) post to LinkedIn.

        Args:
            access_token: LinkedIn access token
            author_urn: Author URN (person or organization)
            text: Post text content
            link_url: Optional URL to share
            link_title: Optional link title
            link_description: Optional link description
            image_url: Optional image URL

        Returns:
            Post data with id and post_url
        """
        # Build post payload
        post_data = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text
                    },
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }

        # Add article/link if provided
        if link_url:
            post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "ARTICLE"
            post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [{
                "status": "READY",
                "originalUrl": link_url,
                "title": {
                    "text": link_title or "Link"
                },
                "description": {
                    "text": link_description or ""
                }
            }]

        # Add image if provided
        elif image_url:
            post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "IMAGE"
            post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [{
                "status": "READY",
                "originalUrl": image_url,
            }]

        try:
            response = await self.http_client.post(
                f"{self.BASE_URL}/ugcPosts",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                    "X-Restli-Protocol-Version": "2.0.0",
                },
                json=post_data
            )
            response.raise_for_status()
            result = response.json()

            post_id = result.get("id")
            # LinkedIn URN format: urn:li:share:{id}
            # Convert to public URL
            share_id = post_id.split(":")[-1] if post_id else None
            post_url = f"https://www.linkedin.com/feed/update/{post_id}" if post_id else None

            logger.info(f"Published LinkedIn post: {post_id}")

            return {
                "id": post_id,
                "post_url": post_url,
            }

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to publish LinkedIn post: {e.response.text}")
            raise LinkedInAPIError(f"Failed to publish post: {e.response.text}")
        except Exception as e:
            logger.error(f"Error publishing LinkedIn post: {e}")
            raise LinkedInAPIError(f"Error publishing post: {str(e)}")

    async def delete_ugc_post(
        self,
        access_token: str,
        post_urn: str,
    ) -> bool:
        """
        Delete a UGC post from LinkedIn.

        Args:
            access_token: LinkedIn access token
            post_urn: Post URN (urn:li:share:{id})

        Returns:
            True if successfully deleted
        """
        try:
            response = await self.http_client.delete(
                f"{self.BASE_URL}/ugcPosts/{post_urn}",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()

            logger.info(f"Deleted LinkedIn post: {post_urn}")
            return True

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to delete post {post_urn}: {e.response.text}")
            raise LinkedInAPIError(f"Failed to delete post: {e.response.text}")
        except Exception as e:
            logger.error(f"Error deleting post: {e}")
            raise LinkedInAPIError(f"Error deleting post: {str(e)}")

    async def get_post_statistics(
        self,
        access_token: str,
        post_urn: str,
    ) -> Dict[str, int]:
        """
        Get engagement statistics for a post.

        Args:
            access_token: LinkedIn access token
            post_urn: Post URN (urn:li:share:{id})

        Returns:
            Statistics with likes, comments, shares, impressions
        """
        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/socialActions/{post_urn}",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            stats = response.json()

            engagement = {
                "likes": stats.get("likesSummary", {}).get("totalLikes", 0),
                "comments": stats.get("commentsSummary", {}).get("totalComments", 0),
                "shares": stats.get("sharesSummary", {}).get("totalShares", 0),
                "impressions": stats.get("impressionCount", 0),
            }

            logger.info(f"Retrieved statistics for post {post_urn}")
            return engagement

        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to get statistics for {post_urn}: {e.response.text}")
            raise LinkedInAPIError(f"Failed to get statistics: {e.response.text}")
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            raise LinkedInAPIError(f"Error getting statistics: {str(e)}")

    async def fetch_available_destinations(
        self,
        code: str,
        redirect_uri: str,
        state: str,
        user_id: str,
    ) -> Dict[str, Any]:
        """
        Fetch available LinkedIn destinations without saving them.

        This allows users to choose which destination to connect
        following the "One Connection Action = One Billable Destination" principle.

        Args:
            code: Authorization code from LinkedIn
            redirect_uri: OAuth redirect URI
            state: OAuth state parameter for validation
            user_id: User connecting the account

        Returns:
            Dict with access_token, expires_in, and list of available destinations
        """
        # Validate state
        if not self.oauth_service.state_manager.validate_state(state, user_id):
            raise LinkedInAPIError("Invalid OAuth state parameter")

        # Exchange code for access token
        token_data = await self.oauth_service.exchange_code_for_token(
            "linkedin",
            code,
            redirect_uri
        )

        access_token = token_data["access_token"]
        expires_in = token_data.get("expires_in", 5184000)  # Default 60 days

        # Get user profile
        profile = await self.get_user_profile(access_token)

        # OpenID Connect returns 'sub' as the user ID and 'name' for full name
        person_id = profile["sub"]  # OpenID Connect user identifier
        person_urn = f"urn:li:person:{person_id}"
        profile_name = profile.get("name", "LinkedIn Profile")
        profile_picture = profile.get("picture")  # Optional profile picture URL

        destinations = []

        # Add personal profile as an option
        destinations.append({
            "destination_id": person_id,
            "destination_name": profile_name,
            "destination_type": "profile",
            "profile_image_url": profile_picture,
            "author_urn": person_urn,
            "scopes": ["openid", "profile", "w_member_social"],
        })

        # Get organization pages (if any)
        try:
            orgs = await self.get_organization_access_control(access_token, person_urn)

            for org in orgs:
                org_urn = org.get("organization")
                if not org_urn:
                    continue

                # Extract org ID from URN
                org_id = org_urn.split(":")[-1]

                # Fetch actual org name
                org_name = await self.get_organization_name(access_token, org_id)

                destinations.append({
                    "destination_id": org_id,
                    "destination_name": org_name,
                    "destination_type": "page",
                    "profile_image_url": None,  # Orgs don't have profile pics in our current flow
                    "author_urn": org_urn,
                    "scopes": ["w_organization_social"],
                })

        except LinkedInAPIError as e:
            logger.warning(f"Could not retrieve organizations: {e}")
            # Continue anyway with just personal profile

        logger.info(f"Fetched {len(destinations)} available LinkedIn destinations for user {user_id}")

        return {
            "access_token": access_token,
            "expires_in": expires_in,
            "destinations": destinations,
        }

    async def get_organization_name(self, access_token: str, org_id: str) -> str:
        """
        Fetch organization name from LinkedIn API.

        Args:
            access_token: LinkedIn access token
            org_id: Organization ID (numeric)

        Returns:
            Organization name
        """
        try:
            response = await self.http_client.get(
                f"{self.BASE_URL}/organizations/{org_id}",
                headers={"Authorization": f"Bearer {access_token}"},
                params={"projection": "(localizedName)"}
            )
            response.raise_for_status()
            data = response.json()

            org_name = data.get("localizedName", f"Organization {org_id}")
            logger.info(f"Retrieved organization name: {org_name}")
            return org_name

        except httpx.HTTPStatusError as e:
            logger.warning(f"Failed to get org name for {org_id}: {e.response.text}")
            return f"Organization {org_id}"
        except Exception as e:
            logger.warning(f"Error getting org name: {e}")
            return f"Organization {org_id}"

    async def handle_oauth_callback(
        self,
        code: str,
        redirect_uri: str,
        state: str,
        user_id: str,
        db: AsyncIOMotorDatabase,
    ) -> List[Dict[str, Any]]:
        """
        Complete OAuth flow and save connected LinkedIn account.

        DEPRECATED: This auto-connects ALL destinations. Use fetch_available_destinations()
        instead to implement granular destination control.

        Args:
            code: Authorization code from LinkedIn
            redirect_uri: OAuth redirect URI
            state: OAuth state parameter for validation
            user_id: User connecting the account
            db: Database instance

        Returns:
            List of connected LinkedIn accounts (profile + organizations)
        """
        # Validate state
        if not self.oauth_service.state_manager.validate_state(state, user_id):
            raise LinkedInAPIError("Invalid OAuth state parameter")

        # Exchange code for access token
        token_data = await self.oauth_service.exchange_code_for_token(
            "linkedin",
            code,
            redirect_uri
        )

        access_token = token_data["access_token"]
        expires_in = token_data.get("expires_in", 5184000)  # Default 60 days

        # Get user profile
        profile = await self.get_user_profile(access_token)

        # OpenID Connect returns 'sub' as the user ID and 'name' for full name
        person_id = profile["sub"]  # OpenID Connect user identifier
        person_urn = f"urn:li:person:{person_id}"
        profile_name = profile.get("name", "LinkedIn Profile")
        profile_picture = profile.get("picture")  # Optional profile picture URL

        connected_accounts = []

        # Save personal profile account
        personal_account = await self.oauth_service.save_connected_account(
            user_id=user_id,
            platform="linkedin",
            access_token=access_token,
            token_expires_in=expires_in,
            account_data={
                "id": person_id,
                "name": profile_name,
                "account_type": "profile",
                "profile_image_url": profile_picture,
                "scopes": ["openid", "profile", "w_member_social"],
                "author_urn": person_urn,
            },
        )

        connected_accounts.append({
            "id": str(personal_account.id),
            "platform": "linkedin",
            "account_name": profile_name,
            "account_id": person_id,
            "account_type": "profile",
        })

        # Get organization pages (if any)
        try:
            orgs = await self.get_organization_access_control(access_token, person_urn)

            for org in orgs:
                org_urn = org.get("organization")
                if not org_urn:
                    continue

                # Extract org ID from URN
                org_id = org_urn.split(":")[-1]
                org_name = await self.get_organization_name(access_token, org_id)

                # Save organization account
                org_account = await self.oauth_service.save_connected_account(
                    user_id=user_id,
                    platform="linkedin",
                    access_token=access_token,
                    token_expires_in=expires_in,
                    account_data={
                        "id": org_id,
                        "name": org_name,
                        "account_type": "page",
                        "scopes": ["w_organization_social"],
                        "author_urn": org_urn,
                    },
                )

                connected_accounts.append({
                    "id": str(org_account.id),
                    "platform": "linkedin",
                    "account_name": org_name,
                    "account_id": org_id,
                    "account_type": "page",
                })

        except LinkedInAPIError as e:
            logger.warning(f"Could not retrieve organizations: {e}")
            # Continue anyway with just personal profile

        logger.info(f"Connected {len(connected_accounts)} LinkedIn accounts for user {user_id}")
        return connected_accounts


# Singleton instance
_linkedin_service: Optional[LinkedInService] = None


def get_linkedin_service(oauth_service: OAuthService) -> LinkedInService:
    """Get or create LinkedIn service singleton."""
    global _linkedin_service

    if _linkedin_service is None:
        _linkedin_service = LinkedInService(oauth_service)

    return _linkedin_service
