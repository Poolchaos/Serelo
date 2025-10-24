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
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.metadata = metadata or {}
        self.timestamp = timestamp or datetime.utcnow()
        self.ttl_expire_at = self.timestamp + timedelta(days=ttl_days)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for MongoDB insertion"""
        return {
            "event_type": self.event_type.value,
            "action": self.action.value,
            "user_id": self.user_id,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "ttl_expire_at": self.ttl_expire_at
        }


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
                "hostname": "artemisinnovations.co.za",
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
            # Insert into MongoDB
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


# Singleton instance
_audit_log_service: Optional[AuditLogService] = None


def get_audit_log_service() -> AuditLogService:
    """
    Get the singleton audit log service instance

    Returns:
        AuditLogService instance
    """
    global _audit_log_service

    if _audit_log_service is None:
        # Import here to avoid circular dependency
        from app.db.mongodb import get_database
        db = get_database()
        _audit_log_service = AuditLogService(db)

    return _audit_log_service
