# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Link validation service for checking URL validity and caching results."""
import asyncio
import ipaddress
import logging
import socket
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser

import aiohttp
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.link_check import LinkCheck

logger = logging.getLogger(__name__)

# Docker internal service names that should be unreachable via user input
_BLOCKED_HOSTNAMES = frozenset({
    "redis", "mongodb", "mongo", "minio", "api", "web", "worker",
    "celery", "flower", "rabbitmq", "postgres", "mysql", "elasticsearch",
    "kibana", "grafana", "prometheus", "internal", "metadata",
})


class LinkValidationService:
    """Service for validating external URLs with caching and robots.txt compliance."""

    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize the link validation service.

        Args:
            db: MongoDB database connection
        """
        self.db = db
        self.cache_duration = timedelta(days=7)  # Cache valid checks for 7 days
        self.timeout = aiohttp.ClientTimeout(total=10)  # 10 second timeout
        self.user_agent = "SereloBot/1.0 (+https://serelo.ai/bot)"
        self.max_redirects = 5

    async def validate_url(self, url: str, force_recheck: bool = False) -> Dict:
        """Validate a URL with caching and robots.txt compliance.

        Args:
            url: The URL to validate
            force_recheck: If True, bypass cache and recheck

        Returns:
            Dict with validation results:
            {
                "valid": bool,
                "status_code": int,
                "effective_url": str,  # Final URL after redirects
                "canonical_url": Optional[str],
                "is_robots_allowed": bool,
                "error_message": Optional[str],
                "cached": bool
            }
        """
        # Normalize URL
        normalized_url = self._normalize_url(url)

        # Check cache unless force_recheck
        if not force_recheck:
            cached_result = await self._get_cached_check(normalized_url)
            if cached_result:
                return cached_result

        # Perform validation
        result = await self._check_url(normalized_url)

        # Cache the result
        await self._cache_check(normalized_url, result)

        return result

    async def validate_multiple_urls(
        self, urls: list[str], force_recheck: bool = False
    ) -> Dict[str, Dict]:
        """Validate multiple URLs concurrently.

        Args:
            urls: List of URLs to validate
            force_recheck: If True, bypass cache

        Returns:
            Dict mapping URL to validation result
        """
        tasks = [self.validate_url(url, force_recheck) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Map results back to URLs
        url_results = {}
        for url, result in zip(urls, results):
            if isinstance(result, Exception):
                url_results[url] = {
                    "valid": False,
                    "error_message": str(result),
                    "cached": False,
                }
            else:
                url_results[url] = result

        return url_results

    def _is_ssrf_target(self, url: str) -> bool:
        """Check if a URL targets a private, loopback, or internal address.

        Resolves the hostname to an IP and checks against RFC 1918 / RFC 4193
        private ranges, loopback, link-local, and known Docker service names.

        Args:
            url: The URL to check.

        Returns:
            True if the URL is an SSRF target that should be blocked.
        """
        try:
            from urllib.parse import urlparse

            parsed = urlparse(url)
            hostname = parsed.hostname
            if not hostname:
                return True  # No hostname → block

            # Block known Docker / internal service names
            if hostname.lower() in _BLOCKED_HOSTNAMES:
                return True

            # Resolve hostname to IP(s)
            try:
                addr_infos = socket.getaddrinfo(hostname, None)
            except socket.gaierror:
                # Cannot resolve — allow (will fail at HTTP level anyway)
                return False

            for addr_info in addr_infos:
                ip_str = addr_info[4][0]
                try:
                    ip = ipaddress.ip_address(ip_str)
                except ValueError:
                    continue
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return True

            return False
        except Exception:
            # On any parsing error, block to be safe
            return True

    async def _check_url(self, url: str) -> Dict:
        """Perform actual URL checking.

        Args:
            url: Normalized URL to check

        Returns:
            Validation result dict
        """
        result = {
            "valid": False,
            "status_code": 0,
            "effective_url": url,
            "canonical_url": None,
            "is_robots_allowed": True,
            "error_message": None,
            "cached": False,
        }

        # RT-04 FIX: Block SSRF attempts before making any HTTP request
        if self._is_ssrf_target(url):
            result["error_message"] = "SSRF blocked: URL targets a private or internal address"
            logger.warning(f"SSRF attempt blocked: {url}")
            return result

        try:
            # Check robots.txt first
            is_allowed = await self._check_robots_txt(url)
            result["is_robots_allowed"] = is_allowed

            if not is_allowed:
                result["error_message"] = "Blocked by robots.txt"
                return result

            # Make HTTP request
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(
                    url,
                    headers={"User-Agent": self.user_agent},
                    allow_redirects=True,
                    max_redirects=self.max_redirects,
                    ssl=True,  # Verify SSL certificates
                ) as response:
                    result["status_code"] = response.status
                    result["effective_url"] = str(response.url)

                    # Check if final URL is different (redirects occurred)
                    if result["effective_url"] != url:
                        logger.info(
                            f"URL redirected: {url} -> {result['effective_url']}"
                        )
                        # RT-04: Also check redirect target for SSRF
                        if self._is_ssrf_target(result["effective_url"]):
                            result["valid"] = False
                            result["error_message"] = (
                                "SSRF blocked: redirect targets a private or internal address"
                            )
                            logger.warning(
                                f"SSRF redirect blocked: {url} -> {result['effective_url']}"
                            )
                            return result

                    # Extract canonical URL from HTML if present
                    if response.status == 200 and "text/html" in response.headers.get(
                        "content-type", ""
                    ):
                        canonical = await self._extract_canonical_url(response)
                        if canonical:
                            result["canonical_url"] = canonical

                    # Mark as valid for 2xx status codes
                    result["valid"] = 200 <= response.status < 300

                    if not result["valid"]:
                        result["error_message"] = (
                            f"HTTP {response.status}: {response.reason}"
                        )

        except aiohttp.ClientConnectorError as e:
            result["error_message"] = f"Connection error: {str(e)}"
            logger.warning(f"Connection error for {url}: {e}")

        except aiohttp.ClientSSLError as e:
            result["error_message"] = f"SSL certificate error: {str(e)}"
            logger.warning(f"SSL error for {url}: {e}")

        except asyncio.TimeoutError:
            result["error_message"] = "Request timeout (10s)"
            logger.warning(f"Timeout checking {url}")

        except aiohttp.TooManyRedirects:
            result["error_message"] = f"Too many redirects (max {self.max_redirects})"
            logger.warning(f"Too many redirects for {url}")

        except Exception as e:
            result["error_message"] = f"Unexpected error: {str(e)}"
            logger.error(f"Unexpected error checking {url}: {e}", exc_info=True)

        return result

    async def _check_robots_txt(self, url: str) -> bool:
        """Check if URL is allowed by robots.txt.

        Args:
            url: URL to check

        Returns:
            True if allowed, False if blocked
        """
        try:
            parsed = urlparse(url)
            robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

            # Fetch robots.txt
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(
                    robots_url,
                    headers={"User-Agent": self.user_agent},
                    ssl=False,  # Don't fail on SSL for robots.txt
                ) as response:
                    if response.status == 200:
                        robots_content = await response.text()

                        # Parse robots.txt
                        rp = RobotFileParser()
                        rp.parse(robots_content.splitlines())

                        # Check if our user agent can fetch the URL
                        return rp.can_fetch(self.user_agent, url)

                    # If robots.txt doesn't exist (404), assume allowed
                    return True

        except Exception as e:
            # If we can't check robots.txt, assume allowed (fail open)
            logger.debug(f"Could not check robots.txt for {url}: {e}")
            return True

    async def _extract_canonical_url(
        self, response: aiohttp.ClientResponse
    ) -> Optional[str]:
        """Extract canonical URL from HTML <link rel="canonical">.

        Args:
            response: HTTP response object

        Returns:
            Canonical URL if found, None otherwise
        """
        try:
            html = await response.text()

            # Simple regex to extract canonical URL
            # Note: This is basic - for production, consider using BeautifulSoup
            import re

            match = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', html)
            if match:
                canonical = match.group(1)

                # Resolve relative URLs
                if canonical.startswith("/"):
                    parsed = urlparse(str(response.url))
                    canonical = f"{parsed.scheme}://{parsed.netloc}{canonical}"

                return canonical

        except Exception as e:
            logger.debug(f"Could not extract canonical URL: {e}")

        return None

    async def _get_cached_check(self, url: str) -> Optional[Dict]:
        """Get cached link check result if valid.

        Args:
            url: Normalized URL

        Returns:
            Cached result dict or None
        """
        try:
            # Find cached check
            doc = await self.db.link_checks.find_one({"url": url})

            if doc:
                last_checked = doc.get("lastChecked")

                # Check if cache is still valid
                if last_checked and datetime.utcnow() - last_checked < self.cache_duration:
                    return {
                        "valid": doc.get("statusCode", 0) in range(200, 300),
                        "status_code": doc.get("statusCode", 0),
                        "effective_url": doc.get("effectiveUrl", url),
                        "canonical_url": doc.get("canonicalUrl"),
                        "is_robots_allowed": doc.get("isRobotsAllowed", True),
                        "error_message": doc.get("errorMessage"),
                        "cached": True,
                    }

        except Exception as e:
            logger.error(f"Error retrieving cached check for {url}: {e}")

        return None

    async def _cache_check(self, url: str, result: Dict) -> None:
        """Cache link check result.

        Args:
            url: Normalized URL
            result: Validation result dict
        """
        try:
            doc = {
                "url": url,
                "statusCode": result["status_code"],
                "effectiveUrl": result["effective_url"],
                "canonicalUrl": result.get("canonical_url"),
                "isRobotsAllowed": result["is_robots_allowed"],
                "errorMessage": result.get("error_message"),
                "lastChecked": datetime.utcnow(),
            }

            # Upsert (update if exists, insert if not)
            await self.db.link_checks.update_one(
                {"url": url}, {"$set": doc}, upsert=True
            )

        except Exception as e:
            logger.error(f"Error caching check for {url}: {e}")

    def _normalize_url(self, url: str) -> str:
        """Normalize URL for consistent caching.

        Args:
            url: Raw URL

        Returns:
            Normalized URL (lowercase domain, no trailing slash for paths, etc.)
        """
        parsed = urlparse(url)

        # Lowercase scheme and domain
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()

        # Remove default ports
        if netloc.endswith(":80") and scheme == "http":
            netloc = netloc[:-3]
        elif netloc.endswith(":443") and scheme == "https":
            netloc = netloc[:-4]

        # Remove trailing slash from path (unless it's just "/")
        path = parsed.path
        if path.endswith("/") and len(path) > 1:
            path = path[:-1]

        # Reconstruct URL
        normalized = f"{scheme}://{netloc}{path}"

        # Add query string and fragment if present
        if parsed.query:
            normalized += f"?{parsed.query}"
        if parsed.fragment:
            normalized += f"#{parsed.fragment}"

        return normalized


async def get_link_validation_service(db: AsyncIOMotorDatabase) -> LinkValidationService:
    """Factory function to get link validation service instance.

    Args:
        db: MongoDB database connection

    Returns:
        Configured LinkValidationService instance
    """
    return LinkValidationService(db)
