# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved

"""RT-12 Exploit Test: Audit logs not tamper-resistant.

Audit log entries are plain MongoDB inserts with no integrity field.
An attacker with DB access can silently modify or delete entries.
"""
import pytest
import inspect


class TestRT12AuditTamperResistance:
    """Audit log entries must have an integrity hash for tamper detection."""

    def test_log_event_includes_integrity_hash(self):
        """log_event() must compute and store an integrity_hash field."""
        from app.services.audit_log_service import AuditLogService
        source = inspect.getsource(AuditLogService.log_event)

        assert "integrity_hash" in source, (
            "log_event() does NOT include an integrity_hash field - "
            "audit logs have no tamper detection"
        )

    def test_audit_entry_has_integrity_field(self):
        """AuditLogEntry.to_dict() must include integrity_hash."""
        from app.services.audit_log_service import AuditLogEntry
        source = inspect.getsource(AuditLogEntry.to_dict)

        assert "integrity_hash" in source, (
            "AuditLogEntry.to_dict() does not include integrity_hash"
        )

    def test_integrity_uses_hmac(self):
        """Integrity hash must use HMAC (not plain hash) for keyed verification."""
        from app.services import audit_log_service as mod
        source = inspect.getsource(mod)

        assert "hmac" in source.lower(), (
            "Audit log service does not use HMAC for integrity checking"
        )
