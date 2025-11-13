# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""PostHog Analytics Service for product analytics and user behavior tracking."""
import logging
from typing import Optional, Dict, Any
from posthog import Posthog

from app.core.config import settings

logger = logging.getLogger(__name__)


class AnalyticsService:
    """
    Service for tracking user behavior and product analytics via PostHog.

    Features:
    - User identification with properties
    - Event tracking with custom properties
    - Funnel progression tracking
    - Feature flag evaluation
    - Graceful degradation (works without PostHog configured)
    """

    def __init__(self):
        """Initialize PostHog client."""
        self._client: Optional[Posthog] = None
        self._enabled = False

        if settings.POSTHOG_API_KEY:
            try:
                self._client = Posthog(
                    api_key=settings.POSTHOG_API_KEY,
                    host=settings.POSTHOG_HOST,
                    debug=settings.ENVIRONMENT == "development",
                    disabled=settings.ENVIRONMENT == "test",  # Disable in tests
                )
                self._enabled = True
                logger.info(
                    f"PostHog initialized",
                    extra={
                        "host": settings.POSTHOG_HOST,
                        "environment": settings.ENVIRONMENT,
                    }
                )
            except Exception as e:
                logger.error(f"Failed to initialize PostHog: {e}", exc_info=True)
        else:
            logger.info("PostHog API key not configured, analytics disabled")

    def identify(
        self,
        user_id: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Identify a user with properties.

        Sets user properties that persist across sessions. Use for:
        - User registration
        - Profile updates
        - Plan changes

        Args:
            user_id: Unique user identifier
            properties: User properties (email, name, plan, etc.)
                       Note: email should be redacted in production for privacy

        Example:
            analytics_service.identify(
                user_id="user123",
                properties={
                    "email": "user@example.com",  # Redact in production
                    "plan": "pro",
                    "signup_source": "organic",
                    "created_at": "2025-11-12T10:00:00Z",
                }
            )
        """
        if not self._enabled or not self._client:
            return

        try:
            # Redact email in production for privacy
            if properties and "email" in properties and settings.ENVIRONMENT == "production":
                email = properties["email"]
                local, domain = email.split("@") if "@" in email else (email, "")
                properties["email"] = f"{local[:2]}***@{domain}" if len(local) >= 2 else "***@***"

            self._client.identify(
                distinct_id=user_id,
                properties=properties or {}
            )
            logger.debug(f"Identified user: {user_id}", extra={"properties": properties})
        except Exception as e:
            logger.error(f"Failed to identify user {user_id}: {e}", exc_info=True)

    def track(
        self,
        user_id: str,
        event: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Track an event for a user.

        Args:
            user_id: User identifier
            event: Event name (e.g., "post_generated", "user_signed_up")
            properties: Event properties (metadata, context)

        Example:
            analytics_service.track(
                user_id="user123",
                event="post_generated",
                properties={
                    "word_count": 1500,
                    "duration_seconds": 12.5,
                    "sources_count": 3,
                    "plan": "pro",
                }
            )
        """
        if not self._enabled or not self._client:
            return

        try:
            self._client.capture(
                distinct_id=user_id,
                event=event,
                properties=properties or {}
            )
            logger.debug(
                f"Tracked event: {event}",
                extra={"user_id": user_id, "properties": properties}
            )
        except Exception as e:
            logger.error(
                f"Failed to track event {event} for user {user_id}: {e}",
                exc_info=True
            )

    def track_funnel_step(
        self,
        user_id: str,
        funnel: str,
        step: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Track funnel progression.

        Use for tracking multi-step flows like:
        - Activation: signup → project → source → first_post
        - Onboarding: welcome → tutorial → first_action
        - Upgrade: pricing_viewed → checkout → payment

        Args:
            user_id: User identifier
            funnel: Funnel name (e.g., "activation", "onboarding")
            step: Current step (e.g., "project_created", "source_uploaded")
            properties: Additional context

        Example:
            analytics_service.track_funnel_step(
                user_id="user123",
                funnel="activation",
                step="first_post_generated",
                properties={"time_since_signup_minutes": 15}
            )
        """
        event_properties = {
            "funnel": funnel,
            "step": step,
            **(properties or {})
        }

        self.track(
            user_id=user_id,
            event=f"{funnel}_{step}",
            properties=event_properties
        )

    def is_feature_enabled(
        self,
        user_id: str,
        feature_flag: str,
        default: bool = False
    ) -> bool:
        """
        Check if a feature flag is enabled for a user.

        Use for:
        - A/B testing
        - Gradual rollouts
        - Beta features

        Args:
            user_id: User identifier
            feature_flag: Feature flag key
            default: Default value if PostHog is disabled

        Returns:
            True if feature enabled, False otherwise

        Example:
            if analytics_service.is_feature_enabled("user123", "new_editor"):
                # Show new editor
                pass
        """
        if not self._enabled or not self._client:
            return default

        try:
            return self._client.is_feature_enabled(feature_flag, user_id) or default
        except Exception as e:
            logger.error(
                f"Failed to check feature flag {feature_flag} for user {user_id}: {e}",
                exc_info=True
            )
            return default

    def alias(self, old_id: str, new_id: str) -> None:
        """
        Alias an anonymous user to an identified user.

        Use when:
        - User signs up (anonymous → authenticated)
        - Merging user identities

        Args:
            old_id: Previous identifier (e.g., anonymous session ID)
            new_id: New identifier (e.g., user database ID)

        Example:
            # On signup
            analytics_service.alias(
                old_id=session_id,  # Anonymous session
                new_id=user.id      # User database ID
            )
        """
        if not self._enabled or not self._client:
            return

        try:
            self._client.alias(old_id, new_id)
            logger.debug(f"Aliased {old_id} to {new_id}")
        except Exception as e:
            logger.error(f"Failed to alias {old_id} to {new_id}: {e}", exc_info=True)

    def flush(self) -> None:
        """
        Flush pending events immediately.

        Use when:
        - Application shutdown
        - Critical events that must be sent immediately
        - Testing
        """
        if not self._enabled or not self._client:
            return

        try:
            self._client.flush()
            logger.debug("Flushed PostHog events")
        except Exception as e:
            logger.error(f"Failed to flush PostHog events: {e}", exc_info=True)

    def shutdown(self) -> None:
        """Shutdown PostHog client and flush remaining events."""
        if not self._enabled or not self._client:
            return

        try:
            self._client.shutdown()
            logger.info("PostHog client shut down")
        except Exception as e:
            logger.error(f"Failed to shut down PostHog client: {e}", exc_info=True)


# Global analytics service instance
analytics_service = AnalyticsService()
