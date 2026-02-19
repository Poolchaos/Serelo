# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-09 Exploit Test: Account deletion misses multiple collections.

execute_hard_delete() only covers 12 collections but the system has
8+ additional user-linked collections that are not cleaned up:
organization_members, organization_invitations, organizations,
publishing_profiles, internal_links, clients, templates,
prompt_templates, knowledge_graph_entities, knowledge_graph_relationships,
social_accounts, social_media_quotas, link_checks, quota.
"""
import pytest
import inspect


class TestRT09AccountDeletionCascade:
    """Account deletion must cover all user-linked collections."""

    # Collections that MUST be addressed in execute_hard_delete
    REQUIRED_COLLECTIONS = [
        "organization_members",
        "organization_invitations",
        "organizations",
        "publishing_profiles",
        "internal_links",
        "clients",
        "templates",
        "prompt_templates",
        "knowledge_graph_entities",
        "knowledge_graph_relationships",
        "social_accounts",
        "social_media_quotas",
        "quota",
    ]

    def test_deletion_covers_all_collections(self):
        """execute_hard_delete() must reference every user-linked collection."""
        from app.services.account_deletion_service import AccountDeletionService
        source = inspect.getsource(AccountDeletionService.execute_hard_delete)

        missing = []
        for collection in self.REQUIRED_COLLECTIONS:
            if collection not in source:
                missing.append(collection)

        assert not missing, (
            f"execute_hard_delete() is missing {len(missing)} collections: "
            f"{', '.join(missing)}"
        )

    def test_deletion_summary_tracks_new_collections(self):
        """Deletion summary must track counts for the newly added collections."""
        from app.services.account_deletion_service import AccountDeletionService
        source = inspect.getsource(AccountDeletionService.execute_hard_delete)

        # Each collection should appear in deletion_summary
        for collection in self.REQUIRED_COLLECTIONS:
            assert collection in source, (
                f"Collection '{collection}' not referenced in execute_hard_delete"
            )
