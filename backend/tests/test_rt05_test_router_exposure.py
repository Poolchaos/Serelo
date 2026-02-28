# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-05 Exploit Test: Test router exposed in production.

The test router (seed-post, cleanup) must ONLY be registered when
ENVIRONMENT != "production".
"""
import pytest


class TestRT05TestRouterExposure:
    """Test utilities must be guarded by environment check."""

    def test_test_routes_present_in_dev(self):
        """In development, seed-post and cleanup routes must be registered."""
        from app.main import app

        route_paths = [r.path for r in app.routes if hasattr(r, "path")]

        assert "/api/v1/test/seed-post" in route_paths, (
            "seed-post route not found - test utilities should be available in dev"
        )
        assert "/api/v1/test/cleanup/{post_id}" in route_paths, (
            "cleanup route not found - test utilities should be available in dev"
        )

    def test_test_router_guarded_by_environment(self):
        """The include_router call for test.router must be inside an env check."""
        import inspect
        import app.main as main_mod

        source = inspect.getsource(main_mod)

        # The test router registration must be inside a non-production guard
        lines = source.split("\n")
        test_router_line = None
        for i, line in enumerate(lines):
            if "test.router" in line and "include_router" in line:
                test_router_line = i
                break

        assert test_router_line is not None, "test.router include_router not found"

        # Check that there's an environment guard before this line
        guard_found = False
        for j in range(test_router_line - 1, max(test_router_line - 5, -1), -1):
            if j >= 0 and "ENVIRONMENT" in lines[j] and "production" in lines[j]:
                guard_found = True
                break

        assert guard_found, (
            "test.router is NOT guarded by ENVIRONMENT check! "
            "It must be wrapped in: if settings.ENVIRONMENT != 'production':"
        )
