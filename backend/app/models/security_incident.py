# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Security incident and breach tracking models."""
from datetime import datetime
from typing import Optional, List
from enum import Enum

from pydantic import BaseModel, Field
from bson import ObjectId


class IncidentSeverity(str, Enum):
    """Incident severity levels aligned with SLA response times."""
    P0_CRITICAL = "p0_critical"  # < 15 min response
    P1_HIGH = "p1_high"  # < 1 hour response
    P2_MEDIUM = "p2_medium"  # < 4 hours response
    P3_LOW = "p3_low"  # < 24 hours response


class IncidentStatus(str, Enum):
    """Incident lifecycle status."""
    DETECTED = "detected"
    ASSESSING = "assessing"
    CONTAINING = "containing"
    ERADICATING = "eradicating"
    RECOVERING = "recovering"
    RESOLVED = "resolved"
    CLOSED = "closed"


class BreachType(str, Enum):
    """GDPR breach categories."""
    CONFIDENTIALITY = "confidentiality"  # Unauthorized disclosure
    INTEGRITY = "integrity"  # Unauthorized alteration
    AVAILABILITY = "availability"  # Loss of access


class NotificationStatus(str, Enum):
    """Breach notification tracking."""
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    NOTIFIED = "notified"
    FAILED = "failed"


class IncidentTimelineEntry(BaseModel):
    """Single timeline entry for incident tracking."""
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    status: IncidentStatus
    action: str
    actor: str  # Who performed the action
    notes: Optional[str] = None


class SecurityIncident(BaseModel):
    """Security incident tracking record."""
    id: Optional[str] = Field(default=None, alias="_id")
    incident_id: str  # Format: INC-YYYY-MM-DD-XXX

    # Detection
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    detected_by: str  # User ID or "system"
    detection_source: str  # "monitoring", "user_report", "third_party", etc.

    # Classification
    severity: IncidentSeverity
    status: IncidentStatus = IncidentStatus.DETECTED
    title: str
    description: str
    affected_systems: List[str] = Field(default_factory=list)

    # Personal data assessment
    personal_data_involved: bool = False
    data_categories: List[str] = Field(default_factory=list)  # ["email", "name", "payment_info"]
    affected_user_count: Optional[int] = None
    special_category_data: bool = False  # GDPR Art. 9

    # Timeline tracking
    timeline: List[IncidentTimelineEntry] = Field(default_factory=list)

    # Resolution
    root_cause: Optional[str] = None
    actions_taken: List[str] = Field(default_factory=list)
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class BreachRecord(BaseModel):
    """GDPR/POPIA breach register entry."""
    id: Optional[str] = Field(default=None, alias="_id")
    breach_id: str  # Format: BREACH-YYYY-MM-DD-XXX
    incident_id: Optional[str] = None  # Link to SecurityIncident if applicable

    # Breach details
    breach_type: BreachType
    occurred_at: datetime  # When breach actually occurred (may differ from detection)
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    description: str

    # Data impact
    data_categories: List[str]  # ["email", "name", "passwords", etc.]
    affected_user_count: int
    special_category_data: bool = False

    # Risk assessment
    risk_level: str  # "high", "medium", "low"
    risk_mitigated: bool = False
    mitigation_factors: List[str] = Field(default_factory=list)  # ["encrypted", "hashed", etc.]
    likely_consequences: str

    # Notifications (GDPR Art. 33-34)
    authority_notification_required: bool
    authority_notification_status: NotificationStatus = NotificationStatus.NOT_REQUIRED
    authority_notified_at: Optional[datetime] = None
    authority_reference: Optional[str] = None

    subject_notification_required: bool
    subject_notification_status: NotificationStatus = NotificationStatus.NOT_REQUIRED
    subject_notified_at: Optional[datetime] = None

    # 72-hour deadline tracking
    notification_deadline: datetime  # detected_at + 72 hours
    deadline_met: Optional[bool] = None

    # Actions
    immediate_actions: List[str] = Field(default_factory=list)
    preventive_measures: List[str] = Field(default_factory=list)

    # Closure
    resolved_at: Optional[datetime] = None
    post_incident_review_completed: bool = False
    post_incident_review_date: Optional[datetime] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str  # User ID of person logging the breach

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class IncidentResponse(BaseModel):
    """Response model for incident API."""
    incident_id: str
    severity: IncidentSeverity
    status: IncidentStatus
    title: str
    personal_data_involved: bool
    created_at: datetime


class BreachResponse(BaseModel):
    """Response model for breach register API."""
    breach_id: str
    breach_type: BreachType
    risk_level: str
    affected_user_count: int
    authority_notification_required: bool
    notification_deadline: datetime
    deadline_met: Optional[bool]
    created_at: datetime
