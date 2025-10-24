# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""OAuth redirect URI validation for security.

Protects against:
- Open redirect attacks
- OAuth token theft via malicious redirect
- CSRF attacks (with state parameter validation)

References:
- OWASP: https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html
- OAuth 2.0 Security: https://datatracker.ietf.org/doc/html/rfc6749#section-10.6
"""
import logging
import os
from typing import List, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class OAuthRedirectValidator:
    """Validates OAuth redirect URIs against a whitelist to prevent attacks."""

    def __init__(self):
        """Initialize with redirect URI whitelist from environment."""
        self.allowed_redirect_uris = self._load_whitelist()

    def _load_whitelist(self) -> List[str]:
        """Load allowed redirect URIs from environment variables.

        Returns:
            List of allowed redirect URI patterns
        """
        whitelist = []

        # Backend API endpoints (correct OAuth flow)
        base_url = os.getenv("BACKEND_URL", "http://localhost:8000")
        whitelist.extend([
            f"{base_url}/api/v1/social/auth/facebook/callback",
            f"{base_url}/api/v1/social/auth/linkedin/callback",
        ])

        # Production URLs
        prod_url = os.getenv("BACKEND_PROD_URL")
        if prod_url:
            whitelist.extend([
                f"{prod_url}/api/v1/social/auth/facebook/callback",
                f"{prod_url}/api/v1/social/auth/linkedin/callback",
            ])

        logger.info(f"OAuth redirect whitelist loaded with {len(whitelist)} entries")
        return whitelist

    def validate_redirect_uri(self, redirect_uri: str, platform: str) -> bool:
        """Validate a redirect URI against the whitelist.

        Args:
            redirect_uri: The redirect URI to validate
            platform: The OAuth platform (facebook, linkedin)

        Returns:
            True if redirect URI is valid, False otherwise
        """
        if not redirect_uri:
            logger.warning("Empty redirect URI provided")
            return False

        # Parse URI to validate structure
        try:
            parsed = urlparse(redirect_uri)

            # Must have scheme and netloc
            if not parsed.scheme or not parsed.netloc:
                logger.warning(f"Invalid redirect URI structure: {redirect_uri}")
                return False

            # Scheme must be http or https
            if parsed.scheme not in ["http", "https"]:
                logger.warning(f"Invalid redirect URI scheme: {parsed.scheme}")
                return False

        except Exception as e:
            logger.error(f"Failed to parse redirect URI: {e}")
            return False

        # Check against whitelist
        if redirect_uri in self.allowed_redirect_uris:
            return True

        # Check if it matches platform-specific pattern
        platform_lower = platform.lower()
        if any(f"/auth/{platform_lower}/callback" in uri and redirect_uri == uri
               for uri in self.allowed_redirect_uris):
            return True

        logger.warning(
            f"Redirect URI not in whitelist: {redirect_uri} "
            f"(platform: {platform})"
        )
        return False

    def get_default_redirect_uri(self, platform: str) -> str:
        """Get the default (correct) redirect URI for a platform.

        Args:
            platform: The OAuth platform (facebook, linkedin)

        Returns:
            Default redirect URI for the platform
        """
        base_url = os.getenv("BACKEND_URL", "http://localhost:8000")
        return f"{base_url}/api/v1/social/auth/{platform.lower()}/callback"

    def add_to_whitelist(self, redirect_uri: str) -> None:
        """Add a redirect URI to the whitelist (for testing/admin purposes).

        Args:
            redirect_uri: URI to add to whitelist
        """
        if redirect_uri not in self.allowed_redirect_uris:
            self.allowed_redirect_uris.append(redirect_uri)
            logger.info(f"Added redirect URI to whitelist: {redirect_uri}")


# Global validator instance
_validator: Optional[OAuthRedirectValidator] = None


def get_redirect_validator() -> OAuthRedirectValidator:
    """Get the global OAuth redirect validator instance.

    Returns:
        OAuthRedirectValidator singleton
    """
    global _validator
    if _validator is None:
        _validator = OAuthRedirectValidator()
    return _validator
