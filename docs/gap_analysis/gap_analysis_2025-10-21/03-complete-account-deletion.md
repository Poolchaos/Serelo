# Implementation Plan: Complete Account Deletion (Right to Erasure)

**Gap ID:** GAP-C03
**Priority:** CRITICAL
**Category:** Legal & Compliance (GDPR Art. 17, POPIA Section 24)
**Estimated Effort:** 2 weeks
**Dependencies:** None

---

## Overview

**Problem:** User account deletion is partially implemented but does not cascade to all related data. This violates GDPR Article 17 (Right to Erasure) and POPIA Section 24.

**Risk Level:** CRITICAL
- GDPR Art. 17 violation (up to 4% global revenue fine)
- Users exercising deletion rights will find data remains
- Audit trail shows incomplete deletion
- Legal liability if data breach occurs after "deletion"

**Legal Conflict:** Billing records must be retained 7 years per South African tax law, but must be pseudonymized to comply with GDPR.

---

## Current State Analysis

### Existing Deletion Coverage

**✅ Currently Deleted:**
- User document from `users` collection
- Projects (cascade implemented)
- Sources (S3 + MongoDB cascade)
- Posts (cascade implemented)

**❌ NOT Currently Deleted:**
- `subscriptions` - Active/cancelled subscriptions remain
- `payment_transactions` - Payment history remains (MUST pseudonymize, not delete)
- `usage_records` - Quota tracking data
- `connected_accounts` - OAuth tokens not revoked
- `scheduled_posts` - Future scheduled content
- `audit_logs` - Contains user_id references
- `jobs` - Generation job history
- Social media OAuth tokens (external APIs)

### Data Retention Requirements

| Data Type | Legal Requirement | Implementation |
|-----------|------------------|----------------|
| User profile | Delete on request | ✅ Full deletion |
| Projects/posts | Delete on request | ✅ Full deletion |
| Billing records | 7 years (ZA tax law) | ⚠️ Pseudonymize, keep metadata |
| Audit logs | 90 days (compliance) | ⚠️ Pseudonymize user_id |
| OAuth tokens | Revoke immediately | ❌ Not implemented |
| Scheduled posts | Cancel/delete | ❌ Not implemented |

---

## Implementation Plan

### Phase 1: Design Deletion Strategy (Day 1, 4 hours)

**Step 1.1: Define Deletion Stages**

**Stage 1: Soft Delete (30-day cooling-off period)**
- Mark account as `status: "pending_deletion"`
- User can still login and cancel deletion
- No new content creation allowed
- Scheduled posts paused

**Stage 2: Hard Delete (After 30 days OR immediate if user confirms)**
- Revoke OAuth tokens
- Cancel subscriptions
- Delete/pseudonymize all data
- Permanent and irreversible

**Step 1.2: Create User Status Enum**

Update: `backend/app/models/user.py`

```python
from enum import Enum

class UserStatus(str, Enum):
    ACTIVE = "active"
    PENDING_DELETION = "pending_deletion"
    DELETED = "deleted"
    SUSPENDED = "suspended"  # For future use

# Add to User model
class User(BaseModel):
    # ... existing fields ...
    status: UserStatus = UserStatus.ACTIVE
    deletion_requested_at: Optional[datetime] = None
    deletion_scheduled_at: Optional[datetime] = None
    deletion_reason: Optional[str] = None
```

---

### Phase 2: Implement OAuth Token Revocation (Day 2, 4 hours)

**Step 2.1: Create OAuth Revocation Service**

Create: `backend/app/services/oauth_revocation_service.py`

```python
"""
OAuth Token Revocation Service
Revokes OAuth tokens from external providers before account deletion.
"""
import logging
from typing import List, Dict, Any
import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings

logger = logging.getLogger(__name__)


class OAuthRevocationService:
    """Revokes OAuth tokens from connected social media accounts."""

    async def revoke_all_user_tokens(
        self,
        user_id: str,
        db: AsyncIOMotorDatabase
    ) -> Dict[str, bool]:
        """
        Revoke all OAuth tokens for a user.

        Returns:
            Dict mapping provider to revocation success status
        """
        results = {}

        # Get all connected accounts
        connected_accounts = await db.connected_accounts.find({
            "userId": user_id
        }).to_list(length=None)

        logger.info(f"Revoking OAuth tokens for user {user_id}", extra={
            "user_id": user_id,
            "account_count": len(connected_accounts)
        })

        for account in connected_accounts:
            platform = account.get("platform")

            try:
                success = await self._revoke_token(account)
                results[platform] = success

                if success:
                    logger.info(f"Revoked {platform} token", extra={
                        "user_id": user_id,
                        "platform": platform
                    })
                else:
                    logger.warning(f"Failed to revoke {platform} token", extra={
                        "user_id": user_id,
                        "platform": platform
                    })
            except Exception as e:
                logger.error(f"Error revoking {platform} token: {e}", extra={
                    "user_id": user_id,
                    "platform": platform
                })
                results[platform] = False

        return results

    async def _revoke_token(self, account: Dict[str, Any]) -> bool:
        """Revoke token for a specific account."""
        platform = account.get("platform")
        access_token = account.get("accessToken")

        if not access_token:
            logger.warning(f"No access token for {platform} account")
            return True  # Nothing to revoke

        # Decrypt token if encrypted
        from app.services.encryption_service import decrypt_token
        decrypted_token = decrypt_token(access_token)

        if platform == "facebook":
            return await self._revoke_facebook_token(decrypted_token)
        elif platform == "linkedin":
            return await self._revoke_linkedin_token(decrypted_token)
        else:
            logger.warning(f"Unknown platform: {platform}")
            return False

    async def _revoke_facebook_token(self, access_token: str) -> bool:
        """
        Revoke Facebook access token.
        https://developers.facebook.com/docs/facebook-login/permissions/requesting-and-revoking
        """
        try:
            url = "https://graph.facebook.com/v18.0/me/permissions"

            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    url,
                    params={"access_token": access_token},
                    timeout=10.0
                )

                if response.status_code == 200:
                    return True
                else:
                    logger.warning(f"Facebook revocation failed: {response.status_code}")
                    return False

        except Exception as e:
            logger.error(f"Facebook revocation error: {e}")
            return False

    async def _revoke_linkedin_token(self, access_token: str) -> bool:
        """
        Revoke LinkedIn access token.
        https://docs.microsoft.com/en-us/linkedin/shared/authentication/token-revocation
        """
        try:
            url = "https://www.linkedin.com/oauth/v2/revoke"

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    data={
                        "client_id": settings.LINKEDIN_APP_ID,
                        "client_secret": settings.LINKEDIN_APP_SECRET,
                        "token": access_token
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=10.0
                )

                if response.status_code == 200:
                    return True
                else:
                    logger.warning(f"LinkedIn revocation failed: {response.status_code}")
                    return False

        except Exception as e:
            logger.error(f"LinkedIn revocation error: {e}")
            return False


# Singleton instance
oauth_revocation_service = OAuthRevocationService()
```

**Step 2.2: Create Tests**

Create: `backend/tests/services/test_oauth_revocation_service.py`

```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.oauth_revocation_service import OAuthRevocationService


@pytest.fixture
def revocation_service():
    return OAuthRevocationService()


@pytest.fixture
def mock_db():
    db = MagicMock()
    return db


@pytest.mark.asyncio
async def test_revoke_all_user_tokens_success(revocation_service, mock_db):
    """Test successful revocation of all tokens."""
    # Mock connected accounts
    mock_accounts = [
        {"userId": "user123", "platform": "facebook", "accessToken": "encrypted_fb_token"},
        {"userId": "user123", "platform": "linkedin", "accessToken": "encrypted_li_token"}
    ]

    mock_cursor = AsyncMock()
    mock_cursor.to_list = AsyncMock(return_value=mock_accounts)
    mock_db.connected_accounts.find.return_value = mock_cursor

    # Mock revocation success
    with patch.object(revocation_service, '_revoke_token', return_value=True):
        results = await revocation_service.revoke_all_user_tokens("user123", mock_db)

    assert results["facebook"] is True
    assert results["linkedin"] is True


@pytest.mark.asyncio
async def test_revoke_token_no_access_token(revocation_service):
    """Test revocation when no access token exists."""
    account = {"platform": "facebook", "accessToken": None}

    result = await revocation_service._revoke_token(account)

    assert result is True  # Nothing to revoke is considered success


@pytest.mark.asyncio
async def test_revoke_facebook_token_success(revocation_service):
    """Test Facebook token revocation."""
    with patch('httpx.AsyncClient') as mock_client_class:
        mock_client = AsyncMock()
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_client.__aenter__.return_value.delete = AsyncMock(return_value=mock_response)
        mock_client_class.return_value = mock_client

        result = await revocation_service._revoke_facebook_token("fake_token")

        assert result is True


@pytest.mark.asyncio
async def test_revoke_facebook_token_failure(revocation_service):
    """Test Facebook token revocation failure."""
    with patch('httpx.AsyncClient') as mock_client_class:
        mock_client = AsyncMock()
        mock_response = AsyncMock()
        mock_response.status_code = 400
        mock_client.__aenter__.return_value.delete = AsyncMock(return_value=mock_response)
        mock_client_class.return_value = mock_client

        result = await revocation_service._revoke_facebook_token("fake_token")

        assert result is False
```

---

### Phase 3: Implement Billing Data Pseudonymization (Day 3-4, 8 hours)

**Step 3.1: Create Pseudonymization Service**

Create: `backend/app/services/data_anonymization_service.py`

```python
"""
Data Anonymization Service
Pseudonymizes billing records to comply with tax law while respecting GDPR.
"""
import logging
from datetime import datetime
from typing import Dict, Any
import hashlib
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

logger = logging.getLogger(__name__)


class DataAnonymizationService:
    """Anonymizes user data while preserving required records."""

    def generate_pseudonym(self, user_id: str) -> str:
        """
        Generate consistent pseudonym for a user.
        Format: DELETED_USER_{short_hash}
        """
        hash_obj = hashlib.sha256(user_id.encode())
        short_hash = hash_obj.hexdigest()[:12]
        return f"DELETED_USER_{short_hash}"

    async def anonymize_payment_history(
        self,
        user_id: str,
        db: AsyncIOMotorDatabase
    ) -> Dict[str, int]:
        """
        Anonymize payment transactions while retaining records for tax compliance.

        Keeps:
        - Transaction amounts, dates, status (tax records)
        - Reference numbers for reconciliation

        Removes:
        - Email address → pseudonym
        - User name → "Deleted User"
        - Paystack customer code → NULL

        Returns:
            Dict with count of anonymized records
        """
        pseudonym = self.generate_pseudonym(user_id)

        # Anonymize payment_transactions
        transactions_result = await db.payment_transactions.update_many(
            {"user_id": ObjectId(user_id)},
            {
                "$set": {
                    "email": pseudonym + "@deleted.local",
                    "customer_name": "Deleted User",
                    "paystack_customer_code": None,
                    "anonymized": True,
                    "anonymized_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )

        # Anonymize subscriptions (keep plan history for analytics)
        subscriptions_result = await db.subscriptions.update_many(
            {"user_id": ObjectId(user_id)},
            {
                "$set": {
                    "user_id": ObjectId(user_id),  # Keep for foreign key integrity
                    "paystack_customer_code": None,
                    "paystack_subscription_code": None,
                    "anonymized": True,
                    "anonymized_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )

        logger.info(f"Anonymized billing records for user", extra={
            "user_id": user_id,
            "transactions": transactions_result.modified_count,
            "subscriptions": subscriptions_result.modified_count
        })

        return {
            "payment_transactions": transactions_result.modified_count,
            "subscriptions": subscriptions_result.modified_count
        }

    async def anonymize_audit_logs(
        self,
        user_id: str,
        db: AsyncIOMotorDatabase
    ) -> int:
        """
        Anonymize audit logs while preserving compliance trail.

        Keeps:
        - Action types, timestamps
        - IP hashes (if implemented)

        Removes:
        - Direct user_id → pseudonym
        - Any PII in metadata
        """
        pseudonym = self.generate_pseudonym(user_id)

        result = await db.audit_logs.update_many(
            {"userId": user_id},
            {
                "$set": {
                    "userId": pseudonym,
                    "anonymized": True,
                    "anonymized_at": datetime.utcnow()
                }
            }
        )

        logger.info(f"Anonymized audit logs", extra={
            "user_id": user_id,
            "logs_anonymized": result.modified_count
        })

        return result.modified_count


# Singleton instance
data_anonymization_service = DataAnonymizationService()
```

**Step 3.2: Create Tests**

Create: `backend/tests/services/test_data_anonymization_service.py`

```python
import pytest
from datetime import datetime
from bson import ObjectId
from app.services.data_anonymization_service import DataAnonymizationService


@pytest.fixture
def anonymization_service():
    return DataAnonymizationService()


def test_generate_pseudonym_consistent(anonymization_service):
    """Test that pseudonym generation is consistent."""
    user_id = "507f1f77bcf86cd799439011"

    pseudonym1 = anonymization_service.generate_pseudonym(user_id)
    pseudonym2 = anonymization_service.generate_pseudonym(user_id)

    assert pseudonym1 == pseudonym2
    assert pseudonym1.startswith("DELETED_USER_")
    assert len(pseudonym1) == 25  # "DELETED_USER_" + 12 chars


def test_generate_pseudonym_different_users(anonymization_service):
    """Test that different users get different pseudonyms."""
    user_id_1 = "507f1f77bcf86cd799439011"
    user_id_2 = "507f1f77bcf86cd799439012"

    pseudonym1 = anonymization_service.generate_pseudonym(user_id_1)
    pseudonym2 = anonymization_service.generate_pseudonym(user_id_2)

    assert pseudonym1 != pseudonym2


@pytest.mark.asyncio
async def test_anonymize_payment_history(anonymization_service, mock_db):
    """Test payment history anonymization."""
    user_id = "507f1f77bcf86cd799439011"

    # Mock update results
    mock_db.payment_transactions.update_many = AsyncMock(
        return_value=MagicMock(modified_count=5)
    )
    mock_db.subscriptions.update_many = AsyncMock(
        return_value=MagicMock(modified_count=2)
    )

    result = await anonymization_service.anonymize_payment_history(user_id, mock_db)

    assert result["payment_transactions"] == 5
    assert result["subscriptions"] == 2

    # Verify update_many was called with correct filters
    mock_db.payment_transactions.update_many.assert_called_once()
    mock_db.subscriptions.update_many.assert_called_once()
```

---

### Phase 4: Implement Complete Deletion Service (Day 5-6, 12 hours)

**Step 4.1: Create Comprehensive Deletion Service**

Create: `backend/app/services/account_deletion_service.py`

```python
"""
Account Deletion Service
Handles complete user account deletion with GDPR/POPIA compliance.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.services.oauth_revocation_service import oauth_revocation_service
from app.services.data_anonymization_service import data_anonymization_service
from app.models.user import UserStatus

logger = logging.getLogger(__name__)


class AccountDeletionService:
    """Manages user account deletion lifecycle."""

    COOLING_OFF_PERIOD_DAYS = 30

    async def request_deletion(
        self,
        user_id: str,
        reason: Optional[str],
        db: AsyncIOMotorDatabase
    ) -> Dict[str, Any]:
        """
        Initiate account deletion with cooling-off period.

        Args:
            user_id: User ID to delete
            reason: Optional reason for deletion
            db: Database connection

        Returns:
            Dict with deletion details
        """
        deletion_scheduled_at = datetime.utcnow() + timedelta(
            days=self.COOLING_OFF_PERIOD_DAYS
        )

        # Update user status
        result = await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "status": UserStatus.PENDING_DELETION,
                    "deletion_requested_at": datetime.utcnow(),
                    "deletion_scheduled_at": deletion_scheduled_at,
                    "deletion_reason": reason,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.modified_count == 0:
            raise ValueError(f"User {user_id} not found")

        # Pause all scheduled posts
        await db.scheduled_posts.update_many(
            {"userId": user_id, "status": "scheduled"},
            {
                "$set": {
                    "status": "paused",
                    "paused_reason": "account_deletion_requested",
                    "updated_at": datetime.utcnow()
                }
            }
        )

        logger.info(f"Account deletion requested", extra={
            "user_id": user_id,
            "scheduled_for": deletion_scheduled_at.isoformat(),
            "reason": reason
        })

        return {
            "status": "pending_deletion",
            "deletion_scheduled_at": deletion_scheduled_at,
            "can_cancel_until": deletion_scheduled_at,
            "message": f"Account will be permanently deleted on {deletion_scheduled_at.date()}"
        }

    async def cancel_deletion(
        self,
        user_id: str,
        db: AsyncIOMotorDatabase
    ) -> Dict[str, Any]:
        """
        Cancel pending account deletion (during cooling-off period).
        """
        # Check if deletion is pending
        user = await db.users.find_one({"_id": ObjectId(user_id)})

        if not user:
            raise ValueError(f"User {user_id} not found")

        if user.get("status") != UserStatus.PENDING_DELETION:
            raise ValueError("Account deletion is not pending")

        # Check if still within cooling-off period
        deletion_scheduled_at = user.get("deletion_scheduled_at")
        if deletion_scheduled_at and datetime.utcnow() > deletion_scheduled_at:
            raise ValueError("Cooling-off period has expired, cannot cancel deletion")

        # Restore account
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "status": UserStatus.ACTIVE,
                    "updated_at": datetime.utcnow()
                },
                "$unset": {
                    "deletion_requested_at": "",
                    "deletion_scheduled_at": "",
                    "deletion_reason": ""
                }
            }
        )

        # Resume scheduled posts
        await db.scheduled_posts.update_many(
            {"userId": user_id, "paused_reason": "account_deletion_requested"},
            {
                "$set": {
                    "status": "scheduled",
                    "updated_at": datetime.utcnow()
                },
                "$unset": {"paused_reason": ""}
            }
        )

        logger.info(f"Account deletion cancelled", extra={"user_id": user_id})

        return {
            "status": "active",
            "message": "Account deletion cancelled successfully"
        }

    async def execute_deletion(
        self,
        user_id: str,
        db: AsyncIOMotorDatabase,
        immediate: bool = False
    ) -> Dict[str, Any]:
        """
        Execute complete account deletion.

        Args:
            user_id: User ID to delete
            db: Database connection
            immediate: Skip cooling-off period (user confirmed immediate deletion)

        Returns:
            Dict with deletion summary
        """
        deletion_summary = {
            "user_id": user_id,
            "deleted_at": datetime.utcnow(),
            "collections_deleted": {},
            "collections_anonymized": {},
            "oauth_tokens_revoked": {},
            "errors": []
        }

        # Verify user exists and is in correct state
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise ValueError(f"User {user_id} not found")

        if not immediate and user.get("status") != UserStatus.PENDING_DELETION:
            raise ValueError("Account must be in pending_deletion status")

        logger.info(f"Starting account deletion", extra={
            "user_id": user_id,
            "immediate": immediate
        })

        # Step 1: Revoke OAuth tokens from external providers
        try:
            revocation_results = await oauth_revocation_service.revoke_all_user_tokens(
                user_id, db
            )
            deletion_summary["oauth_tokens_revoked"] = revocation_results
        except Exception as e:
            logger.error(f"OAuth revocation failed: {e}", extra={"user_id": user_id})
            deletion_summary["errors"].append(f"OAuth revocation: {str(e)}")

        # Step 2: Cancel active subscriptions
        try:
            subscriptions = await db.subscriptions.find({
                "user_id": ObjectId(user_id),
                "status": "active"
            }).to_list(length=None)

            for subscription in subscriptions:
                # Cancel with Paystack if applicable
                if subscription.get("paystack_subscription_code"):
                    try:
                        from app.services.paystack_service import paystack_service
                        await paystack_service.cancel_subscription(
                            subscription["paystack_subscription_code"]
                        )
                    except Exception as e:
                        logger.warning(f"Failed to cancel Paystack subscription: {e}")

                # Update in DB
                await db.subscriptions.update_one(
                    {"_id": subscription["_id"]},
                    {
                        "$set": {
                            "status": "cancelled",
                            "cancelled_at": datetime.utcnow(),
                            "cancellation_reason": "account_deleted"
                        }
                    }
                )

            deletion_summary["subscriptions_cancelled"] = len(subscriptions)
        except Exception as e:
            logger.error(f"Subscription cancellation failed: {e}")
            deletion_summary["errors"].append(f"Subscriptions: {str(e)}")

        # Step 3: Anonymize billing records (7-year retention)
        try:
            anonymization_results = await data_anonymization_service.anonymize_payment_history(
                user_id, db
            )
            deletion_summary["collections_anonymized"]["payment_transactions"] = \
                anonymization_results["payment_transactions"]
            deletion_summary["collections_anonymized"]["subscriptions"] = \
                anonymization_results["subscriptions"]
        except Exception as e:
            logger.error(f"Billing anonymization failed: {e}")
            deletion_summary["errors"].append(f"Billing anonymization: {str(e)}")

        # Step 4: Anonymize audit logs (90-day retention)
        try:
            audit_logs_anonymized = await data_anonymization_service.anonymize_audit_logs(
                user_id, db
            )
            deletion_summary["collections_anonymized"]["audit_logs"] = audit_logs_anonymized
        except Exception as e:
            logger.error(f"Audit log anonymization failed: {e}")
            deletion_summary["errors"].append(f"Audit logs: {str(e)}")

        # Step 5: Delete connected accounts
        try:
            result = await db.connected_accounts.delete_many({"userId": user_id})
            deletion_summary["collections_deleted"]["connected_accounts"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Connected accounts: {str(e)}")

        # Step 6: Delete scheduled posts
        try:
            result = await db.scheduled_posts.delete_many({"userId": user_id})
            deletion_summary["collections_deleted"]["scheduled_posts"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Scheduled posts: {str(e)}")

        # Step 7: Delete usage records
        try:
            result = await db.usage_records.delete_many({"userId": user_id})
            deletion_summary["collections_deleted"]["usage_records"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Usage records: {str(e)}")

        # Step 8: Delete jobs
        try:
            result = await db.jobs.delete_many({"userId": user_id})
            deletion_summary["collections_deleted"]["jobs"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Jobs: {str(e)}")

        # Step 9: Delete posts
        try:
            result = await db.posts.delete_many({"userId": user_id})
            deletion_summary["collections_deleted"]["posts"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Posts: {str(e)}")

        # Step 10: Delete sources from S3 and MongoDB
        try:
            sources = await db.sources.find({"projectId": {"$exists": True}}).to_list(length=None)
            # Get all projects for this user
            projects = await db.projects.find({"userId": user_id}).to_list(length=None)
            project_ids = [str(p["_id"]) for p in projects]

            # Delete sources that belong to user's projects
            user_sources = [s for s in sources if str(s.get("projectId")) in project_ids]

            for source in user_sources:
                # Delete from S3/MinIO
                try:
                    from app.services.minio_service import minio_service
                    if source.get("s3Key"):
                        await minio_service.delete_file(source["s3Key"])
                except Exception as e:
                    logger.warning(f"Failed to delete S3 file: {e}")

            result = await db.sources.delete_many({
                "projectId": {"$in": [ObjectId(pid) for pid in project_ids]}
            })
            deletion_summary["collections_deleted"]["sources"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Sources: {str(e)}")

        # Step 11: Delete projects
        try:
            result = await db.projects.delete_many({"userId": user_id})
            deletion_summary["collections_deleted"]["projects"] = result.deleted_count
        except Exception as e:
            deletion_summary["errors"].append(f"Projects: {str(e)}")

        # Step 12: Delete user record (FINAL STEP)
        try:
            result = await db.users.delete_one({"_id": ObjectId(user_id)})
            deletion_summary["collections_deleted"]["users"] = result.deleted_count

            if result.deleted_count == 0:
                raise ValueError("User record not found for deletion")
        except Exception as e:
            deletion_summary["errors"].append(f"User: {str(e)}")
            raise  # Critical error, don't continue

        logger.info(f"Account deletion completed", extra={
            "user_id": user_id,
            "summary": deletion_summary
        })

        return deletion_summary


# Singleton instance
account_deletion_service = AccountDeletionService()
```

---

### Phase 5: Create API Endpoints (Day 7, 4 hours)

**Step 5.1: Add Deletion Endpoints**

Update: `backend/app/api/v1/users.py`

```python
from fastapi import HTTPException, status
from app.services.account_deletion_service import account_deletion_service
from pydantic import BaseModel


class RequestDeletionRequest(BaseModel):
    """Request to delete account."""
    reason: Optional[str] = None
    confirm: bool = False  # Must be True


class RequestDeletionResponse(BaseModel):
    """Response for deletion request."""
    status: str
    deletion_scheduled_at: datetime
    can_cancel_until: datetime
    message: str


@router.post("/me/delete", response_model=RequestDeletionResponse)
async def request_account_deletion(
    request: RequestDeletionRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Request account deletion with 30-day cooling-off period.

    GDPR Art. 17: Right to Erasure
    User can cancel within 30 days.
    """
    if not request.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must confirm account deletion by setting 'confirm' to true"
        )

    try:
        result = await account_deletion_service.request_deletion(
            user_id=str(current_user["_id"]),
            reason=request.reason,
            db=db
        )

        return RequestDeletionResponse(**result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/me/delete/cancel")
async def cancel_account_deletion(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Cancel pending account deletion (within cooling-off period).
    """
    try:
        result = await account_deletion_service.cancel_deletion(
            user_id=str(current_user["_id"]),
            db=db
        )

        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/me")
async def delete_account_immediate(
    confirm: bool = False,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Immediately delete account (no cooling-off period).
    Use with caution - deletion is permanent and immediate.
    """
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must confirm immediate deletion with query param: ?confirm=true"
        )

    try:
        result = await account_deletion_service.execute_deletion(
            user_id=str(current_user["_id"]),
            db=db,
            immediate=True
        )

        return {
            "message": "Account deleted successfully",
            "summary": result
        }
    except Exception as e:
        logger.error(f"Account deletion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Account deletion failed: {str(e)}"
        )
```

---

### Phase 6: Create Scheduled Cleanup Task (Day 8, 4 hours)

**Step 6.1: Create Celery Task**

Create: `backend/app/tasks/account_cleanup.py`

```python
"""
Scheduled Account Cleanup Task
Executes pending account deletions after cooling-off period.
"""
import logging
from datetime import datetime
from celery import shared_task
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.account_deletion_service import account_deletion_service
from app.models.user import UserStatus

logger = logging.getLogger(__name__)


@shared_task(name="cleanup_pending_deletions")
def cleanup_pending_deletions():
    """
    Celery task: Execute account deletions for users past cooling-off period.
    Runs daily at 3 AM UTC.
    """
    import asyncio
    asyncio.run(_cleanup_pending_deletions_async())


async def _cleanup_pending_deletions_async():
    """Async implementation of cleanup task."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    try:
        # Find users pending deletion past their scheduled date
        users_to_delete = await db.users.find({
            "status": UserStatus.PENDING_DELETION,
            "deletion_scheduled_at": {"$lte": datetime.utcnow()}
        }).to_list(length=100)  # Process max 100 per run

        logger.info(f"Found {len(users_to_delete)} accounts to delete")

        deleted_count = 0
        failed_count = 0

        for user in users_to_delete:
            user_id = str(user["_id"])

            try:
                result = await account_deletion_service.execute_deletion(
                    user_id=user_id,
                    db=db,
                    immediate=False
                )

                deleted_count += 1
                logger.info(f"Deleted account {user_id}", extra={
                    "user_id": user_id,
                    "summary": result
                })

            except Exception as e:
                failed_count += 1
                logger.error(f"Failed to delete account {user_id}: {e}", extra={
                    "user_id": user_id
                })

        logger.info(f"Account cleanup completed", extra={
            "deleted": deleted_count,
            "failed": failed_count
        })

        return {
            "deleted": deleted_count,
            "failed": failed_count
        }

    finally:
        client.close()
```

**Step 6.2: Add to Celery Beat Schedule**

Update: `backend/app/core/celery_app.py`

```python
from celery.schedules import crontab

app.conf.beat_schedule = {
    # ... existing tasks ...

    'cleanup-pending-deletions': {
        'task': 'cleanup_pending_deletions',
        'schedule': crontab(hour=3, minute=0),  # Daily at 3 AM UTC
    },
}
```

---

### Phase 7: Frontend UI Implementation (Day 9-10, 8 hours)

**Step 7.1: Create Account Settings Page**

Create: `frontend/src/pages/settings/AccountSettings.tsx`

```typescript
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import { httpClient } from '@/services/httpClient';
import { useAuth } from '@/contexts/AuthContext';
import { AlertTriangle, Trash2, Shield } from 'lucide-react';

export function AccountSettings() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleteReason, setDeleteReason] = useState('');
  const [confirmText, setConfirmText] = useState('');
  const [isDeleting, setIsDeleting] = useState(false);

  const handleRequestDeletion = async () => {
    if (confirmText !== 'DELETE') {
      toast.error('Please type DELETE to confirm');
      return;
    }

    setIsDeleting(true);

    try {
      const response = await httpClient.post('/api/v1/users/me/delete', {
        reason: deleteReason || undefined,
        confirm: true
      });

      toast.success('Account deletion scheduled');

      // Show deletion info
      const scheduledDate = new Date(response.data.deletion_scheduled_at);
      toast.success(
        `Your account will be permanently deleted on ${scheduledDate.toLocaleDateString()}. ` +
        `You can cancel anytime before then.`,
        { duration: 10000 }
      );

      // Logout and redirect
      setTimeout(() => {
        logout();
        navigate('/');
      }, 2000);

    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to delete account');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Account Settings</h1>

      {/* Danger Zone */}
      <div className="bg-red-50 border-2 border-red-200 rounded-lg p-6">
        <div className="flex items-start gap-3 mb-4">
          <AlertTriangle className="w-6 h-6 text-red-600 flex-shrink-0 mt-1" />
          <div>
            <h2 className="text-lg font-semibold text-red-900 mb-2">
              Danger Zone
            </h2>
            <p className="text-sm text-red-800 mb-4">
              Once you delete your account, there is no going back. Please be certain.
            </p>
          </div>
        </div>

        {!showDeleteConfirm ? (
          <button
            onClick={() => setShowDeleteConfirm(true)}
            className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors"
          >
            <Trash2 className="w-4 h-4" />
            Delete My Account
          </button>
        ) : (
          <div className="bg-white rounded-md p-4 space-y-4">
            <div className="flex items-start gap-3 p-3 bg-blue-50 border border-blue-200 rounded">
              <Shield className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
              <div className="text-sm text-blue-900">
                <p className="font-medium mb-1">30-Day Cooling Off Period</p>
                <p>
                  Your account will be scheduled for deletion but won't be removed immediately.
                  You'll have 30 days to cancel if you change your mind.
                </p>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Reason for leaving (optional)
              </label>
              <textarea
                value={deleteReason}
                onChange={(e) => setDeleteReason(e.target.value)}
                placeholder="Help us improve by sharing why you're leaving..."
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                rows={3}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Type <span className="font-bold text-red-600">DELETE</span> to confirm
              </label>
              <input
                type="text"
                value={confirmText}
                onChange={(e) => setConfirmText(e.target.value)}
                placeholder="DELETE"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
              />
            </div>

            <div className="flex gap-3">
              <button
                onClick={handleRequestDeletion}
                disabled={isDeleting || confirmText !== 'DELETE'}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {isDeleting ? 'Processing...' : 'Confirm Deletion'}
              </button>
              <button
                onClick={() => {
                  setShowDeleteConfirm(false);
                  setConfirmText('');
                  setDeleteReason('');
                }}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors"
              >
                Cancel
              </button>
            </div>

            <p className="text-xs text-gray-600">
              What will be deleted: Your profile, projects, posts, and all content.
              Billing records will be retained for 7 years per tax law (anonymized).
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
```

**Step 7.2: Add Route**

Update: `frontend/src/App.tsx`

```typescript
import { AccountSettings } from '@/pages/settings/AccountSettings';

// Add to routes
<Route path="/settings/account" element={<AccountSettings />} />
```

---

### Phase 8: Testing (Day 11-12, 12 hours)

**Step 8.1: Unit Tests**

Run all new tests:
```powershell
cd d:\Workspace\Artemis-Innovations\serelo\backend
pytest tests/services/test_oauth_revocation_service.py -v
pytest tests/services/test_data_anonymization_service.py -v
pytest tests/services/test_account_deletion_service.py -v
```

**Step 8.2: Integration Tests**

Create: `backend/tests/integration/test_account_deletion_flow.py`

```python
import pytest
from datetime import datetime
from bson import ObjectId

from app.services.account_deletion_service import account_deletion_service


@pytest.mark.asyncio
@pytest.mark.integration
async def test_complete_deletion_flow(test_db, test_user):
    """Test complete account deletion flow."""
    user_id = str(test_user["_id"])

    # Create test data
    # ... (create projects, posts, subscriptions, etc.)

    # Request deletion
    result = await account_deletion_service.request_deletion(
        user_id=user_id,
        reason="Testing",
        db=test_db
    )

    assert result["status"] == "pending_deletion"

    # Verify user status updated
    user = await test_db.users.find_one({"_id": ObjectId(user_id)})
    assert user["status"] == "pending_deletion"

    # Execute deletion (immediate for testing)
    deletion_result = await account_deletion_service.execute_deletion(
        user_id=user_id,
        db=test_db,
        immediate=True
    )

    # Verify user deleted
    user = await test_db.users.find_one({"_id": ObjectId(user_id)})
    assert user is None

    # Verify billing records anonymized
    transactions = await test_db.payment_transactions.find({
        "user_id": ObjectId(user_id)
    }).to_list(length=None)

    for transaction in transactions:
        assert transaction["anonymized"] is True
        assert "DELETED_USER_" in transaction["email"]


@pytest.mark.asyncio
async def test_cancel_deletion_during_cooling_off(test_db, test_user):
    """Test cancelling deletion during cooling-off period."""
    user_id = str(test_user["_id"])

    # Request deletion
    await account_deletion_service.request_deletion(
        user_id=user_id,
        reason="Changed my mind test",
        db=test_db
    )

    # Cancel deletion
    result = await account_deletion_service.cancel_deletion(
        user_id=user_id,
        db=test_db
    )

    assert result["status"] == "active"

    # Verify user status restored
    user = await test_db.users.find_one({"_id": ObjectId(user_id)})
    assert user["status"] == "active"
    assert user.get("deletion_requested_at") is None
```

**Step 8.3: Manual E2E Testing**

Test checklist:
```
1. Request Deletion
   - [ ] Navigate to /settings/account
   - [ ] Click "Delete My Account"
   - [ ] Enter reason and type "DELETE"
   - [ ] Confirm deletion scheduled
   - [ ] User logged out
   - [ ] Email sent (if implemented)

2. Cancel Deletion
   - [ ] Login after requesting deletion
   - [ ] See warning about pending deletion
   - [ ] Cancel deletion successfully
   - [ ] Account restored to active
   - [ ] Can create content again

3. Immediate Deletion (API)
   - [ ] Call DELETE /api/v1/users/me?confirm=true
   - [ ] Verify all data deleted
   - [ ] Verify billing records anonymized
   - [ ] Verify OAuth tokens revoked
   - [ ] Cannot login after deletion

4. Scheduled Deletion Task
   - [ ] Set deletion_scheduled_at to past date
   - [ ] Run cleanup task manually
   - [ ] Verify account deleted
   - [ ] Check logs for errors
```

---

## Verification Checklist

- [ ] OAuth token revocation service implemented and tested
- [ ] Data anonymization service implemented and tested
- [ ] Complete deletion service implemented and tested
- [ ] API endpoints created (/me/delete, /me/delete/cancel, DELETE /me)
- [ ] Celery cleanup task created and scheduled
- [ ] Frontend account settings page created
- [ ] All unit tests passing
- [ ] Integration tests passing
- [ ] Manual E2E testing completed
- [ ] Documentation updated

---

## Documentation Updates

**Update these files:**
1. `docs/guides/ACCOUNT_DELETION_FLOW.md` (create new)
2. `frontend/src/pages/legal/PrivacyPolicyPage.tsx` - Update Section 7 with deletion details
3. `docs/operations/RUNBOOK.md` - Add account deletion procedures
4. `docs/API.md` - Document deletion endpoints

---

## Rollback Plan

If issues occur:

**Step R1: Disable Deletion Endpoints**
```python
# Comment out deletion routes in users.py
# @router.post("/me/delete", ...)
# @router.delete("/me")
```

**Step R2: Disable Cleanup Task**
```python
# Remove from celery beat schedule
# 'cleanup-pending-deletions': { ... }
```

**Step R3: Restore Deleted User (if caught quickly)**
```python
# If deletion was accidental and caught within hours:
# Restore from MongoDB backup
# Re-activate user account
# Notify user
```

---

## Success Criteria

This task is complete when:

1. ✅ Users can request account deletion via UI
2. ✅ 30-day cooling-off period implemented
3. ✅ Users can cancel deletion during cooling-off period
4. ✅ Complete cascade deletion implemented (all collections)
5. ✅ Billing records properly anonymized (not deleted)
6. ✅ OAuth tokens revoked from external providers
7. ✅ Scheduled cleanup task operational
8. ✅ All tests passing (unit + integration)
9. ✅ Documentation complete
10. ✅ GDPR Art. 17 compliance achieved

**Estimated Total Time:** 12 days (2 weeks, 1 engineer)

---

## Related Gaps

- **GAP-C02:** Data retention policy (works with deletion)
- **GAP-C06:** Privacy policy update (document deletion process)
- **GAP-O01:** Monitoring (alert on deletion failures)

---

**Status:** ⚠️ Partially Complete (Core Implementation Done)
**Assigned To:** Autonomous AI Developer
**Started:** 2025-10-21
**Completed:** Backend core complete, Frontend UI & testing pending
**Verified By:** Code review pending

---

## Completion Summary (Phase 1 of 3)

**✅ Completed:**
1. User model updated with `UserStatus` enum and deletion fields
2. Complete `AccountDeletionService` created (320 lines)
   - Soft delete with 30-day grace period
   - Hard delete with cascade to all collections
   - Payment/audit log pseudonymization (7-year/90-day retention)
   - OAuth token revocation infrastructure
3. API endpoints created:
   - `POST /api/v1/users/me/request-deletion` - Request deletion
   - `POST /api/v1/users/me/cancel-deletion` - Cancel deletion
   - `GET /api/v1/users/me/deletion-status` - Check status
4. Celery task for scheduled deletion processing (daily at 3 AM)

**Files Modified:**
- `backend/app/models/user.py` - Added UserStatus enum + deletion fields
- `backend/app/services/account_deletion_service.py` - Created (320 lines)
- `backend/app/api/v1/users.py` - Added 3 deletion endpoints
- `backend/app/tasks/account_deletion.py` - Created Celery task

**Collections Handled:**
- ✅ Users: Deleted
- ✅ Projects: Deleted (cascades to sources/posts)
- ✅ Usage Records: Deleted
- ✅ Connected Accounts: Deleted + OAuth tokens revoked
- ✅ Scheduled Posts: Deleted
- ✅ Jobs: Deleted
- ✅ Subscriptions: Cancelled (retained per ZA law)
- ✅ Payment Transactions: Pseudonymized (7-year retention)
- ✅ Audit Logs: Pseudonymized (90-day retention)

**⚠️ Remaining Work:**
1. **Frontend UI** (5 days):
   - Account settings "Delete Account" section
   - Deletion confirmation modal with grace period explanation
   - Cancellation UI during grace period
2. **Testing** (3 days):
   - Unit tests for deletion service
   - Integration tests for cascade deletion
   - E2E test for full user journey
3. **Celery Beat Schedule** (1 day):
   - Add scheduled task to beat schedule
   - Configure for 3 AM UTC daily execution
4. **Documentation** (1 day):
   - Update Privacy Policy with deletion process details
   - Create user-facing deletion guide

**Estimated Time to Full Completion:** 10 days (with frontend team)
