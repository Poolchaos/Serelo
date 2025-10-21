# Implementation Plan: Data Export Feature (Right to Access)

**Gap ID:** GAP-C07
**Priority:** HIGH (Compliance)
**Category:** Compliance & Legal
**Estimated Effort:** 1 week
**Dependencies:** None

---

## Overview

**Problem:** No data export feature. Users cannot exercise their GDPR Art. 15 "Right to Access" - cannot request or download their personal data. Privacy Policy promises this right but it's not implemented.

**Risk Level:** HIGH
- GDPR Art. 15 violation (Right to Access)
- POPIA Section 23 violation (Right of access)
- Cannot respond to data subject access requests (DSARs)
- Regulatory fines possible
- User trust issues
- Privacy Policy false promise

**Current State:** Not implemented
- No export API endpoint
- No data compilation logic
- No export UI in account settings
- Listed as "Medium priority" in compliance plan
- Privacy Policy promises the right (user expectation created)

---

## Legal Requirements

### GDPR Art. 15 - Right of Access

Users have the right to obtain:
1. **Confirmation** that personal data is being processed
2. **Copy** of the personal data
3. **Information** about:
   - Purposes of processing
   - Categories of data
   - Recipients of data
   - Retention periods
   - Rights (rectification, erasure, restriction, objection)
   - Right to lodge complaint with supervisory authority

### Response Timeline

- **Deadline:** 1 month from request (extendable to 3 months if complex)
- **Format:** Machine-readable format (JSON preferred)
- **Cost:** First copy must be free

### POPIA Section 23 - Right of Access

Similar requirements for South African users.

---

## Implementation Plan

### Phase 1: Backend Data Export Service (Day 1-3, 12 hours)

**Step 1.1: Create Data Export Models**

Create: `backend/app/models/data_export.py`

```python
"""
Data Export Models
For GDPR Art. 15 Right to Access compliance.
"""
from datetime import datetime
from typing import Optional, Dict, List
from pydantic import BaseModel, Field
from enum import Enum


class ExportStatus(str, Enum):
    """Export job status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


class DataExportRequest(BaseModel):
    """Data export request model."""
    user_id: str
    request_date: datetime = Field(default_factory=datetime.utcnow)
    status: ExportStatus = ExportStatus.PENDING
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None  # Link expires 48 hours after completion
    download_url: Optional[str] = None
    file_size_bytes: Optional[int] = None
    error_message: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "status": "completed",
                "download_url": "https://app.serelo.artemisinnovations.co.za//exports/abc123.json",
                "file_size_bytes": 524288,
                "expires_at": "2025-10-23T10:00:00Z"
            }
        }


class UserDataExport(BaseModel):
    """Complete user data export package."""
    export_metadata: Dict
    user_profile: Dict
    projects: List[Dict]
    sources_summary: List[Dict]  # Don't include full file content
    posts: List[Dict]
    connected_accounts: List[Dict]
    subscriptions: List[Dict]
    payment_transactions: List[Dict]
    usage_records: List[Dict]
    scheduled_posts: List[Dict]
    audit_logs: List[Dict]  # Last 90 days only

    class Config:
        schema_extra = {
            "example": {
                "export_metadata": {
                    "exported_at": "2025-10-21T10:00:00Z",
                    "export_version": "1.0",
                    "gdpr_compliance": True,
                    "data_controller": "Artemis Innovations",
                    "total_records": 156
                },
                "user_profile": {
                    "user_id": "507f1f77bcf86cd799439011",
                    "email": "user@example.com",
                    "created_at": "2025-01-15T12:00:00Z",
                    "plan": "premium"
                }
            }
        }
```

**Step 1.2: Create Data Export Service**

Create: `backend/app/services/data_export_service.py`

```python
"""
Data Export Service
Compiles user data for GDPR Art. 15 compliance.
"""
from typing import Dict, List
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import json
import os
from pathlib import Path

from app.models.data_export import UserDataExport, DataExportRequest, ExportStatus
from app.core.security import hash_sensitive_field


class DataExportService:
    """Handle data export requests for GDPR compliance."""

    EXPORT_EXPIRY_HOURS = 48  # Download link expires after 48 hours
    EXPORT_DIR = Path("/exports")  # Volume mount in production

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.export_requests = db.data_export_requests

        # Ensure export directory exists
        self.EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    async def initialize(self):
        """Create indexes for export requests."""
        # Index on user_id
        await self.export_requests.create_index("user_id")

        # TTL index to auto-delete expired exports
        await self.export_requests.create_index(
            "expires_at",
            expireAfterSeconds=0
        )

    async def request_export(self, user_id: str) -> DataExportRequest:
        """
        Create data export request.

        Args:
            user_id: User requesting export

        Returns:
            DataExportRequest: Export request details
        """
        # Check for recent pending/processing requests
        existing = await self.export_requests.find_one({
            "user_id": user_id,
            "status": {"$in": [ExportStatus.PENDING, ExportStatus.PROCESSING]}
        })

        if existing:
            return DataExportRequest(**existing)

        # Create new export request
        export_request = DataExportRequest(user_id=user_id)

        await self.export_requests.insert_one(export_request.dict())

        return export_request

    async def compile_user_data(self, user_id: str) -> UserDataExport:
        """
        Compile all user data from database.

        This is the core data aggregation function.

        Args:
            user_id: User ID to export data for

        Returns:
            UserDataExport: Complete data package
        """
        user_oid = ObjectId(user_id)

        # Export metadata
        export_metadata = {
            "exported_at": datetime.utcnow().isoformat(),
            "export_version": "1.0",
            "gdpr_compliance": True,
            "popia_compliance": True,
            "data_controller": "Artemis Innovations (Pty) Ltd",
            "data_controller_address": "[Company Address], South Africa",
            "contact_email": "privacy@serelo.artemisinnovations.co.za",
            "data_protection_officer": "dpo@serelo.artemisinnovations.co.za",
            "user_rights": [
                "Right to rectification (GDPR Art. 16)",
                "Right to erasure (GDPR Art. 17)",
                "Right to restriction (GDPR Art. 18)",
                "Right to data portability (GDPR Art. 20)",
                "Right to object (GDPR Art. 21)"
            ],
            "retention_policy": "Data retained as per retention policy documented at https://serelo.artemisinnovations.co.za/data-retention"
        }

        # User profile
        user = await self.db.users.find_one({"_id": user_oid})
        user_profile = {
            "user_id": str(user["_id"]),
            "email": user["email"],
            "name": user.get("name"),
            "plan": user.get("plan", "free"),
            "created_at": user["created_at"].isoformat() if "created_at" in user else None,
            "email_verified": user.get("email_verified", False),
            "account_status": "active",
            "oauth_providers": [conn["provider"] for conn in user.get("social_connections", [])]
        }
        # Don't include: hashed_password (security), refresh_tokens (security)

        # Projects
        projects_cursor = self.db.projects.find({"userId": user_oid})
        projects = []
        async for project in projects_cursor:
            projects.append({
                "project_id": str(project["_id"]),
                "name": project["name"],
                "description": project.get("description"),
                "brand_voice": project.get("brandVoice"),
                "target_audience": project.get("targetAudience"),
                "created_at": project["createdAt"].isoformat() if "createdAt" in project else None,
                "updated_at": project.get("updatedAt").isoformat() if project.get("updatedAt") else None
            })

        export_metadata["total_projects"] = len(projects)

        # Sources (summary only, not full content)
        sources_cursor = self.db.sources.find({"userId": user_oid})
        sources_summary = []
        async for source in sources_cursor:
            sources_summary.append({
                "source_id": str(source["_id"]),
                "project_id": str(source["projectId"]),
                "filename": source["filename"],
                "file_type": source.get("fileType"),
                "file_size_bytes": source.get("fileSize"),
                "upload_date": source["uploadedAt"].isoformat() if "uploadedAt" in source else None,
                "status": source.get("status"),
                "word_count": source.get("wordCount"),
                # Note: parsedText not included to keep export size reasonable
                # Users can download original files from project page
            })

        export_metadata["total_sources"] = len(sources_summary)

        # Posts
        posts_cursor = self.db.posts.find({"userId": user_oid})
        posts = []
        async for post in posts_cursor:
            posts.append({
                "post_id": str(post["_id"]),
                "project_id": str(post["projectId"]),
                "title": post.get("title"),
                "status": post.get("status"),
                "created_at": post["createdAt"].isoformat() if "createdAt" in post else None,
                "word_count": post.get("wordCount"),
                "published_at": post.get("publishedAt").isoformat() if post.get("publishedAt") else None,
                # Include first 200 chars as preview
                "content_preview": post.get("bodyMd", "")[:200] if post.get("bodyMd") else None,
                # Full content available in platform, not exported to keep size down
            })

        export_metadata["total_posts"] = len(posts)

        # Connected accounts (no tokens!)
        accounts_cursor = self.db.connected_accounts.find({"userId": user_oid})
        connected_accounts = []
        async for account in accounts_cursor:
            connected_accounts.append({
                "account_id": str(account["_id"]),
                "platform": account["platform"],
                "profile_name": account.get("profileName"),
                "profile_id": account.get("profileId"),
                "connected_at": account["createdAt"].isoformat() if "createdAt" in account else None,
                "status": account.get("status", "active"),
                # Note: encryptedAccessToken excluded for security
            })

        export_metadata["total_connected_accounts"] = len(connected_accounts)

        # Subscriptions
        subscriptions_cursor = self.db.subscriptions.find({"userId": user_oid})
        subscriptions = []
        async for sub in subscriptions_cursor:
            subscriptions.append({
                "subscription_id": str(sub["_id"]),
                "plan": sub.get("plan"),
                "status": sub.get("status"),
                "start_date": sub.get("startDate").isoformat() if sub.get("startDate") else None,
                "end_date": sub.get("endDate").isoformat() if sub.get("endDate") else None,
                "paystack_subscription_id": sub.get("paystack_subscription_id")
            })

        # Payment transactions
        transactions_cursor = self.db.payment_transactions.find({"userId": user_oid})
        payment_transactions = []
        async for txn in transactions_cursor:
            payment_transactions.append({
                "transaction_id": str(txn["_id"]),
                "amount": txn.get("amount"),
                "currency": txn.get("currency", "ZAR"),
                "status": txn.get("status"),
                "transaction_date": txn.get("createdAt").isoformat() if txn.get("createdAt") else None,
                "payment_method": txn.get("payment_method"),
                "reference": txn.get("reference")
            })

        export_metadata["total_transactions"] = len(payment_transactions)

        # Usage records
        usage_cursor = self.db.usage_records.find({"userId": user_oid})
        usage_records = []
        async for record in usage_cursor:
            usage_records.append({
                "record_id": str(record["_id"]),
                "resource_type": record.get("resourceType"),
                "count": record.get("count"),
                "period_start": record.get("periodStart").isoformat() if record.get("periodStart") else None,
                "reset_at": record.get("resetAt").isoformat() if record.get("resetAt") else None
            })

        # Scheduled posts
        scheduled_cursor = self.db.scheduled_posts.find({"userId": user_oid})
        scheduled_posts = []
        async for scheduled in scheduled_cursor:
            scheduled_posts.append({
                "scheduled_post_id": str(scheduled["_id"]),
                "post_id": str(scheduled["postId"]),
                "publish_at": scheduled["publishAt"].isoformat() if "publishAt" in scheduled else None,
                "status": scheduled.get("status"),
                "account_ids": [str(aid) for aid in scheduled.get("accountIds", [])],
                "published_at": scheduled.get("publishedAt").isoformat() if scheduled.get("publishedAt") else None
            })

        # Audit logs (last 90 days only)
        ninety_days_ago = datetime.utcnow() - timedelta(days=90)
        audit_cursor = self.db.audit_logs.find({
            "userId": user_oid,
            "timestamp": {"$gte": ninety_days_ago}
        }).sort("timestamp", -1).limit(1000)  # Max 1000 records

        audit_logs = []
        async for log in audit_cursor:
            audit_logs.append({
                "timestamp": log["timestamp"].isoformat() if "timestamp" in log else None,
                "action": log.get("action"),
                "resource_type": log.get("resourceType"),
                "resource_id": str(log["resourceId"]) if log.get("resourceId") else None,
                "outcome": log.get("outcome"),
                # metadata excluded if contains PII
            })

        export_metadata["total_audit_logs"] = len(audit_logs)
        export_metadata["audit_logs_period"] = "Last 90 days"

        # Compile final export
        return UserDataExport(
            export_metadata=export_metadata,
            user_profile=user_profile,
            projects=projects,
            sources_summary=sources_summary,
            posts=posts,
            connected_accounts=connected_accounts,
            subscriptions=subscriptions,
            payment_transactions=payment_transactions,
            usage_records=usage_records,
            scheduled_posts=scheduled_posts,
            audit_logs=audit_logs
        )

    async def generate_export_file(self, user_id: str) -> str:
        """
        Generate JSON export file.

        Args:
            user_id: User ID

        Returns:
            str: Path to generated file
        """
        # Compile data
        data_export = await self.compile_user_data(user_id)

        # Generate filename
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"serelo_data_export_{user_id}_{timestamp}.json"
        filepath = self.EXPORT_DIR / filename

        # Write JSON file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data_export.dict(), f, indent=2, ensure_ascii=False)

        return str(filepath)

    async def complete_export(
        self,
        user_id: str,
        filepath: str,
        download_url: str
    ):
        """
        Mark export as completed.

        Args:
            user_id: User ID
            filepath: Path to generated file
            download_url: URL for user to download
        """
        file_size = os.path.getsize(filepath)
        expires_at = datetime.utcnow() + timedelta(hours=self.EXPORT_EXPIRY_HOURS)

        await self.export_requests.update_one(
            {
                "user_id": user_id,
                "status": ExportStatus.PROCESSING
            },
            {
                "$set": {
                    "status": ExportStatus.COMPLETED,
                    "completed_at": datetime.utcnow(),
                    "expires_at": expires_at,
                    "download_url": download_url,
                    "file_size_bytes": file_size
                }
            }
        )

    async def get_export_status(self, user_id: str) -> DataExportRequest:
        """Get latest export request status."""
        request = await self.export_requests.find_one(
            {"user_id": user_id},
            sort=[("request_date", -1)]
        )

        if request:
            return DataExportRequest(**request)

        return None
```

**Step 1.3: Create Celery Task**

Create: `backend/app/tasks/data_export.py`

```python
"""
Data Export Background Tasks
"""
from celery import shared_task
import logging
from datetime import datetime

from app.core.database import get_database
from app.services.data_export_service import DataExportService
from app.models.data_export import ExportStatus

logger = logging.getLogger(__name__)


@shared_task(name="generate_data_export")
def generate_data_export(user_id: str):
    """
    Generate user data export in background.

    Args:
        user_id: User ID to export data for
    """
    logger.info(f"Starting data export for user {user_id}")

    try:
        # Get database connection
        db = get_database()
        export_service = DataExportService(db)

        # Update status to processing
        db.data_export_requests.update_one(
            {"user_id": user_id, "status": ExportStatus.PENDING},
            {"$set": {"status": ExportStatus.PROCESSING}}
        )

        # Generate export file
        filepath = export_service.generate_export_file(user_id)

        # Generate download URL (presigned or direct)
        # In production, upload to MinIO/S3 and generate presigned URL
        filename = filepath.split("/")[-1]
        download_url = f"https://serelo.artemisinnovations.co.za/exports/{filename}"

        # Mark as completed
        export_service.complete_export(user_id, filepath, download_url)

        # Send email notification
        from app.services.email_service import EmailService
        email_service = EmailService()

        user = db.users.find_one({"_id": user_id})
        email_service.send_export_ready_email(
            to_email=user["email"],
            download_url=download_url,
            expires_hours=48
        )

        logger.info(f"Data export completed for user {user_id}")

    except Exception as e:
        logger.error(f"Data export failed for user {user_id}: {e}")

        # Update status to failed
        db.data_export_requests.update_one(
            {"user_id": user_id, "status": ExportStatus.PROCESSING},
            {"$set": {
                "status": ExportStatus.FAILED,
                "error_message": str(e)
            }}
        )
```

**Step 1.4: Create API Endpoints**

Create: `backend/app/api/v1/data_export.py`

```python
"""
Data Export API Endpoints
GDPR Art. 15 Right to Access compliance.
"""
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.core.auth import get_current_user
from app.models.user import User
from app.models.data_export import DataExportRequest
from app.services.data_export_service import DataExportService
from app.tasks.data_export import generate_data_export

router = APIRouter(prefix="/users/me/export", tags=["data-export"])


@router.post("", response_model=DataExportRequest)
async def request_data_export(
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Request data export (GDPR Art. 15).

    Generates a complete copy of user's personal data.
    Process is async; user receives email when ready.
    """
    export_service = DataExportService(db)

    # Create export request
    export_request = await export_service.request_export(str(current_user.id))

    # Queue background task
    generate_data_export.delay(str(current_user.id))

    return export_request


@router.get("/status", response_model=DataExportRequest)
async def get_export_status(
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get status of latest data export request.
    """
    export_service = DataExportService(db)

    status = await export_service.get_export_status(str(current_user.id))

    if not status:
        raise HTTPException(status_code=404, detail="No export request found")

    return status
```

Register in `backend/app/main.py`:

```python
from app.api.v1 import data_export

app.include_router(data_export.router, prefix="/api/v1")
```

---

### Phase 2: Frontend UI (Day 4-5, 8 hours)

**Step 2.1: Create Data Export Component**

Create: `frontend/src/components/settings/DataExport.tsx`

```typescript
/**
 * Data Export Component
 * GDPR Art. 15 Right to Access
 */
import React, { useState, useEffect } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import axios from 'axios';
import './DataExport.css';

interface ExportStatus {
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'expired';
  request_date: string;
  completed_at?: string;
  expires_at?: string;
  download_url?: string;
  file_size_bytes?: number;
  error_message?: string;
}

export const DataExport: React.FC = () => {
  const [showInfo, setShowInfo] = useState(false);

  // Query export status
  const { data: exportStatus, refetch: refetchStatus } = useQuery<ExportStatus>({
    queryKey: ['export-status'],
    queryFn: async () => {
      try {
        const response = await axios.get('/api/v1/users/me/export/status');
        return response.data;
      } catch (error: any) {
        if (error.response?.status === 404) {
          return null; // No export yet
        }
        throw error;
      }
    },
    refetchInterval: (data) => {
      // Poll every 5 seconds if processing
      if (data?.status === 'processing' || data?.status === 'pending') {
        return 5000;
      }
      return false;
    },
  });

  // Request export mutation
  const requestExport = useMutation({
    mutationFn: async () => {
      const response = await axios.post('/api/v1/users/me/export');
      return response.data;
    },
    onSuccess: () => {
      refetchStatus();
    },
  });

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(2)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const getTimeRemaining = (expiresAt: string) => {
    const now = new Date().getTime();
    const expiry = new Date(expiresAt).getTime();
    const hours = Math.floor((expiry - now) / (1000 * 60 * 60));
    return hours > 0 ? `${hours} hours` : 'Expired';
  };

  return (
    <div className="data-export">
      <div className="data-export__header">
        <h2>Download Your Data</h2>
        <button
          className="btn-link"
          onClick={() => setShowInfo(!showInfo)}
        >
          {showInfo ? 'Hide' : 'Show'} Information
        </button>
      </div>

      {showInfo && (
        <div className="data-export__info">
          <h3>Your Right to Access</h3>
          <p>
            Under GDPR Article 15 and POPIA Section 23, you have the right to obtain a copy
            of your personal data that we process.
          </p>
          <p>Your data export includes:</p>
          <ul>
            <li>User profile information</li>
            <li>All projects and their settings</li>
            <li>Generated posts (previews)</li>
            <li>Connected social media accounts (no tokens)</li>
            <li>Subscription and payment history</li>
            <li>Usage records</li>
            <li>Recent activity logs (last 90 days)</li>
          </ul>
          <p>
            <strong>Note:</strong> Your data export will be available for 48 hours after
            generation. The export is in JSON format.
          </p>
        </div>
      )}

      <div className="data-export__content">
        {!exportStatus && (
          <div className="data-export__empty">
            <p>You haven't requested a data export yet.</p>
            <button
              className="btn btn-primary"
              onClick={() => requestExport.mutate()}
              disabled={requestExport.isLoading}
            >
              {requestExport.isLoading ? 'Requesting...' : 'Request Data Export'}
            </button>
          </div>
        )}

        {exportStatus?.status === 'pending' && (
          <div className="data-export__status data-export__status--pending">
            <div className="spinner"></div>
            <h3>Export Requested</h3>
            <p>Your data export has been queued. This usually takes 1-2 minutes.</p>
            <small>Requested: {formatDate(exportStatus.request_date)}</small>
          </div>
        )}

        {exportStatus?.status === 'processing' && (
          <div className="data-export__status data-export__status--processing">
            <div className="spinner"></div>
            <h3>Generating Export</h3>
            <p>We're compiling your data. This may take a few minutes.</p>
            <small>Started: {formatDate(exportStatus.request_date)}</small>
          </div>
        )}

        {exportStatus?.status === 'completed' && (
          <div className="data-export__status data-export__status--completed">
            <div className="icon-success">✓</div>
            <h3>Export Ready</h3>
            <p>Your data export is ready for download.</p>

            <div className="export-details">
              <div className="export-detail">
                <span className="label">File Size:</span>
                <span className="value">{formatFileSize(exportStatus.file_size_bytes!)}</span>
              </div>
              <div className="export-detail">
                <span className="label">Completed:</span>
                <span className="value">{formatDate(exportStatus.completed_at!)}</span>
              </div>
              <div className="export-detail">
                <span className="label">Expires In:</span>
                <span className="value">{getTimeRemaining(exportStatus.expires_at!)}</span>
              </div>
            </div>

            <a
              href={exportStatus.download_url}
              className="btn btn-primary"
              download
            >
              Download Export (JSON)
            </a>

            <button
              className="btn btn-secondary"
              onClick={() => requestExport.mutate()}
              disabled={requestExport.isLoading}
            >
              Request New Export
            </button>
          </div>
        )}

        {exportStatus?.status === 'failed' && (
          <div className="data-export__status data-export__status--failed">
            <div className="icon-error">✗</div>
            <h3>Export Failed</h3>
            <p>There was an error generating your data export.</p>
            {exportStatus.error_message && (
              <pre className="error-message">{exportStatus.error_message}</pre>
            )}
            <button
              className="btn btn-primary"
              onClick={() => requestExport.mutate()}
            >
              Try Again
            </button>
          </div>
        )}

        {exportStatus?.status === 'expired' && (
          <div className="data-export__status data-export__status--expired">
            <div className="icon-warning">⚠</div>
            <h3>Export Expired</h3>
            <p>Your previous export has expired. Request a new export to download your data.</p>
            <button
              className="btn btn-primary"
              onClick={() => requestExport.mutate()}
            >
              Request New Export
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
```

**Step 2.2: Add to Account Settings**

Update: `frontend/src/pages/settings/AccountSettings.tsx`

```typescript
import { DataExport } from '../../components/settings/DataExport';

export const AccountSettings: React.FC = () => {
  return (
    <div className="account-settings">
      {/* ... existing sections ... */}

      <section className="settings-section">
        <DataExport />
      </section>

      {/* ... rest of settings ... */}
    </div>
  );
};
```

---

### Phase 3: Email Notifications (Day 6, 2 hours)

**Step 3.1: Create Email Template**

Update: `backend/app/services/email_service.py`

```python
def send_export_ready_email(
    self,
    to_email: str,
    download_url: str,
    expires_hours: int = 48
):
    """
    Send email when data export is ready.

    Args:
        to_email: User email
        download_url: URL to download export
        expires_hours: Hours until link expires
    """
    subject = "Your Data Export is Ready"

    html_body = f"""
    <html>
      <body>
        <h2>Your Data Export is Ready</h2>
        <p>We've completed your data export request. Your personal data is ready to download.</p>

        <p>
          <a href="{download_url}" style="background-color: #3b82f6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
            Download Your Data
          </a>
        </p>

        <p><strong>Important:</strong> This download link will expire in {expires_hours} hours.</p>

        <h3>What's Included?</h3>
        <ul>
          <li>Your profile information</li>
          <li>Projects and settings</li>
          <li>Generated posts (previews)</li>
          <li>Subscription and payment history</li>
          <li>Account activity (last 90 days)</li>
        </ul>

        <p>The export is in JSON format, which can be opened with any text editor or JSON viewer.</p>

        <p>If you didn't request this export, please contact us immediately at privacy@serelo.artemisinnovations.co.za</p>

        <p>Best regards,<br>The Serelo Team</p>
      </body>
    </html>
    """

    self.send_email(to_email, subject, html_body)
```

---

## Verification Checklist

- [ ] Data export models created
- [ ] Data export service implemented
- [ ] All user data collections included in export
- [ ] Sensitive data excluded (passwords, tokens)
- [ ] Celery background task created
- [ ] API endpoints implemented (/export, /export/status)
- [ ] Frontend UI component created
- [ ] Export status polling implemented
- [ ] Email notification sent when ready
- [ ] Download link expires after 48 hours
- [ ] TTL index auto-deletes expired exports
- [ ] Export includes GDPR compliance metadata
- [ ] User rights documented in export
- [ ] Team tested full export process
- [ ] Privacy Policy updated to reference feature

---

## Testing

### Test Data Export

```powershell
# Request export
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/users/me/export" `
  -Method POST `
  -Headers @{"Authorization"="Bearer $token"}

# Check status
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/users/me/export/status" `
  -Headers @{"Authorization"="Bearer $token"}

# Verify JSON structure
$export = Get-Content "exports/serelo_data_export_*.json" | ConvertFrom-Json
$export.export_metadata
$export.user_profile
$export.projects.Count
```

---

## Success Criteria

This task is complete when:

1. ✅ User can request data export from account settings
2. ✅ Export generated in background (async)
3. ✅ All user data collections included
4. ✅ Export format is machine-readable JSON
5. ✅ Email notification sent when ready
6. ✅ Download link expires after 48 hours
7. ✅ Sensitive data excluded (passwords, tokens)
8. ✅ GDPR compliance metadata included
9. ✅ Export file size reasonable (< 10MB for typical user)
10. ✅ Response time < 5 minutes for 90% of exports

**Estimated Total Time:** 1 week (5 days, 1 engineer)

---

## Related Gaps

- **GAP-C03:** Account deletion (provides data before deletion)
- **GAP-C02:** Data retention (export respects retention periods)
- **GAP-C06:** Privacy Policy (references this feature)

---

**Status:** � In Progress
**Assigned To:** Backend Team, Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
