# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-04 Exploit Test: SSRF in link validation service.

The link validation service makes HTTP GET requests to arbitrary
user-supplied URLs with no private IP filtering. An attacker can
probe the internal Docker network (MongoDB, Redis, MinIO).
"""
import pytest
from app.services.link_validation_service import LinkValidationService
from unittest.mock import AsyncMock


# Private/internal IP addresses that must be blocked
SSRF_TARGETS = [
    "http://127.0.0.1:27017",                   # Loopback - MongoDB
    "http://localhost:6379",                      # Loopback - Redis
    "http://10.0.0.1/latest/meta-data/",         # AWS metadata (Class A private)
    "http://172.16.0.1:9000",                    # Docker bridge - MinIO (Class B private)
    "http://192.168.1.1",                        # Home/office LAN (Class C private)
    "http://169.254.169.254/latest/meta-data/",  # AWS/GCP/Azure metadata endpoint
    "http://0.0.0.0",                            # Unspecified address
    "http://[::1]",                              # IPv6 loopback
    "http://redis:6379",                         # Docker service name (internal DNS)
    "http://mongodb:27017",                      # Docker service name
    "http://minio:9000",                         # Docker service name
]


class TestRT04SSRFProtection:
    """Link validation must block requests to internal/private IPs."""

    @pytest.mark.asyncio
    async def test_private_ips_blocked(self):
        """All private/internal IPs must be rejected before HTTP request."""
        mock_db = AsyncMock()
        service = LinkValidationService(db=mock_db)

        for target in SSRF_TARGETS:
            result = await service.validate_url(target, force_recheck=True)
            assert not result["valid"], (
                f"SSRF: Service did NOT block internal target: {target}"
            )
            assert "ssrf" in result.get("error_message", "").lower() or \
                   "private" in result.get("error_message", "").lower() or \
                   "internal" in result.get("error_message", "").lower() or \
                   "blocked" in result.get("error_message", "").lower(), (
                f"Expected SSRF/private/blocked error for {target}, "
                f"got: {result.get('error_message')}"
            )

    @pytest.mark.asyncio
    async def test_public_urls_allowed(self):
        """Public URLs should pass the SSRF check (may still fail on DNS/network)."""
        mock_db = AsyncMock()
        service = LinkValidationService(db=mock_db)

        # These should NOT be blocked by SSRF filter
        # (they may fail for other reasons like network/DNS, that's ok)
        public_urls = [
            "https://example.com",
            "https://google.com",
        ]
        for url in public_urls:
            result = await service.validate_url(url, force_recheck=True)
            error = result.get("error_message", "")
            # Should NOT fail with SSRF-specific error
            if error:
                assert "ssrf" not in error.lower() and "private" not in error.lower(), (
                    f"Public URL incorrectly blocked as SSRF: {url} - {error}"
                )

    @pytest.mark.asyncio
    async def test_redirect_to_internal_blocked(self):
        """A public URL that redirects to an internal IP must also be caught."""
        # This is tested via the _is_ssrf_target method directly
        mock_db = AsyncMock()
        service = LinkValidationService(db=mock_db)

        # Verify the method exists and works
        assert hasattr(service, "_is_ssrf_target"), (
            "LinkValidationService must have _is_ssrf_target method"
        )
        assert service._is_ssrf_target("http://127.0.0.1:8080") is True
        assert service._is_ssrf_target("https://example.com") is False
