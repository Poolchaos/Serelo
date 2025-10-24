# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Security incident management API endpoints."""
import logging
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database
from app.models.security_incident import (
    SecurityIncident,
    IncidentSeverity,
    IncidentStatus,
    BreachRecord,
    BreachType,
    IncidentResponse,
    BreachResponse,
)
from app.services.incident_service import IncidentService

router = APIRouter(prefix="/incidents", tags=["Security Incidents"])
logger = logging.getLogger(__name__)


def require_admin(current_user: dict = Depends(get_current_user)):
    """Require admin access for incident management endpoints."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    # TODO: Add actual admin role check when roles are implemented
    # if current_user.get("role") != "admin":
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="Admin access required"
    #     )
    return current_user


# Request schemas
class CreateIncidentRequest(BaseModel):
    """Request to create a new security incident."""
    title: str = Field(..., min_length=10, max_length=200)
    description: str = Field(..., min_length=20)
    severity: IncidentSeverity
    detection_source: str = Field(..., examples=["monitoring", "user_report", "third_party"])
    affected_systems: List[str] = Field(..., min_items=1)
    personal_data_involved: bool = False
    data_categories: Optional[List[str]] = None
    affected_user_count: Optional[int] = None


class UpdateIncidentStatusRequest(BaseModel):
    """Request to update incident status."""
    new_status: IncidentStatus
    action: str = Field(..., min_length=10)
    notes: Optional[str] = None


class ResolveIncidentRequest(BaseModel):
    """Request to resolve an incident."""
    root_cause: str = Field(..., min_length=20)
    actions_taken: List[str] = Field(..., min_items=1)


class CreateBreachRequest(BaseModel):
    """Request to log a breach in the register."""
    breach_type: BreachType
    occurred_at: datetime
    description: str = Field(..., min_length=20)
    data_categories: List[str] = Field(..., min_items=1)
    affected_user_count: int = Field(..., gt=0)
    risk_level: str = Field(..., pattern="^(high|medium|low)$")
    likely_consequences: str = Field(..., min_length=20)
    incident_id: Optional[str] = None
    special_category_data: bool = False
    risk_mitigated: bool = False
    mitigation_factors: Optional[List[str]] = None


class MarkAuthorityNotifiedRequest(BaseModel):
    """Request to mark authority notification as sent."""
    authority_reference: Optional[str] = None


# Endpoints
@router.post("/", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(
    request: CreateIncidentRequest,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """
    Create a new security incident record.

    **Admin only.** Use this to log security incidents for tracking and
    escalation. Automatically creates timeline entries.
    """
    service = IncidentService(db)

    incident = await service.create_incident(
        title=request.title,
        description=request.description,
        severity=request.severity,
        detected_by=str(current_user["_id"]),
        detection_source=request.detection_source,
        affected_systems=request.affected_systems,
        personal_data_involved=request.personal_data_involved,
        data_categories=request.data_categories,
        affected_user_count=request.affected_user_count,
    )

    return IncidentResponse(
        incident_id=incident.incident_id,
        severity=incident.severity,
        status=incident.status,
        title=incident.title,
        personal_data_involved=incident.personal_data_involved,
        created_at=incident.created_at,
    )


@router.patch("/{incident_id}/status")
async def update_incident_status(
    incident_id: str,
    request: UpdateIncidentStatusRequest,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """Update incident status and add timeline entry."""
    service = IncidentService(db)

    success = await service.update_incident_status(
        incident_id=incident_id,
        new_status=request.new_status,
        action=request.action,
        actor=str(current_user["_id"]),
        notes=request.notes,
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found",
        )

    return {"message": "Incident status updated", "incident_id": incident_id}


@router.post("/{incident_id}/resolve")
async def resolve_incident(
    incident_id: str,
    request: ResolveIncidentRequest,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """Mark incident as resolved with root cause and actions taken."""
    service = IncidentService(db)

    success = await service.resolve_incident(
        incident_id=incident_id,
        root_cause=request.root_cause,
        actions_taken=request.actions_taken,
        actor=str(current_user["_id"]),
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found",
        )

    return {"message": "Incident resolved", "incident_id": incident_id}


@router.get("/{incident_id}", response_model=SecurityIncident)
async def get_incident(
    incident_id: str,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """Retrieve a specific incident by ID."""
    service = IncidentService(db)
    incident = await service.get_incident(incident_id)

    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found",
        )

    return incident


@router.get("/", response_model=List[SecurityIncident])
async def list_incidents(
    status_filter: Optional[IncidentStatus] = None,
    severity: Optional[IncidentSeverity] = None,
    limit: int = 50,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """List security incidents with optional filtering."""
    service = IncidentService(db)
    incidents = await service.list_incidents(
        status=status_filter,
        severity=severity,
        limit=limit,
    )

    return incidents


# Breach Register Endpoints
@router.post("/breaches", response_model=BreachResponse, status_code=status.HTTP_201_CREATED)
async def create_breach_record(
    request: CreateBreachRequest,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """
    Create a breach record in the GDPR/POPIA register.

    **Admin only.** Automatically determines notification requirements
    and calculates 72-hour deadline. Creates audit trail.
    """
    service = IncidentService(db)

    breach = await service.create_breach_record(
        breach_type=request.breach_type,
        occurred_at=request.occurred_at,
        description=request.description,
        data_categories=request.data_categories,
        affected_user_count=request.affected_user_count,
        risk_level=request.risk_level,
        likely_consequences=request.likely_consequences,
        created_by=str(current_user["_id"]),
        incident_id=request.incident_id,
        special_category_data=request.special_category_data,
        risk_mitigated=request.risk_mitigated,
        mitigation_factors=request.mitigation_factors,
    )

    return BreachResponse(
        breach_id=breach.breach_id,
        breach_type=breach.breach_type,
        risk_level=breach.risk_level,
        affected_user_count=breach.affected_user_count,
        authority_notification_required=breach.authority_notification_required,
        notification_deadline=breach.notification_deadline,
        deadline_met=breach.deadline_met,
        created_at=breach.created_at,
    )


@router.post("/breaches/{breach_id}/notify-authority")
async def mark_authority_notified(
    breach_id: str,
    request: MarkAuthorityNotifiedRequest,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """
    Mark that supervisory authority has been notified.

    Automatically tracks if 72-hour deadline was met.
    """
    service = IncidentService(db)

    success = await service.mark_authority_notified(
        breach_id=breach_id,
        authority_reference=request.authority_reference,
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Breach {breach_id} not found",
        )

    return {
        "message": "Authority notification recorded",
        "breach_id": breach_id,
        "reference": request.authority_reference,
    }


@router.post("/breaches/{breach_id}/notify-subjects")
async def mark_subjects_notified(
    breach_id: str,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """Mark that affected data subjects have been notified."""
    service = IncidentService(db)

    success = await service.mark_subjects_notified(breach_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Breach {breach_id} not found",
        )

    return {"message": "Subject notification recorded", "breach_id": breach_id}


@router.get("/breaches/pending", response_model=dict)
async def get_pending_notifications(
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """
    Get breaches with pending notifications.

    Returns urgent (< 24h) and normal pending breaches.
    """
    service = IncidentService(db)
    pending = await service.get_pending_notifications()

    return {
        "urgent": [
            BreachResponse(
                breach_id=b.breach_id,
                breach_type=b.breach_type,
                risk_level=b.risk_level,
                affected_user_count=b.affected_user_count,
                authority_notification_required=b.authority_notification_required,
                notification_deadline=b.notification_deadline,
                deadline_met=b.deadline_met,
                created_at=b.created_at,
            ) for b in pending["urgent"]
        ],
        "normal": [
            BreachResponse(
                breach_id=b.breach_id,
                breach_type=b.breach_type,
                risk_level=b.risk_level,
                affected_user_count=b.affected_user_count,
                authority_notification_required=b.authority_notification_required,
                notification_deadline=b.notification_deadline,
                deadline_met=b.deadline_met,
                created_at=b.created_at,
            ) for b in pending["normal"]
        ],
    }


@router.get("/breaches/{breach_id}", response_model=BreachRecord)
async def get_breach(
    breach_id: str,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """Retrieve a specific breach record."""
    service = IncidentService(db)
    breach = await service.get_breach(breach_id)

    if not breach:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Breach {breach_id} not found",
        )

    return breach


@router.get("/breaches", response_model=List[BreachRecord])
async def list_breaches(
    limit: int = 50,
    current_user: dict = Depends(require_admin),
    db = Depends(get_database),
):
    """List breach register records."""
    service = IncidentService(db)
    breaches = await service.list_breaches(limit=limit)

    return breaches
