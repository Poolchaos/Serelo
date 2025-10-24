# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Security incident management service."""
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.security_incident import (
    SecurityIncident,
    IncidentSeverity,
    IncidentStatus,
    IncidentTimelineEntry,
    BreachRecord,
    BreachType,
    NotificationStatus,
)

logger = logging.getLogger(__name__)


class IncidentService:
    """Service for managing security incidents and breach notifications."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.incidents = db.security_incidents
        self.breaches = db.breach_register

    async def create_incident(
        self,
        title: str,
        description: str,
        severity: IncidentSeverity,
        detected_by: str,
        detection_source: str,
        affected_systems: List[str],
        personal_data_involved: bool = False,
        data_categories: Optional[List[str]] = None,
        affected_user_count: Optional[int] = None,
    ) -> SecurityIncident:
        """Create a new security incident."""
        # Generate incident ID
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        count = await self.incidents.count_documents(
            {"incident_id": {"$regex": f"^INC-{date_str}"}}
        )
        incident_id = f"INC-{date_str}-{count + 1:03d}"

        incident = SecurityIncident(
            incident_id=incident_id,
            title=title,
            description=description,
            severity=severity,
            status=IncidentStatus.DETECTED,
            detected_by=detected_by,
            detection_source=detection_source,
            affected_systems=affected_systems,
            personal_data_involved=personal_data_involved,
            data_categories=data_categories or [],
            affected_user_count=affected_user_count,
            timeline=[
                IncidentTimelineEntry(
                    status=IncidentStatus.DETECTED,
                    action="Incident detected and logged",
                    actor=detected_by,
                )
            ],
        )

        result = await self.incidents.insert_one(incident.dict(by_alias=True, exclude={"id"}))
        incident.id = str(result.inserted_id)

        logger.warning(
            f"Security incident created: {incident_id} | Severity: {severity} | "
            f"PII: {personal_data_involved} | Systems: {', '.join(affected_systems)}"
        )

        return incident

    async def update_incident_status(
        self,
        incident_id: str,
        new_status: IncidentStatus,
        action: str,
        actor: str,
        notes: Optional[str] = None,
    ) -> bool:
        """Update incident status and add timeline entry."""
        timeline_entry = IncidentTimelineEntry(
            status=new_status,
            action=action,
            actor=actor,
            notes=notes,
        )

        result = await self.incidents.update_one(
            {"incident_id": incident_id},
            {
                "$set": {
                    "status": new_status,
                    "updated_at": datetime.utcnow(),
                },
                "$push": {"timeline": timeline_entry.dict()},
            },
        )

        if result.modified_count > 0:
            logger.info(f"Incident {incident_id} updated to {new_status} by {actor}")
            return True

        return False

    async def resolve_incident(
        self,
        incident_id: str,
        root_cause: str,
        actions_taken: List[str],
        actor: str,
    ) -> bool:
        """Mark incident as resolved."""
        resolved_at = datetime.utcnow()

        result = await self.incidents.update_one(
            {"incident_id": incident_id},
            {
                "$set": {
                    "status": IncidentStatus.RESOLVED,
                    "root_cause": root_cause,
                    "actions_taken": actions_taken,
                    "resolved_at": resolved_at,
                    "updated_at": resolved_at,
                },
                "$push": {
                    "timeline": IncidentTimelineEntry(
                        status=IncidentStatus.RESOLVED,
                        action="Incident resolved",
                        actor=actor,
                        notes=f"Root cause: {root_cause}",
                    ).dict()
                },
            },
        )

        if result.modified_count > 0:
            logger.info(f"Incident {incident_id} resolved by {actor}")
            return True

        return False

    async def create_breach_record(
        self,
        breach_type: BreachType,
        occurred_at: datetime,
        description: str,
        data_categories: List[str],
        affected_user_count: int,
        risk_level: str,
        likely_consequences: str,
        created_by: str,
        incident_id: Optional[str] = None,
        special_category_data: bool = False,
        risk_mitigated: bool = False,
        mitigation_factors: Optional[List[str]] = None,
    ) -> BreachRecord:
        """
        Create a breach record in the GDPR/POPIA register.

        Automatically determines notification requirements based on risk.
        """
        # Generate breach ID
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        count = await self.breaches.count_documents(
            {"breach_id": {"$regex": f"^BREACH-{date_str}"}}
        )
        breach_id = f"BREACH-{date_str}-{count + 1:03d}"

        # Calculate notification deadline (72 hours from detection)
        detected_at = datetime.utcnow()
        notification_deadline = detected_at + timedelta(hours=72)

        # Determine if notifications are required
        # Authority: Always required unless fully mitigated
        authority_required = not (risk_mitigated and risk_level == "low")

        # Subjects: Required if high risk to rights and freedoms
        subject_required = risk_level == "high" and not risk_mitigated

        breach = BreachRecord(
            breach_id=breach_id,
            incident_id=incident_id,
            breach_type=breach_type,
            occurred_at=occurred_at,
            detected_at=detected_at,
            description=description,
            data_categories=data_categories,
            affected_user_count=affected_user_count,
            special_category_data=special_category_data,
            risk_level=risk_level,
            risk_mitigated=risk_mitigated,
            mitigation_factors=mitigation_factors or [],
            likely_consequences=likely_consequences,
            authority_notification_required=authority_required,
            authority_notification_status=(
                NotificationStatus.PENDING if authority_required
                else NotificationStatus.NOT_REQUIRED
            ),
            subject_notification_required=subject_required,
            subject_notification_status=(
                NotificationStatus.PENDING if subject_required
                else NotificationStatus.NOT_REQUIRED
            ),
            notification_deadline=notification_deadline,
            created_by=created_by,
        )

        result = await self.breaches.insert_one(breach.dict(by_alias=True, exclude={"id"}))
        breach.id = str(result.inserted_id)

        logger.critical(
            f"BREACH REGISTERED: {breach_id} | Type: {breach_type} | "
            f"Users: {affected_user_count} | Risk: {risk_level} | "
            f"Authority notification: {authority_required} | "
            f"Subject notification: {subject_required} | "
            f"Deadline: {notification_deadline.isoformat()}"
        )

        return breach

    async def mark_authority_notified(
        self,
        breach_id: str,
        authority_reference: Optional[str] = None,
    ) -> bool:
        """Mark that supervisory authority has been notified."""
        notified_at = datetime.utcnow()

        # Check if deadline was met (within 72 hours)
        breach = await self.breaches.find_one({"breach_id": breach_id})
        if not breach:
            return False

        deadline_met = notified_at <= breach["notification_deadline"]

        result = await self.breaches.update_one(
            {"breach_id": breach_id},
            {
                "$set": {
                    "authority_notification_status": NotificationStatus.NOTIFIED,
                    "authority_notified_at": notified_at,
                    "authority_reference": authority_reference,
                    "deadline_met": deadline_met,
                    "updated_at": notified_at,
                }
            },
        )

        if result.modified_count > 0:
            status = "ON TIME" if deadline_met else "LATE"
            logger.warning(
                f"Breach {breach_id} authority notification marked {status} | "
                f"Reference: {authority_reference}"
            )
            return True

        return False

    async def mark_subjects_notified(self, breach_id: str) -> bool:
        """Mark that affected data subjects have been notified."""
        notified_at = datetime.utcnow()

        result = await self.breaches.update_one(
            {"breach_id": breach_id},
            {
                "$set": {
                    "subject_notification_status": NotificationStatus.NOTIFIED,
                    "subject_notified_at": notified_at,
                    "updated_at": notified_at,
                }
            },
        )

        if result.modified_count > 0:
            logger.info(f"Breach {breach_id} subjects notified")
            return True

        return False

    async def get_pending_notifications(self) -> Dict[str, List[BreachRecord]]:
        """Get breaches with pending notifications (for monitoring/alerts)."""
        cursor = self.breaches.find({
            "$or": [
                {"authority_notification_status": NotificationStatus.PENDING},
                {"subject_notification_status": NotificationStatus.PENDING},
            ]
        }).sort("notification_deadline", 1)

        breaches = []
        async for doc in cursor:
            breaches.append(BreachRecord(**doc))

        # Separate into urgent (< 24h) and normal
        now = datetime.utcnow()
        urgent = [b for b in breaches if (b.notification_deadline - now).total_seconds() < 86400]
        normal = [b for b in breaches if (b.notification_deadline - now).total_seconds() >= 86400]

        return {
            "urgent": urgent,  # < 24 hours remaining
            "normal": normal,  # > 24 hours remaining
        }

    async def get_incident(self, incident_id: str) -> Optional[SecurityIncident]:
        """Retrieve a specific incident."""
        doc = await self.incidents.find_one({"incident_id": incident_id})
        if doc:
            return SecurityIncident(**doc)
        return None

    async def get_breach(self, breach_id: str) -> Optional[BreachRecord]:
        """Retrieve a specific breach record."""
        doc = await self.breaches.find_one({"breach_id": breach_id})
        if doc:
            return BreachRecord(**doc)
        return None

    async def list_incidents(
        self,
        status: Optional[IncidentStatus] = None,
        severity: Optional[IncidentSeverity] = None,
        limit: int = 50,
    ) -> List[SecurityIncident]:
        """List incidents with optional filtering."""
        query = {}
        if status:
            query["status"] = status
        if severity:
            query["severity"] = severity

        cursor = self.incidents.find(query).sort("created_at", -1).limit(limit)

        incidents = []
        async for doc in cursor:
            incidents.append(SecurityIncident(**doc))

        return incidents

    async def list_breaches(
        self,
        limit: int = 50,
    ) -> List[BreachRecord]:
        """List breach records."""
        cursor = self.breaches.find({}).sort("created_at", -1).limit(limit)

        breaches = []
        async for doc in cursor:
            breaches.append(BreachRecord(**doc))

        return breaches
