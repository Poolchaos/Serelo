# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Post link validation service for validating all links in generated content.

Provides post-level link health tracking and validation status.
"""
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional
from bson import ObjectId

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.linking.link_extractor import extract_links_from_markdown, ExtractedLink
from app.services.link_validation_service import LinkValidationService

logger = logging.getLogger(__name__)


class LinkValidationResult:
    """Validation result for a single link."""

    def __init__(
        self,
        url: str,
        anchor_text: str,
        position: int,
        valid: bool,
        status_code: Optional[int] = None,
        effective_url: Optional[str] = None,
        error_message: Optional[str] = None,
        is_external: bool = True,
    ):
        self.url = url
        self.anchor_text = anchor_text
        self.position = position
        self.valid = valid
        self.status_code = status_code
        self.effective_url = effective_url
        self.error_message = error_message
        self.validated_at = datetime.utcnow()
        self.is_external = is_external

    def to_dict(self) -> dict:
        """Convert to dictionary for storage/API."""
        return {
            "url": self.url,
            "anchorText": self.anchor_text,
            "position": self.position,
            "valid": self.valid,
            "statusCode": self.status_code,
            "effectiveUrl": self.effective_url,
            "errorMessage": self.error_message,
            "validatedAt": self.validated_at.isoformat(),
            "isExternal": self.is_external,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LinkValidationResult":
        """Create from dictionary."""
        result = cls(
            url=data.get("url", ""),
            anchor_text=data.get("anchorText", ""),
            position=data.get("position", 0),
            valid=data.get("valid", False),
            status_code=data.get("statusCode"),
            effective_url=data.get("effectiveUrl"),
            error_message=data.get("errorMessage"),
            is_external=data.get("isExternal", True),
        )
        if "validatedAt" in data:
            try:
                result.validated_at = datetime.fromisoformat(data["validatedAt"].replace("Z", "+00:00"))
            except (ValueError, TypeError):
                pass
        return result


class PostLinkHealth:
    """Aggregated link health status for a post."""

    def __init__(self):
        self.total_links: int = 0
        self.valid_links: int = 0
        self.broken_links: int = 0
        self.unchecked_links: int = 0
        self.last_validated: Optional[datetime] = None
        self.validation_results: List[LinkValidationResult] = []

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "totalLinks": self.total_links,
            "validLinks": self.valid_links,
            "brokenLinks": self.broken_links,
            "uncheckedLinks": self.unchecked_links,
            "lastValidated": self.last_validated.isoformat() if self.last_validated else None,
            "validationResults": [r.to_dict() for r in self.validation_results],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PostLinkHealth":
        """Create from dictionary."""
        health = cls()
        health.total_links = data.get("totalLinks", 0)
        health.valid_links = data.get("validLinks", 0)
        health.broken_links = data.get("brokenLinks", 0)
        health.unchecked_links = data.get("uncheckedLinks", 0)

        if data.get("lastValidated"):
            try:
                health.last_validated = datetime.fromisoformat(
                    data["lastValidated"].replace("Z", "+00:00")
                )
            except (ValueError, TypeError):
                pass

        health.validation_results = [
            LinkValidationResult.from_dict(r)
            for r in data.get("validationResults", [])
        ]
        return health


class PostLinkValidationService:
    """Service for validating links within post content."""

    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize with database connection."""
        self.db = db
        self.link_validator = LinkValidationService(db)
        # Max concurrent validations to avoid overwhelming external sites
        self.max_concurrent = 5

    async def validate_post_links(
        self,
        post_id: str,
        force_recheck: bool = False,
    ) -> PostLinkHealth:
        """
        Validate all links in a post's content.

        Extracts links from post body, validates each URL, and stores results.
        Uses caching unless force_recheck is True.

        Args:
            post_id: MongoDB ObjectId string of the post
            force_recheck: Bypass cache and re-validate all links

        Returns:
            PostLinkHealth with validation summary and results

        Raises:
            ValueError: If post not found
        """
        # Get post from database
        post = await self.db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            raise ValueError(f"Post not found: {post_id}")

        # Get content from post (prefer bodyMd, fall back to bodyHtml)
        content = post.get("bodyMd") or post.get("bodyHtml", "")
        if not content:
            # No content to validate
            health = PostLinkHealth()
            await self._save_link_health(post_id, health)
            return health

        # Extract links from content
        extracted_links = extract_links_from_markdown(content)

        if not extracted_links:
            health = PostLinkHealth()
            health.total_links = 0
            await self._save_link_health(post_id, health)
            return health

        # Validate links with concurrency limit
        validation_results = await self._validate_links_batch(
            extracted_links,
            force_recheck
        )

        # Build health summary
        health = PostLinkHealth()
        health.total_links = len(validation_results)
        health.valid_links = sum(1 for r in validation_results if r.valid)
        health.broken_links = sum(1 for r in validation_results if not r.valid)
        health.unchecked_links = 0  # All checked
        health.last_validated = datetime.utcnow()
        health.validation_results = validation_results

        # Save to post document
        await self._save_link_health(post_id, health)

        logger.info(
            f"Post {post_id} link validation: {health.valid_links} valid, "
            f"{health.broken_links} broken out of {health.total_links} total"
        )

        return health

    async def _validate_links_batch(
        self,
        links: List[ExtractedLink],
        force_recheck: bool,
    ) -> List[LinkValidationResult]:
        """
        Validate a batch of links with concurrency limit.

        Args:
            links: List of extracted links to validate
            force_recheck: Bypass cache

        Returns:
            List of validation results
        """
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def validate_with_semaphore(link: ExtractedLink) -> LinkValidationResult:
            async with semaphore:
                return await self._validate_single_link(link, force_recheck)

        tasks = [validate_with_semaphore(link) for link in links]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to failed results
        validated = []
        for link, result in zip(links, results):
            if isinstance(result, Exception):
                validated.append(LinkValidationResult(
                    url=link.url,
                    anchor_text=link.anchor_text,
                    position=link.position,
                    valid=False,
                    error_message=f"Validation error: {str(result)}",
                    is_external=link.is_external,
                ))
            else:
                validated.append(result)

        return validated

    async def _validate_single_link(
        self,
        link: ExtractedLink,
        force_recheck: bool,
    ) -> LinkValidationResult:
        """
        Validate a single link using LinkValidationService.

        Args:
            link: Extracted link to validate
            force_recheck: Bypass cache

        Returns:
            Validation result
        """
        try:
            # Use existing validation service
            result = await self.link_validator.validate_url(
                link.url,
                force_recheck=force_recheck
            )

            return LinkValidationResult(
                url=link.url,
                anchor_text=link.anchor_text,
                position=link.position,
                valid=result.get("valid", False),
                status_code=result.get("status_code"),
                effective_url=result.get("effective_url"),
                error_message=result.get("error_message"),
                is_external=link.is_external,
            )
        except Exception as e:
            logger.warning(f"Failed to validate {link.url}: {e}")
            return LinkValidationResult(
                url=link.url,
                anchor_text=link.anchor_text,
                position=link.position,
                valid=False,
                error_message=str(e),
                is_external=link.is_external,
            )

    async def _save_link_health(self, post_id: str, health: PostLinkHealth) -> None:
        """Save link health to post document."""
        await self.db.posts.update_one(
            {"_id": ObjectId(post_id)},
            {
                "$set": {
                    "linkHealth": health.to_dict(),
                    "updatedAt": datetime.utcnow(),
                }
            }
        )

    async def get_cached_health(self, post_id: str) -> Optional[PostLinkHealth]:
        """
        Get cached link health from post document.

        Args:
            post_id: MongoDB ObjectId string

        Returns:
            PostLinkHealth if cached, None otherwise
        """
        post = await self.db.posts.find_one(
            {"_id": ObjectId(post_id)},
            {"linkHealth": 1}
        )

        if not post or "linkHealth" not in post:
            return None

        return PostLinkHealth.from_dict(post["linkHealth"])

    async def get_broken_links_only(self, post_id: str) -> List[LinkValidationResult]:
        """
        Get only the broken links from cached health.

        Args:
            post_id: MongoDB ObjectId string

        Returns:
            List of broken link validation results
        """
        health = await self.get_cached_health(post_id)
        if not health:
            return []

        return [r for r in health.validation_results if not r.valid]


async def get_post_link_validation_service(
    db: AsyncIOMotorDatabase
) -> PostLinkValidationService:
    """Factory function for PostLinkValidationService."""
    return PostLinkValidationService(db)
