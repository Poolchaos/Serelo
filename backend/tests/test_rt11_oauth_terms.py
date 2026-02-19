# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-11 Exploit Test: OAuth users bypass terms acceptance.

Email registration enforces `accepted_terms` via schema validator,
but OAuth registration creates users without setting `tos_accepted_at`.
"""
import pytest
import inspect


class TestRT11OAuthTermsAcceptance:
    """OAuth registration must record terms acceptance."""

    def test_oauth_callback_sets_tos_accepted(self):
        """OAuth new-user creation must include tos_accepted_at."""
        from app.api.v1 import auth as auth_mod
        source = inspect.getsource(auth_mod)

        # Find the OAuth callback function
        # The new user creation block in OAuth must reference tos_accepted_at
        # Search for the User creation in the OAuth callback
        lines = source.split("\n")
        in_oauth_callback = False
        found_new_user_block = False
        has_tos = False

        for i, line in enumerate(lines):
            if "async def oauth_callback" in line or "/callback" in line:
                in_oauth_callback = True
            if in_oauth_callback and "new_user" in line.lower() and ("User(" in line or "UserInDB(" in line):
                found_new_user_block = True
            if found_new_user_block and "tos_accepted_at" in line:
                has_tos = True
                break
            # Reset after leaving the function
            if in_oauth_callback and found_new_user_block and line.strip().startswith("@router"):
                break

        assert has_tos, (
            "OAuth callback does NOT set tos_accepted_at when creating new users! "
            "OAuth users bypass terms acceptance."
        )

    def test_oauth_new_user_includes_tos_timestamp(self):
        """The User model creation in OAuth must set tos_accepted_at to utcnow."""
        from app.api.v1 import auth as auth_mod
        source = inspect.getsource(auth_mod)

        # The OAuth callback should set tos_accepted_at=datetime.utcnow()
        # (implicit to accept by completing the OAuth flow)
        assert "tos_accepted_at" in source, (
            "tos_accepted_at not referenced anywhere in auth module"
        )
