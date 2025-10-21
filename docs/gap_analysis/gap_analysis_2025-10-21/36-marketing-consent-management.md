# Implementation Plan: Marketing Consent Management

**Gap ID:** GAP-C10
**Priority:** MEDIUM (Compliance)
**Category:** Compliance - GDPR/POPIA Consent
**Estimated Effort:** 3 days
**Dependencies:** None

---

## Overview

**Problem:** No mechanism to record or manage marketing consent:
- No consent field in user model
- No opt-in during registration
- Cannot filter marketing emails by consent
- No audit trail of consent changes
- GDPR Art. 7 violation (consent not recorded)

**Risk Level:** MEDIUM
- **Legal:** GDPR fines up to €20M or 4% of revenue
- **Compliance:** POPIA violations (R10M fine)
- **Reputation:** Spam complaints, blacklisting
- **Business:** Cannot do legitimate email marketing

**Current State:**
```python
# ❌ No marketing consent field
class User(BaseModel):
    id: str
    email: str
    # Missing: marketing_consent, marketing_consent_date
```

**Required by Law:**
- **GDPR Art. 7:** Consent must be freely given, specific, informed
- **GDPR Art. 7(1):** Controller must demonstrate consent was given
- **POPIA Section 11(1):** Processing requires consent
- **POPIA Section 11(3):** Consent can be withdrawn

---

## Implementation Plan

### Phase 1: Database Schema (2 hours)

**Step 1.1: Update User Model**

Update: `backend/app/models/users/users.py`

```python
"""
User model with marketing consent tracking.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class User(BaseModel):
    """User model."""

    id: str
    email: str
    full_name: Optional[str] = None
    created_at: datetime

    # Marketing consent
    marketing_consent: bool = Field(
        default=False,
        description="User consented to receive marketing emails"
    )
    marketing_consent_date: Optional[datetime] = Field(
        default=None,
        description="When marketing consent was given/withdrawn"
    )
    marketing_consent_source: Optional[str] = Field(
        default=None,
        description="Source of consent (e.g., 'registration', 'account_settings')"
    )
    marketing_consent_ip: Optional[str] = Field(
        default=None,
        description="IP address when consent was given (for audit)"
    )

    # Email preferences (granular consent)
    email_preferences: dict = Field(
        default_factory=lambda: {
            'product_updates': False,
            'feature_announcements': False,
            'tips_and_tutorials': False,
            'monthly_newsletter': False,
            'promotional_offers': False
        }
    )


class MarketingConsentUpdate(BaseModel):
    """Request to update marketing consent."""

    marketing_consent: bool
    email_preferences: Optional[dict] = None
```

**Step 1.2: Create Database Migration**

Create: `backend/app/migrations/004_add_marketing_consent.py`

```python
"""
Migration: Add marketing consent fields to users.

Version: 004
Created: 2025-10-21
"""
from datetime import datetime
from app.migrations.base import Migration


class AddMarketingConsentMigration(Migration):
    """Add marketing consent tracking fields."""

    version = "004"
    description = "Add marketing_consent fields to users collection"

    async def up(self):
        """Add fields to existing users."""

        # Update all existing users (default: no consent)
        result = await self.db.users.update_many(
            {},
            {
                '$set': {
                    'marketing_consent': False,
                    'marketing_consent_date': None,
                    'marketing_consent_source': None,
                    'marketing_consent_ip': None,
                    'email_preferences': {
                        'product_updates': False,
                        'feature_announcements': False,
                        'tips_and_tutorials': False,
                        'monthly_newsletter': False,
                        'promotional_offers': False
                    }
                }
            }
        )

        self.logger.info(f"Updated {result.modified_count} users with marketing consent fields")

    async def down(self):
        """Remove marketing consent fields."""

        await self.db.users.update_many(
            {},
            {
                '$unset': {
                    'marketing_consent': '',
                    'marketing_consent_date': '',
                    'marketing_consent_source': '',
                    'marketing_consent_ip': '',
                    'email_preferences': ''
                }
            }
        )

        self.logger.info("Removed marketing consent fields from users")
```

Run migration:
```powershell
python -m app.cli.migrate up
```

---

### Phase 2: Backend API Endpoints (4 hours)

**Step 2.1: Marketing Consent Service**

Create: `backend/app/services/marketing_consent_service.py`

```python
"""
Marketing consent management service.
"""
from datetime import datetime
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient
from fastapi import Request
import logging

logger = logging.getLogger(__name__)


class MarketingConsentService:
    """
    Manage marketing consent with audit trail.
    """

    def __init__(self, db: AsyncIOMotorClient):
        self.db = db
        self.users = db.users
        self.consent_log = db.marketing_consent_log

    async def update_consent(
        self,
        user_id: str,
        consent: bool,
        source: str,
        ip_address: Optional[str] = None,
        email_preferences: Optional[dict] = None
    ) -> dict:
        """
        Update user's marketing consent.

        Args:
            user_id: User ID
            consent: True to opt-in, False to opt-out
            source: Source of consent change (registration, settings, etc.)
            ip_address: IP address of request (for audit)
            email_preferences: Granular email preferences

        Returns:
            Updated consent status
        """
        now = datetime.utcnow()

        # Update user document
        update_data = {
            'marketing_consent': consent,
            'marketing_consent_date': now,
            'marketing_consent_source': source,
            'marketing_consent_ip': ip_address
        }

        if email_preferences:
            update_data['email_preferences'] = email_preferences

        result = await self.users.update_one(
            {'_id': user_id},
            {'$set': update_data}
        )

        if result.modified_count == 0:
            logger.warning(f"User {user_id} not found or not modified")
            return None

        # Log consent change (audit trail)
        await self.consent_log.insert_one({
            'user_id': user_id,
            'timestamp': now,
            'consent': consent,
            'source': source,
            'ip_address': ip_address,
            'email_preferences': email_preferences
        })

        logger.info(
            f"Marketing consent updated for user {user_id}: "
            f"consent={consent}, source={source}"
        )

        return update_data

    async def get_consent_status(self, user_id: str) -> dict:
        """
        Get user's current marketing consent status.
        """
        user = await self.users.find_one(
            {'_id': user_id},
            {
                'marketing_consent': 1,
                'marketing_consent_date': 1,
                'marketing_consent_source': 1,
                'email_preferences': 1
            }
        )

        if not user:
            return None

        return {
            'marketing_consent': user.get('marketing_consent', False),
            'marketing_consent_date': user.get('marketing_consent_date'),
            'marketing_consent_source': user.get('marketing_consent_source'),
            'email_preferences': user.get('email_preferences', {})
        }

    async def get_consent_history(
        self,
        user_id: str,
        limit: int = 10
    ) -> list[dict]:
        """
        Get consent change history for user.
        """
        cursor = self.consent_log.find(
            {'user_id': user_id}
        ).sort('timestamp', -1).limit(limit)

        return await cursor.to_list(length=limit)

    async def get_opted_in_users(
        self,
        email_type: Optional[str] = None
    ) -> list[str]:
        """
        Get list of user IDs who consented to marketing.

        Args:
            email_type: Specific email type (e.g., 'product_updates')
                       If None, returns users with general marketing consent

        Returns:
            List of user IDs
        """
        query = {'marketing_consent': True}

        # Filter by specific email preference
        if email_type:
            query[f'email_preferences.{email_type}'] = True

        cursor = self.users.find(query, {'_id': 1})
        users = await cursor.to_list(length=None)

        return [user['_id'] for user in users]


# Singleton instance
marketing_consent_service: Optional[MarketingConsentService] = None

def get_marketing_consent_service() -> MarketingConsentService:
    """Get marketing consent service instance."""
    global marketing_consent_service
    if marketing_consent_service is None:
        from app.core.database import db
        marketing_consent_service = MarketingConsentService(db)
    return marketing_consent_service
```

**Step 2.2: API Endpoints**

Create: `backend/app/api/v1/marketing/consent.py`

```python
"""
Marketing consent API endpoints.
"""
from fastapi import APIRouter, Depends, Request
from app.services.marketing_consent_service import get_marketing_consent_service
from app.models.users.users import User, MarketingConsentUpdate
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/marketing/consent", tags=["marketing"])


@router.get("")
async def get_consent_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's marketing consent status.
    """
    service = get_marketing_consent_service()
    status = await service.get_consent_status(current_user.id)

    return status


@router.put("")
async def update_consent(
    consent_data: MarketingConsentUpdate,
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Update marketing consent preferences.
    """
    service = get_marketing_consent_service()

    # Get IP address for audit trail
    ip_address = request.client.host if request.client else None

    result = await service.update_consent(
        user_id=current_user.id,
        consent=consent_data.marketing_consent,
        source='account_settings',
        ip_address=ip_address,
        email_preferences=consent_data.email_preferences
    )

    return {
        "success": True,
        "message": "Marketing consent updated",
        "data": result
    }


@router.get("/history")
async def get_consent_history(
    current_user: User = Depends(get_current_user)
):
    """
    Get consent change history for current user.
    """
    service = get_marketing_consent_service()
    history = await service.get_consent_history(current_user.id)

    return {
        "history": history
    }
```

Register router in `backend/app/main.py`:
```python
from app.api.v1.marketing.consent import router as consent_router

app.include_router(consent_router, prefix="/api/v1")
```

---

### Phase 3: Frontend UI (6 hours)

**Step 3.1: Registration Consent Checkbox**

Update: `frontend/src/pages/Auth/RegisterPage.tsx`

```typescript
import React, { useState } from 'react';

export function RegisterPage() {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    marketingConsent: false  // Default: opt-out
  });

  return (
    <form onSubmit={handleRegister}>
      <input
        type="email"
        value={formData.email}
        onChange={(e) => setFormData({...formData, email: e.target.value})}
        required
      />

      <input
        type="password"
        value={formData.password}
        onChange={(e) => setFormData({...formData, password: e.target.value})}
        required
      />

      {/* Marketing consent checkbox (GDPR-compliant) */}
      <div className="consent-checkbox">
        <input
          type="checkbox"
          id="marketing-consent"
          checked={formData.marketingConsent}
          onChange={(e) => setFormData({...formData, marketingConsent: e.target.checked})}
        />
        <label htmlFor="marketing-consent">
          I would like to receive product updates, tips, and promotional offers via email.
          You can unsubscribe at any time.
        </label>
      </div>

      <button type="submit">Create Account</button>

      <p className="terms-notice">
        By creating an account, you agree to our{' '}
        <a href="/terms-of-service" target="_blank">Terms of Service</a>{' '}
        and{' '}
        <a href="/privacy-policy" target="_blank">Privacy Policy</a>.
      </p>
    </form>
  );
}
```

**Step 3.2: Account Settings Consent Manager**

Create: `frontend/src/components/Settings/MarketingPreferences.tsx`

```typescript
/**
 * Marketing consent preferences component.
 */
import React, { useState, useEffect } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

interface ConsentStatus {
  marketing_consent: boolean;
  marketing_consent_date: string | null;
  email_preferences: {
    product_updates: boolean;
    feature_announcements: boolean;
    tips_and_tutorials: boolean;
    monthly_newsletter: boolean;
    promotional_offers: boolean;
  };
}

export function MarketingPreferences() {
  const [preferences, setPreferences] = useState<ConsentStatus | null>(null);

  // Fetch current consent status
  const { data, isLoading } = useQuery({
    queryKey: ['marketing-consent'],
    queryFn: async () => {
      const response = await api.get('/marketing/consent');
      return response.data as ConsentStatus;
    }
  });

  useEffect(() => {
    if (data) {
      setPreferences(data);
    }
  }, [data]);

  // Update consent mutation
  const updateMutation = useMutation({
    mutationFn: async (updatedPreferences: ConsentStatus) => {
      return api.put('/marketing/consent', {
        marketing_consent: updatedPreferences.marketing_consent,
        email_preferences: updatedPreferences.email_preferences
      });
    },
    onSuccess: () => {
      alert('Marketing preferences updated successfully!');
    }
  });

  const handleMasterToggle = (enabled: boolean) => {
    if (!preferences) return;

    // If disabling, turn off all email preferences
    const updatedPrefs = enabled
      ? preferences
      : {
          ...preferences,
          marketing_consent: false,
          email_preferences: Object.keys(preferences.email_preferences).reduce(
            (acc, key) => ({ ...acc, [key]: false }),
            {} as Record<string, boolean>
          )
        };

    setPreferences(updatedPrefs);
    updateMutation.mutate(updatedPrefs);
  };

  const handlePreferenceToggle = (key: string, enabled: boolean) => {
    if (!preferences) return;

    const updatedPrefs = {
      ...preferences,
      email_preferences: {
        ...preferences.email_preferences,
        [key]: enabled
      }
    };

    // If any preference is enabled, enable master consent
    const anyEnabled = Object.values(updatedPrefs.email_preferences).some(v => v);
    updatedPrefs.marketing_consent = anyEnabled;

    setPreferences(updatedPrefs);
    updateMutation.mutate(updatedPrefs);
  };

  if (isLoading || !preferences) {
    return <div>Loading...</div>;
  }

  return (
    <div className="marketing-preferences">
      <h2>Marketing Preferences</h2>

      <p className="description">
        Manage how we communicate with you. You can change these settings at any time.
      </p>

      {/* Master toggle */}
      <div className="preference-item master">
        <div className="preference-info">
          <h3>Email Marketing</h3>
          <p>Receive promotional emails and product updates from Serelo</p>
        </div>
        <label className="toggle">
          <input
            type="checkbox"
            checked={preferences.marketing_consent}
            onChange={(e) => handleMasterToggle(e.target.checked)}
          />
          <span className="toggle-slider"></span>
        </label>
      </div>

      {/* Granular preferences (only shown if master is enabled) */}
      {preferences.marketing_consent && (
        <div className="granular-preferences">
          <h4>Choose what you'd like to receive:</h4>

          <div className="preference-item">
            <div className="preference-info">
              <strong>Product Updates</strong>
              <p>New features, improvements, and announcements</p>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={preferences.email_preferences.product_updates}
                onChange={(e) => handlePreferenceToggle('product_updates', e.target.checked)}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>

          <div className="preference-item">
            <div className="preference-info">
              <strong>Feature Announcements</strong>
              <p>Be the first to know about new capabilities</p>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={preferences.email_preferences.feature_announcements}
                onChange={(e) => handlePreferenceToggle('feature_announcements', e.target.checked)}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>

          <div className="preference-item">
            <div className="preference-info">
              <strong>Tips & Tutorials</strong>
              <p>Helpful guides to get the most out of Serelo</p>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={preferences.email_preferences.tips_and_tutorials}
                onChange={(e) => handlePreferenceToggle('tips_and_tutorials', e.target.checked)}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>

          <div className="preference-item">
            <div className="preference-info">
              <strong>Monthly Newsletter</strong>
              <p>Monthly roundup of tips, features, and community highlights</p>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={preferences.email_preferences.monthly_newsletter}
                onChange={(e) => handlePreferenceToggle('monthly_newsletter', e.target.checked)}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>

          <div className="preference-item">
            <div className="preference-info">
              <strong>Promotional Offers</strong>
              <p>Special discounts and limited-time offers</p>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={preferences.email_preferences.promotional_offers}
                onChange={(e) => handlePreferenceToggle('promotional_offers', e.target.checked)}
              />
              <span className="toggle-slider"></span>
            </label>
          </div>
        </div>
      )}

      {/* Consent date */}
      {preferences.marketing_consent_date && (
        <p className="consent-date">
          Preferences last updated: {new Date(preferences.marketing_consent_date).toLocaleDateString()}
        </p>
      )}

      {/* Unsubscribe link */}
      <div className="unsubscribe-info">
        <p>
          You can also unsubscribe from any email using the link at the bottom of our messages.
        </p>
      </div>
    </div>
  );
}
```

---

### Phase 4: Email Marketing Integration (4 hours)

**Step 4.1: Filter Recipients by Consent**

Update: `backend/app/services/email/email_service.py`

```python
from app.services.marketing_consent_service import get_marketing_consent_service

class EmailService:
    async def send_marketing_email(
        self,
        subject: str,
        html_content: str,
        email_type: str = 'promotional_offers'
    ):
        """
        Send marketing email to opted-in users only.

        Args:
            subject: Email subject
            html_content: Email HTML content
            email_type: Type of email (must match email_preferences key)
        """
        # Get users who consented to this email type
        consent_service = get_marketing_consent_service()
        opted_in_user_ids = await consent_service.get_opted_in_users(email_type)

        if not opted_in_user_ids:
            logger.info(f"No users opted in for {email_type}")
            return

        # Fetch user emails
        users = await self.db.users.find(
            {'_id': {'$in': opted_in_user_ids}},
            {'email': 1}
        ).to_list(length=None)

        # Send emails
        for user in users:
            try:
                await self.send_email(
                    to_email=user['email'],
                    subject=subject,
                    html_content=self._add_unsubscribe_link(
                        html_content,
                        user['_id']
                    )
                )
            except Exception as e:
                logger.error(f"Failed to send to {user['email']}: {e}")

        logger.info(f"Sent {email_type} email to {len(users)} users")

    def _add_unsubscribe_link(self, html_content: str, user_id: str) -> str:
        """Add unsubscribe link to email footer."""
        unsubscribe_url = f"https://app.serelo.artemisinnovations.co.za//unsubscribe?token={user_id}"

        footer = f"""
        <div style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #eee;
                    font-size: 12px; color: #666; text-align: center;">
            <p>
                You're receiving this email because you opted in to receive marketing communications.
            </p>
            <p>
                <a href="{unsubscribe_url}" style="color: #666;">Unsubscribe</a> |
                <a href="https://app.serelo.artemisinnovations.co.za//settings/marketing" style="color: #666;">Manage Preferences</a>
            </p>
        </div>
        """

        return html_content + footer
```

**Step 4.2: One-Click Unsubscribe Endpoint**

Create: `backend/app/api/v1/marketing/unsubscribe.py`

```python
"""
One-click unsubscribe endpoint (RFC 8058 compliant).
"""
from fastapi import APIRouter, Query
from app.services.marketing_consent_service import get_marketing_consent_service

router = APIRouter(prefix="/unsubscribe", tags=["marketing"])


@router.get("")
async def unsubscribe_page(
    token: str = Query(..., description="User ID token")
):
    """
    Unsubscribe page (user clicks link in email).
    """
    # In production, token should be encrypted/signed
    service = get_marketing_consent_service()

    await service.update_consent(
        user_id=token,
        consent=False,
        source='email_unsubscribe',
        ip_address=None
    )

    return {
        "message": "You have been unsubscribed from marketing emails.",
        "success": True
    }


@router.post("")
async def unsubscribe_api(
    token: str = Query(..., description="User ID token")
):
    """
    One-click unsubscribe (RFC 8058 - List-Unsubscribe=One-Click).

    Email clients can POST to this endpoint automatically.
    """
    service = get_marketing_consent_service()

    await service.update_consent(
        user_id=token,
        consent=False,
        source='one_click_unsubscribe',
        ip_address=None
    )

    return {"success": True}
```

Add `List-Unsubscribe` header to emails:
```python
headers = {
    'List-Unsubscribe': f'<https://app.serelo.artemisinnovations.co.za//api/v1/unsubscribe?token={user_id}>',
    'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click'
}
```

---

## Testing

### Manual Tests

```powershell
# Test 1: Register with marketing consent
$response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/register" `
    -Method POST `
    -Body (@{
        email = "test@example.com"
        password = "Test123!"
        marketing_consent = $true
    } | ConvertTo-Json) `
    -ContentType "application/json"

# Test 2: Get consent status
$token = $response.access_token
$consent = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/marketing/consent" `
    -Method GET `
    -Headers @{ Authorization = "Bearer $token" }

Write-Host "Consent: $($consent.marketing_consent)"

# Test 3: Update preferences
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/marketing/consent" `
    -Method PUT `
    -Headers @{ Authorization = "Bearer $token" } `
    -Body (@{
        marketing_consent = $true
        email_preferences = @{
            product_updates = $true
            promotional_offers = $false
        }
    } | ConvertTo-Json) `
    -ContentType "application/json"

# Test 4: Unsubscribe
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/unsubscribe?token=$userId" `
    -Method GET
```

---

## Verification Checklist

- [ ] Marketing consent fields added to User model
- [ ] Database migration completed
- [ ] Consent API endpoints implemented
- [ ] Registration form includes consent checkbox (unchecked by default)
- [ ] Account settings has marketing preferences section
- [ ] Granular email preferences working
- [ ] Email service filters by consent before sending
- [ ] Unsubscribe link included in all marketing emails
- [ ] One-click unsubscribe endpoint working
- [ ] Consent changes logged (audit trail)
- [ ] Tests passing (registration, update, unsubscribe)

---

## Success Criteria

1. ✅ All users have marketing_consent field (default: false)
2. ✅ Registration includes opt-in checkbox (GDPR-compliant)
3. ✅ Users can manage preferences in account settings
4. ✅ Marketing emails only sent to opted-in users
5. ✅ Unsubscribe link in every marketing email
6. ✅ Audit trail of all consent changes
7. ✅ GDPR Art. 7 compliant (demonstrable consent)

**Estimated Total Time:** 3 days (1 full-stack engineer)

---

## Related Gaps

- **GAP-C08:** Cookie Consent (Plan 08) - Similar consent mechanism
- **GAP-C06:** Privacy Policy Placeholders (Plan 27) - Must document marketing practices
- **GAP-C11:** Data Transfer Specifics - Email service providers

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
