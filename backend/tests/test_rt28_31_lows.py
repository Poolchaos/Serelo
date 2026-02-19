# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""Security regression tests for RT-28 through RT-31 (LOW findings)."""
import inspect
import re
import pytest


# ── RT-28: TOCTOU post update ownership filter ─────────────────────

class TestRT28PostUpdateOwnership:
    """RT-28: _update_post must accept a user_id filter."""

    def test_update_post_accepts_user_id(self):
        from app.tasks.generation import _update_post
        sig = inspect.signature(_update_post)
        assert "user_id" in sig.parameters, (
            "_update_post must accept user_id parameter for ownership check"
        )

    def test_update_post_builds_filter_with_user_id(self):
        source = inspect.getsource(
            __import__("app.tasks.generation", fromlist=["_update_post"])._update_post
        )
        assert "userId" in source, (
            "_update_post must include userId in the MongoDB filter"
        )


# ── RT-29: MinIO private bucket policy ─────────────────────────────

class TestRT29BucketPolicy:
    """RT-29: S3 bucket must be created with private access policy."""

    def test_ensure_bucket_sets_private_policy(self):
        from app.core.s3 import S3Client
        source = inspect.getsource(S3Client.ensure_bucket_exists)
        assert "set_bucket_policy" in source
        assert "DenyPublicAccess" in source


# ── RT-30: Redis password not logged ───────────────────────────────

class TestRT30RedisPasswordMasking:
    """RT-30: Redis URL password must be masked before logging."""

    def test_redis_url_masked_in_logs(self):
        from app.db import redis as redis_mod
        source = inspect.getsource(redis_mod.connect_to_redis)
        # Must NOT print raw settings.REDIS_URL
        raw_prints = re.findall(r'print.*settings\.REDIS_URL', source)
        assert len(raw_prints) == 0, (
            f"Redis URL logged raw in {len(raw_prints)} place(s)"
        )
        # Must contain masking logic
        assert "****" in source or "mask" in source.lower()


# ── RT-31: IP addresses hashed in audit logs ──────────────────────

class TestRT31IPHashing:
    """RT-31: IP addresses must be hashed before audit log storage."""

    def test_audit_entry_hashes_ip(self):
        from app.services.audit_log_service import AuditLogEntry, AuditEventType, AuditAction

        entry = AuditLogEntry(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            user_id="user123",
            ip_address="192.168.1.42",
        )
        # ip_address should NOT be the raw value
        assert entry.ip_address != "192.168.1.42", (
            "IP address must be hashed, not stored raw"
        )
        # Should be a hex hash (truncated)
        assert re.match(r'^[0-9a-f]{16}$', entry.ip_address), (
            f"Expected 16-char hex hash, got: {entry.ip_address}"
        )

    def test_same_ip_produces_same_hash(self):
        from app.services.audit_log_service import AuditLogEntry, AuditEventType, AuditAction

        e1 = AuditLogEntry(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            ip_address="10.0.0.1",
        )
        e2 = AuditLogEntry(
            event_type=AuditEventType.REGISTER,
            action=AuditAction.ALLOW,
            ip_address="10.0.0.1",
        )
        assert e1.ip_address == e2.ip_address, "Same IP must produce same hash"

    def test_different_ips_produce_different_hashes(self):
        from app.services.audit_log_service import AuditLogEntry, AuditEventType, AuditAction

        e1 = AuditLogEntry(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            ip_address="10.0.0.1",
        )
        e2 = AuditLogEntry(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            ip_address="10.0.0.2",
        )
        assert e1.ip_address != e2.ip_address
