# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Audit Logging Service for Trust & Safety Events

This service provides structured audit logging for all Trust & Safety events including:
- Content moderation decisions (input/output)
- Email validation results (disposable email detection)
- CAPTCHA verification attempts
- Account actions (registration, login, suspension)
- Rate limiting events
- Risk scoring calculations

Logs are stored in MongoDB with a 90-day TTL for compliance and investigation purposes.

Usage:
    audit_service = get_audit_log_service()
    await audit_service.log_event(
        event_type="moderation_input",
        action="block",
        user_id="user_123",
        metadata={"flagged_categories": ["violence"], "monitor_only": False}
    )
"""

import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from enum import Enum

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from bson import ObjectId

from app.core.config import settings


logger = logging.getLogger(__name__)


class AuditEventType(str, Enum):
    """Types of auditable Trust & Safety events"""
    # Content Moderation
    MODERATION_INPUT = "moderation_input"
    MODERATION_OUTPUT = "moderation_output"

    # Email Validation
    EMAIL_VALIDATION = "email_validation"

    # CAPTCHA
    CAPTCHA_VERIFY = "captcha_verify"

    # Authentication
    REGISTER = "register"
    LOGIN = "login"
    LOGOUT = "logout"

    # Account Actions
    ACCOUNT_SUSPEND = "account_suspend"
    ACCOUNT_REINSTATE = "account_reinstate"

    # Rate Limiting
    RATE_LIMIT_HIT = "rate_limit_hit"

    # Risk Scoring
    RISK_SCORE_CALCULATED = "risk_score_calculated"

    # Abuse Reporting
    ABUSE_REPORT_SUBMITTED = "abuse_report_submitted"
    ABUSE_REPORT_REVIEWED = "abuse_report_reviewed"

    # Content Generation (Phase 4: Enhanced Audit Logging)
    CONTENT_GENERATED = "content_generated"
    CONTENT_EXPORTED = "content_exported"
    CONTENT_PUBLISHED = "content_published"

    # GDPR Compliance (Phase 4)
    DATA_EXPORT_REQUESTED = "data_export_requested"
    DATA_DELETION_REQUESTED = "data_deletion_requested"
    DATA_DELETION_COMPLETED = "data_deletion_completed"
    CONSENT_WITHDRAWN = "consent_withdrawn"

    # Fair Use Policy (Phase 4)
    FAIR_USE_WARNING_SENT = "fair_use_warning_sent"
    FAIR_USE_THROTTLED = "fair_use_throttled"
    FAIR_USE_SPIKE_DETECTED = "fair_use_spike_detected"

    # Source Management
    SOURCE_DELETED = "source_deleted"


class AuditAction(str, Enum):
    """Actions taken during audit events"""
    ALLOW = "allow"
    BLOCK = "block"
    MONITOR = "monitor"  # Monitor-only mode (logged but not blocked)
    FLAG = "flag"        # Flagged for review
    ERROR = "error"      # Service error occurred


class AuditLogEntry:
    """
    Structured audit log entry

    Attributes:
        event_type: Type of T&S event (moderation, email, CAPTCHA, etc.)
        action: Action taken (allow, block, monitor, flag, error)
        user_id: ID of the user affected (optional for unauthenticated events)
        ip_address: IP address of the request
        user_agent: User agent string
        metadata: Event-specific metadata (flagged categories, risk scores, etc.)
        timestamp: When the event occurred
        ttl_expire_at: When this log should be auto-deleted (90 days)
    """

    def __init__(
        self,
        event_type: AuditEventType,
        action: AuditAction,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None,
        ttl_days: int = 90
    ):
        self.event_type = event_type
        self.action = action
        self.user_id = user_id
        self.ip_address = self._hash_ip(ip_address) if ip_address else None
        self.user_agent = user_agent
        self.metadata = metadata or {}
        self.timestamp = timestamp or datetime.utcnow()
        self.ttl_expire_at = self.timestamp + timedelta(days=ttl_days)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB insertion with integrity hash."""
        doc = {
            "event_type": self.event_type.value,
            "action": self.action.value,
            "user_id": self.user_id,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "ttl_expire_at": self.ttl_expire_at
        }
        # RT-12: Compute HMAC integrity hash for tamper detection
        doc["integrity_hash"] = self._compute_integrity_hash(doc)
        return doc

    @staticmethod
    def _hash_ip(ip: str) -> str:
        """RT-31: Hash IP address for GDPR compliance.

        Uses HMAC-SHA256 with the JWT secret key so IPs can be correlated
        across events but not reversed to the original address.
        """
        from app.core.config import settings
        key = settings.JWT_SECRET_KEY.encode()
        return hmac.new(key, ip.encode(), hashlib.sha256).hexdigest()[:16]

    @staticmethod
    def _compute_integrity_hash(doc: Dict[str, Any]) -> str:
        """Compute HMAC-SHA256 over canonical audit entry fields.

        Uses the application's SECRET_KEY as the HMAC key so that
        an attacker who modifies a row but doesn't know the key will
        produce an invalid hash.
        """
        secret = getattr(settings, "SECRET_KEY", "serelo-audit-key")
        # Build canonical string from immutable fields
        canonical = json.dumps(
            {
                "event_type": doc.get("event_type"),
                "action": doc.get("action"),
                "user_id": doc.get("user_id"),
                "timestamp": doc["timestamp"].isoformat() if isinstance(doc.get("timestamp"), datetime) else str(doc.get("timestamp")),
                "metadata": doc.get("metadata", {}),
            },
            sort_keys=True,
            default=str,
        )
        return hmac.new(
            secret.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()


class AuditLogService:
    """
    Service for logging Trust & Safety audit events

    All T&S services should use this for audit logging to maintain consistency
    and enable centralized investigation and compliance reporting.
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db.audit_logs
        self._indexes_created = False

    async def ensure_indexes(self) -> None:
        """
        Create indexes for efficient querying and TTL auto-deletion

        Indexes:
        - TTL index on ttl_expire_at for auto-deletion after 90 days
        - Compound index on user_id + timestamp for user-specific queries
        - Compound index on event_type + timestamp for event-type queries
        - Index on action for filtering blocked/flagged events
        - Index on ip_address for IP-based investigations
        """
        if self._indexes_created:
            return

        try:
            # TTL index for auto-deletion
            await self.collection.create_index(
                "ttl_expire_at",
                expireAfterSeconds=0,
                name="ttl_expire_at_index"
            )

            # Compound indexes for common queries
            await self.collection.create_index(
                [("user_id", 1), ("timestamp", -1)],
                name="user_id_timestamp_index"
            )

            await self.collection.create_index(
                [("event_type", 1), ("timestamp", -1)],
                name="event_type_timestamp_index"
            )

            # Single field indexes
            await self.collection.create_index(
                "action",
                name="action_index"
            )

            await self.collection.create_index(
                "ip_address",
                name="ip_address_index"
            )

            await self.collection.create_index(
                "timestamp",
                name="timestamp_index"
            )

            self._indexes_created = True
            logger.info("Audit log indexes created successfully")

        except Exception as e:
            logger.error(f"Failed to create audit log indexes: {e}")
            # Don't raise - logging should not block operations

    async def log_event(
        self,
        event_type: AuditEventType,
        action: AuditAction,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Log a Trust & Safety audit event

        Args:
            event_type: Type of event (moderation, email, CAPTCHA, etc.)
            action: Action taken (allow, block, monitor, flag, error)
            user_id: User ID if authenticated
            ip_address: IP address of the request
            user_agent: User agent string
            metadata: Event-specific metadata (flagged categories, scores, etc.)

        Returns:
            Inserted document ID if successful, None if failed

        Example metadata for different event types:

        MODERATION_INPUT:
            {
                "prompt": "truncated prompt text",
                "flagged_categories": ["violence", "hate"],
                "category_scores": {"violence": 0.85},
                "monitor_only": True
            }

        EMAIL_VALIDATION:
            {
                "email": "test@example.com",
                "is_disposable": True,
                "domain": "guerrillamail.com",
                "monitor_only": True
            }

        CAPTCHA_VERIFY:
            {
                "captcha_score": 0.3,
                "error_codes": ["timeout-or-duplicate"],
                "hostname": "serelo.co.za",
                "monitor_only": False
            }
        """
        # Ensure indexes exist (no-op after first call)
        await self.ensure_indexes()

        # Create log entry
        entry = AuditLogEntry(
            event_type=event_type,
            action=action,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata
        )

        try:
            # Insert into MongoDB (integrity_hash is included via entry.to_dict())
            result = await self.collection.insert_one(entry.to_dict())

            # Log to application logs as well
            log_message = (
                f"[AUDIT] {event_type.value} | {action.value} | "
                f"user={user_id or 'anonymous'} | ip={ip_address or 'unknown'}"
            )

            if action == AuditAction.BLOCK:
                logger.warning(log_message)
            elif action == AuditAction.FLAG:
                logger.warning(log_message)
            else:
                logger.info(log_message)

            return str(result.inserted_id)

        except RuntimeError as e:
            # Event loop errors during testing - suppress logging noise
            if "Event loop is closed" in str(e):
                return None
            logger.error(f"Failed to log audit event: {e}", exc_info=True)
            return None
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}", exc_info=True)
            # Don't raise - audit logging should not break application flow
            return None

    async def get_user_events(
        self,
        user_id: str,
        event_type: Optional[AuditEventType] = None,
        action: Optional[AuditAction] = None,
        limit: int = 100,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get audit events for a specific user

        Args:
            user_id: User ID to query
            event_type: Filter by event type (optional)
            action: Filter by action (optional)
            limit: Maximum number of results
            skip: Number of results to skip (pagination)

        Returns:
            List of audit log entries
        """
        query = {"user_id": user_id}

        if event_type:
            query["event_type"] = event_type.value

        if action:
            query["action"] = action.value

        try:
            cursor = self.collection.find(query).sort("timestamp", -1).skip(skip).limit(limit)
            events = await cursor.to_list(length=limit)

            # Convert ObjectId to string
            for event in events:
                event["_id"] = str(event["_id"])

            return events

        except Exception as e:
            logger.error(f"Failed to query user events: {e}")
            return []

    async def get_flagged_events(
        self,
        event_type: Optional[AuditEventType] = None,
        hours: int = 24,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get events that were blocked or flagged in the last N hours

        Args:
            event_type: Filter by event type (optional)
            hours: Time window in hours (default: 24)
            limit: Maximum number of results

        Returns:
            List of flagged/blocked audit log entries
        """
        since = datetime.utcnow() - timedelta(hours=hours)

        query = {
            "action": {"$in": [AuditAction.BLOCK.value, AuditAction.FLAG.value]},
            "timestamp": {"$gte": since}
        }

        if event_type:
            query["event_type"] = event_type.value

        try:
            cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
            events = await cursor.to_list(length=limit)

            # Convert ObjectId to string
            for event in events:
                event["_id"] = str(event["_id"])

            return events

        except Exception as e:
            logger.error(f"Failed to query flagged events: {e}")
            return []

    async def get_ip_events(
        self,
        ip_address: str,
        hours: int = 24,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get all events from a specific IP address

        Useful for investigating suspicious IPs or patterns of abuse.

        Args:
            ip_address: IP address to query
            hours: Time window in hours (default: 24)
            limit: Maximum number of results

        Returns:
            List of audit log entries
        """
        since = datetime.utcnow() - timedelta(hours=hours)

        query = {
            "ip_address": ip_address,
            "timestamp": {"$gte": since}
        }

        try:
            cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
            events = await cursor.to_list(length=limit)

            # Convert ObjectId to string
            for event in events:
                event["_id"] = str(event["_id"])

            return events

        except Exception as e:
            logger.error(f"Failed to query IP events: {e}")
            return []

    async def log_content_generation(
        self,
        user_id: str,
        organization_id: Optional[str],
        source_documents: List[str],
        llm_provider: str,
        output_hash: str,
        token_count: int,
        cost_usd: float,
        post_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Log content generation event with comprehensive details.

        Required for compliance and audit trail.

        Args:
            user_id: User who generated content
            organization_id: Organization context (if applicable)
            source_documents: List of source document IDs/names used
            llm_provider: LLM provider used (openai, anthropic, google)
            output_hash: SHA256 hash of generated content
            token_count: Total tokens used
            cost_usd: Cost in USD
            post_id: Generated post ID (if saved)
            metadata: Additional metadata (prompt template, etc.)

        Returns:
            Audit log entry ID
        """
        audit_metadata = {
            "organization_id": organization_id,
            "source_documents": source_documents,
            "llm_provider": llm_provider,
            "output_hash": output_hash,
            "token_count": token_count,
            "cost_usd": cost_usd,
            "post_id": post_id,
            **(metadata or {})
        }

        return await self.log_event(
            event_type=AuditEventType.CONTENT_GENERATED,
            action=AuditAction.ALLOW,
            user_id=user_id,
            metadata=audit_metadata
        )

    async def log_gdpr_event(
        self,
        user_id: str,
        event_type: AuditEventType,
        action: AuditAction,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None
    ) -> Optional[str]:
        """
        Log GDPR-related events (data export, deletion requests).

        Args:
            user_id: User making the request
            event_type: GDPR event type
            action: Action taken
            metadata: Additional details
            ip_address: IP address of request

        Returns:
            Audit log entry ID
        """
        if event_type not in [
            AuditEventType.DATA_EXPORT_REQUESTED,
            AuditEventType.DATA_DELETION_REQUESTED,
            AuditEventType.DATA_DELETION_COMPLETED
        ]:
            logger.warning(f"Invalid GDPR event type: {event_type}")
            return None

        return await self.log_event(
            event_type=event_type,
            action=action,
            user_id=user_id,
            ip_address=ip_address,
            metadata=metadata
        )

    async def log_fair_use_event(
        self,
        user_id: str,
        organization_id: Optional[str],
        event_type: AuditEventType,
        posts_generated: int,
        median_for_tier: float,
        multiplier: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Log fair use policy events (warnings, throttling, spikes).

        Args:
            user_id: User affected
            organization_id: Organization context
            event_type: Fair use event type
            posts_generated: Current usage
            median_for_tier: Median usage for tier
            multiplier: Usage multiplier vs median
            metadata: Additional details

        Returns:
            Audit log entry ID
        """
        audit_metadata = {
            "organization_id": organization_id,
            "posts_generated": posts_generated,
            "median_for_tier": median_for_tier,
            "multiplier": multiplier,
            **(metadata or {})
        }

        action = AuditAction.MONITOR
        if event_type == AuditEventType.FAIR_USE_THROTTLED:
            action = AuditAction.BLOCK
        elif event_type == AuditEventType.FAIR_USE_WARNING_SENT:
            action = AuditAction.FLAG

        return await self.log_event(
            event_type=event_type,
            action=action,
            user_id=user_id,
            metadata=audit_metadata
        )

    async def export_user_data(
        self,
        user_id: str,
        days: int = 90
    ) -> Dict[str, Any]:
        """
        Export all audit log data for a user (GDPR compliance).

        Args:
            user_id: User ID to export data for
            days: Number of days of history to export (default: 90)

        Returns:
            Dict with all user audit events
        """
        since = datetime.utcnow() - timedelta(days=days)

        query = {
            "user_id": user_id,
            "timestamp": {"$gte": since}
        }

        try:
            cursor = self.collection.find(query).sort("timestamp", -1)
            events = await cursor.to_list(length=None)

            # Convert ObjectId to string
            for event in events:
                event["_id"] = str(event["_id"])

            # Log the export request
            await self.log_gdpr_event(
                user_id=user_id,
                event_type=AuditEventType.DATA_EXPORT_REQUESTED,
                action=AuditAction.ALLOW,
                metadata={"days": days, "event_count": len(events)}
            )

            return {
                "user_id": user_id,
                "export_date": datetime.utcnow().isoformat(),
                "days": days,
                "event_count": len(events),
                "events": events
            }

        except Exception as e:
            logger.error(f"Failed to export user data: {e}")
            return {
                "user_id": user_id,
                "error": str(e),
                "event_count": 0,
                "events": []
            }

    async def delete_user_data(
        self,
        user_id: str,
        retain_compliance_events: bool = True
    ) -> Dict[str, Any]:
        """
        Delete all audit log data for a user (GDPR right to be forgotten).

        Args:
            user_id: User ID to delete data for
            retain_compliance_events: Keep compliance-related events (default: True)

        Returns:
            Dict with deletion results
        """
        try:
            # Log deletion request first
            await self.log_gdpr_event(
                user_id=user_id,
                event_type=AuditEventType.DATA_DELETION_REQUESTED,
                action=AuditAction.ALLOW,
                metadata={"retain_compliance_events": retain_compliance_events}
            )

            if retain_compliance_events:
                # Delete non-compliance events
                result = await self.collection.delete_many({
                    "user_id": user_id,
                    "event_type": {
                        "$nin": [
                            AuditEventType.DATA_EXPORT_REQUESTED.value,
                            AuditEventType.DATA_DELETION_REQUESTED.value,
                            AuditEventType.DATA_DELETION_COMPLETED.value,
                            AuditEventType.REGISTER.value,
                            AuditEventType.ACCOUNT_SUSPEND.value,
                            AuditEventType.ACCOUNT_REINSTATE.value
                        ]
                    }
                })
            else:
                # Delete all events
                result = await self.collection.delete_many({"user_id": user_id})

            # Log completion
            await self.log_gdpr_event(
                user_id=user_id,
                event_type=AuditEventType.DATA_DELETION_COMPLETED,
                action=AuditAction.ALLOW,
                metadata={
                    "deleted_count": result.deleted_count,
                    "retained_compliance_events": retain_compliance_events
                }
            )

            return {
                "user_id": user_id,
                "deleted_count": result.deleted_count,
                "retained_compliance_events": retain_compliance_events
            }

        except Exception as e:
            logger.error(f"Failed to delete user data: {e}")
            return {
                "user_id": user_id,
                "error": str(e),
                "deleted_count": 0
            }


# Singleton instance
_audit_log_service: Optional[AuditLogService] = None


def get_audit_log_service() -> AuditLogService:
    """
    Get the singleton audit log service instance.

    Works in both FastAPI (shared DB connection) and Celery (standalone connection) contexts.

    Returns:
        AuditLogService instance
    """
    global _audit_log_service

    if _audit_log_service is None:
        try:
            # Try the shared FastAPI database connection first
            from app.db.mongodb import get_database
            db = get_database()
        except RuntimeError:
            # Celery worker context — no shared DB. Create a standalone connection.
            from app.core.config import settings
            client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                serverSelectionTimeoutMS=5000
            )
            db = client[settings.MONGODB_DB_NAME]
            logger.info("Audit log service initialized with standalone MongoDB connection (Celery context)")
        _audit_log_service = AuditLogService(db)

    return _audit_log_service
