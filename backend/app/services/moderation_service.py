# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Content Moderation Service

Provides input and output moderation using OpenAI Moderation API.
Implements safety checks to prevent harmful content generation.
"""
import os
from typing import Dict, List, Optional
from openai import AsyncOpenAI
import logging

logger = logging.getLogger(__name__)


# Import audit logging (deferred to avoid circular imports)
def get_audit_service():
    """Lazy import of audit service to avoid circular dependency"""
    from app.services.audit_log_service import get_audit_log_service, AuditEventType, AuditAction
    return get_audit_log_service(), AuditEventType, AuditAction


class ModerationResult:
    """Result from content moderation check."""

    def __init__(self, flagged: bool, categories: Dict[str, bool], category_scores: Dict[str, float], decision: str):
        self.flagged = flagged
        self.categories = categories
        self.category_scores = category_scores
        self.decision = decision  # "allow", "block", "review"

    def get_flagged_categories(self) -> List[str]:
        """Return list of categories that were flagged."""
        return [cat for cat, flagged in self.categories.items() if flagged]

    def __repr__(self):
        return f"ModerationResult(flagged={self.flagged}, decision={self.decision}, categories={self.get_flagged_categories()})"


class ModerationService:
    """Service for content moderation using OpenAI Moderation API."""

    # Moderation categories from OpenAI
    MODERATION_CATEGORIES = [
        "sexual",
        "hate",
        "harassment",
        "self-harm",
        "sexual/minors",
        "hate/threatening",
        "violence/graphic",
        "self-harm/intent",
        "self-harm/instructions",
        "harassment/threatening",
        "violence",
    ]

    def __init__(self):
        """Initialize moderation service with OpenAI client."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not set - moderation service will fail")

        self.client = AsyncOpenAI(api_key=api_key)

        # Feature flags (RT-16: defaults to enabled in production, monitor_only=false)
        self.input_moderation_enabled = os.getenv("TANDS_MODERATION_INPUT", "true").lower() == "true"
        self.output_moderation_enabled = os.getenv("TANDS_MODERATION_OUTPUT", "true").lower() == "true"
        self.monitor_only = os.getenv("TANDS_MODERATION_MONITOR_ONLY", "false").lower() == "true"

        logger.info(f"ModerationService initialized: input={self.input_moderation_enabled}, output={self.output_moderation_enabled}, monitor_only={self.monitor_only}")

    async def check_content(self, text: str) -> ModerationResult:
        """
        Check if text violates content policy using OpenAI Moderation API.

        Args:
            text: Content to check

        Returns:
            ModerationResult with flagged status and categories

        Raises:
            Exception: If API call fails
        """
        try:
            response = await self.client.moderations.create(input=text)
            result = response.results[0]

            # Determine decision based on flags
            decision = "block" if result.flagged else "allow"

            # In monitor-only mode, always allow but log the decision
            if self.monitor_only and result.flagged:
                decision = "allow"  # Don't block in monitor mode
                logger.warning(f"[MONITOR-ONLY] Would have blocked content. Categories: {[cat for cat, val in result.categories.model_dump().items() if val]}")

            return ModerationResult(
                flagged=result.flagged,
                categories=result.categories.model_dump(),
                category_scores=result.category_scores.model_dump(),
                decision=decision
            )

        except Exception as e:
            logger.error(f"Moderation API error: {e}")
            # Fail open - allow content if moderation fails to avoid blocking legitimate users
            logger.warning("Moderation check failed - allowing content (fail-open policy)")
            return ModerationResult(
                flagged=False,
                categories={},
                category_scores={},
                decision="allow"
            )

    async def check_generation_input(
        self,
        topic: str,
        custom_instructions: Optional[str] = None,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> ModerationResult:
        """
        Check user input before sending to LLM.

        Args:
            topic: Post topic/title
            custom_instructions: Optional custom instructions from user
            user_id: User ID for audit logging
            ip_address: IP address for audit logging

        Returns:
            ModerationResult indicating if input should be blocked
        """
        if not self.input_moderation_enabled:
            logger.debug("Input moderation disabled - skipping check")
            return ModerationResult(
                flagged=False,
                categories={},
                category_scores={},
                decision="allow"
            )

        # Combine topic and instructions for moderation
        combined_text = topic
        if custom_instructions:
            combined_text += f"\n\n{custom_instructions}"

        logger.info(f"Checking input moderation for topic: {topic[:50]}...")
        result = await self.check_content(combined_text)

        if result.flagged:
            logger.warning(f"Input FLAGGED: categories={result.get_flagged_categories()}, decision={result.decision}")
        else:
            logger.debug(f"Input ALLOWED: no policy violations detected")

        # Audit log the decision
        try:
            audit_service, AuditEventType, AuditAction = get_audit_service()

            action = AuditAction.MONITOR if self.monitor_only else (
                AuditAction.BLOCK if result.flagged else AuditAction.ALLOW
            )

            await audit_service.log_event(
                event_type=AuditEventType.MODERATION_INPUT,
                action=action,
                user_id=user_id,
                ip_address=ip_address,
                metadata={
                    "topic": topic[:200],  # Truncate for storage
                    "has_custom_instructions": custom_instructions is not None,
                    "flagged": result.flagged,
                    "flagged_categories": result.get_flagged_categories(),
                    "category_scores": result.category_scores,
                    "monitor_only": self.monitor_only
                }
            )
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            # Don't fail the moderation check due to audit logging failure

        return result

    async def check_generation_output(
        self,
        content: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> ModerationResult:
        """
        Check LLM output before saving to database.

        Args:
            content: Generated content (HTML/Markdown)
            user_id: User ID for audit logging
            ip_address: IP address for audit logging

        Returns:
            ModerationResult indicating if output should be blocked
        """
        if not self.output_moderation_enabled:
            logger.debug("Output moderation disabled - skipping check")
            return ModerationResult(
                flagged=False,
                categories={},
                category_scores={},
                decision="allow"
            )

        logger.info(f"Checking output moderation for content ({len(content)} chars)...")
        result = await self.check_content(content)

        if result.flagged:
            logger.error(f"Output FLAGGED: categories={result.get_flagged_categories()}, decision={result.decision}")
        else:
            logger.debug(f"Output ALLOWED: no policy violations detected")

        # Audit log the decision
        try:
            audit_service, AuditEventType, AuditAction = get_audit_service()

            action = AuditAction.MONITOR if self.monitor_only else (
                AuditAction.BLOCK if result.flagged else AuditAction.ALLOW
            )

            await audit_service.log_event(
                event_type=AuditEventType.MODERATION_OUTPUT,
                action=action,
                user_id=user_id,
                ip_address=ip_address,
                metadata={
                    "content_length": len(content),
                    "content_preview": content[:500],  # First 500 chars for review
                    "flagged": result.flagged,
                    "flagged_categories": result.get_flagged_categories(),
                    "category_scores": result.category_scores,
                    "monitor_only": self.monitor_only
                }
            )
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            # Don't fail the moderation check due to audit logging failure

        return result

    def get_user_friendly_error_message(self, result: ModerationResult) -> str:
        """
        Generate user-friendly error message for blocked content.

        Args:
            result: ModerationResult from check

        Returns:
            User-friendly error message
        """
        if not result.flagged:
            return ""

        # Generic message that doesn't expose specific categories (privacy)
        return (
            "Your request couldn't be completed because it may violate our Acceptable Use Policy. "
            "Please review our content guidelines and try again with a different topic. "
            "If you believe this is an error, please contact support@serelo.co.za."
        )


# Singleton instance
_moderation_service: Optional[ModerationService] = None


def get_moderation_service() -> ModerationService:
    """Get or create moderation service singleton."""
    global _moderation_service
    if _moderation_service is None:
        _moderation_service = ModerationService()
    return _moderation_service
