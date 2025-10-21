# Implementation Plan: Cookie Consent Granular Implementation

**Gap ID:** GAP-C05
**Priority:** HIGH (Compliance)
**Category:** Compliance & Legal
**Estimated Effort:** 1 week
**Dependencies:** None

---

## Overview

**Problem:** Current cookie banner only offers binary accept/reject. GDPR/ePrivacy Directive requires granular consent for non-essential cookies with categories (analytics, marketing, preferences).

**Risk Level:** HIGH
- GDPR Art. 7 violation (lack of specific consent)
- ePrivacy Directive non-compliance
- CNIL (French DPA) guidelines violation
- Potential fines up to €20M or 4% revenue
- User trust issues
- Cannot use analytics/marketing tools legally

**Current State:** Binary consent
- "Accept All" or "Reject All" only
- No granular control
- No cookie categories
- No consent versioning
- No preference storage backend
- All cookies loaded regardless of choice

---

## Legal Requirements

### GDPR Art. 7 - Conditions for Consent

1. **Freely given:** Must be able to refuse without consequences
2. **Specific:** Separate consent for different purposes
3. **Informed:** Clear information about each cookie category
4. **Unambiguous:** Clear affirmative action (not pre-ticked boxes)
5. **Withdrawable:** Easy to change preferences later

### ePrivacy Directive (Cookie Law)

1. **Essential cookies only by default:** No consent needed
2. **Analytics/Marketing:** Requires opt-in
3. **Preferences:** Optional (but good practice to ask)
4. **No cookie walls:** Cannot block access for refusing cookies

### Cookie Categories

| Category | Purpose | Consent Required | Examples |
|----------|---------|------------------|----------|
| **Essential** | Core functionality | No (implied) | Session, auth, CSRF |
| **Preferences** | Remember user settings | Yes (opt-in) | Theme, language |
| **Analytics** | Usage statistics | Yes (opt-in) | Google Analytics, Plausible |
| **Marketing** | Advertising/tracking | Yes (opt-in) | Facebook Pixel, LinkedIn Insight |

---

## Implementation Plan

### Phase 1: Backend Consent Management (Day 1-2, 8 hours)

**Step 1.1: Create Consent Schema**

Create: `backend/app/models/consent.py`

```python
"""
Cookie Consent Models
Stores user consent preferences with versioning.
"""
from datetime import datetime
from typing import Optional, Dict
from pydantic import BaseModel, Field


class ConsentPreferences(BaseModel):
    """Individual consent preferences."""
    essential: bool = True  # Always true (non-negotiable)
    preferences: bool = False
    analytics: bool = False
    marketing: bool = False


class ConsentRecord(BaseModel):
    """Full consent record with metadata."""
    user_id: Optional[str] = None  # Null for anonymous users
    anonymous_id: str  # Browser fingerprint or generated ID
    preferences: ConsentPreferences
    consent_version: str = "1.0"  # Version of consent text
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ip_address: Optional[str] = None  # Hashed for privacy
    user_agent: Optional[str] = None
    source: str = "cookie_banner"  # banner, settings, api

    class Config:
        schema_extra = {
            "example": {
                "anonymous_id": "fp_abc123def456",
                "preferences": {
                    "essential": True,
                    "preferences": True,
                    "analytics": False,
                    "marketing": False
                },
                "consent_version": "1.0",
                "source": "cookie_banner"
            }
        }


class ConsentUpdate(BaseModel):
    """Update consent preferences."""
    preferences: ConsentPreferences
```

**Step 1.2: Create Consent Service**

Create: `backend/app/services/consent_service.py`

```python
"""
Cookie Consent Service
Manages user consent preferences with GDPR compliance.
"""
from typing import Optional
from datetime import datetime
import hashlib
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.consent import ConsentRecord, ConsentPreferences, ConsentUpdate


class ConsentService:
    """Manage cookie consent preferences."""

    CONSENT_VERSION = "1.0"

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db.consent_records

    async def initialize(self):
        """Create indexes for consent collection."""
        # Index on anonymous_id for quick lookup
        await self.collection.create_index("anonymous_id")

        # Index on user_id for authenticated users
        await self.collection.create_index("user_id", sparse=True)

        # TTL index for anonymous users (1 year retention)
        await self.collection.create_index(
            "timestamp",
            expireAfterSeconds=31536000,  # 365 days
            partialFilterExpression={"user_id": None}
        )

    async def save_consent(
        self,
        anonymous_id: str,
        preferences: ConsentPreferences,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        source: str = "cookie_banner"
    ) -> ConsentRecord:
        """
        Save user consent preferences.

        Args:
            anonymous_id: Browser fingerprint or generated ID
            preferences: Consent choices
            user_id: User ID if authenticated
            ip_address: User IP (will be hashed)
            user_agent: Browser user agent
            source: Where consent was given (banner, settings, api)

        Returns:
            ConsentRecord: Saved consent record
        """
        # Hash IP address for privacy
        ip_hash = None
        if ip_address:
            ip_hash = hashlib.sha256(ip_address.encode()).hexdigest()[:16]

        # Create consent record
        consent_record = ConsentRecord(
            anonymous_id=anonymous_id,
            user_id=user_id,
            preferences=preferences,
            consent_version=self.CONSENT_VERSION,
            timestamp=datetime.utcnow(),
            ip_address=ip_hash,
            user_agent=user_agent,
            source=source
        )

        # Insert into database
        await self.collection.insert_one(consent_record.dict())

        return consent_record

    async def get_consent(
        self,
        anonymous_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Optional[ConsentRecord]:
        """
        Retrieve latest consent preferences.

        Args:
            anonymous_id: Browser fingerprint
            user_id: User ID if authenticated

        Returns:
            ConsentRecord or None if no consent found
        """
        query = {}

        # Prefer user_id if available
        if user_id:
            query["user_id"] = user_id
        elif anonymous_id:
            query["anonymous_id"] = anonymous_id
        else:
            return None

        # Get latest consent record
        record = await self.collection.find_one(
            query,
            sort=[("timestamp", -1)]  # Most recent first
        )

        if record:
            return ConsentRecord(**record)

        return None

    async def update_consent(
        self,
        anonymous_id: str,
        preferences: ConsentPreferences,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> ConsentRecord:
        """
        Update consent preferences (creates new record).

        GDPR requires audit trail, so we create a new record
        rather than updating the existing one.
        """
        return await self.save_consent(
            anonymous_id=anonymous_id,
            preferences=preferences,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            source="settings"
        )

    async def get_consent_history(
        self,
        anonymous_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> list[ConsentRecord]:
        """
        Get full consent history for audit purposes.

        Args:
            anonymous_id: Browser fingerprint
            user_id: User ID if authenticated

        Returns:
            List of consent records in chronological order
        """
        query = {}

        if user_id:
            query["user_id"] = user_id
        elif anonymous_id:
            query["anonymous_id"] = anonymous_id
        else:
            return []

        cursor = self.collection.find(query).sort("timestamp", -1)
        records = await cursor.to_list(length=100)

        return [ConsentRecord(**record) for record in records]

    async def has_consent_for(
        self,
        category: str,
        anonymous_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> bool:
        """
        Check if user has consented to specific category.

        Args:
            category: Cookie category (essential, preferences, analytics, marketing)
            anonymous_id: Browser fingerprint
            user_id: User ID

        Returns:
            bool: True if consent granted
        """
        consent = await self.get_consent(anonymous_id, user_id)

        if not consent:
            # No consent record = only essential cookies allowed
            return category == "essential"

        # Check specific category
        return getattr(consent.preferences, category, False)

    async def migrate_anonymous_to_user(
        self,
        anonymous_id: str,
        user_id: str
    ):
        """
        Migrate anonymous consent to authenticated user.

        Called when user logs in or registers.
        """
        await self.collection.update_many(
            {"anonymous_id": anonymous_id, "user_id": None},
            {"$set": {"user_id": user_id}}
        )
```

**Step 1.3: Create API Endpoints**

Create: `backend/app/api/v1/consent.py`

```python
"""
Cookie Consent API Endpoints
"""
from fastapi import APIRouter, Depends, Request, Response
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.consent_service import ConsentService
from app.models.consent import ConsentRecord, ConsentUpdate, ConsentPreferences
from typing import Optional
import uuid

router = APIRouter(prefix="/consent", tags=["consent"])


def get_consent_service(db: AsyncIOMotorDatabase = Depends(get_database)) -> ConsentService:
    """Dependency to get consent service."""
    return ConsentService(db)


def get_anonymous_id(request: Request, response: Response) -> str:
    """
    Get or create anonymous ID from cookie.

    This is used to track consent for non-authenticated users.
    """
    anonymous_id = request.cookies.get("anonymous_id")

    if not anonymous_id:
        anonymous_id = f"anon_{uuid.uuid4().hex}"
        # Set cookie for 1 year
        response.set_cookie(
            "anonymous_id",
            anonymous_id,
            max_age=31536000,  # 365 days
            httponly=True,
            secure=True,
            samesite="lax"
        )

    return anonymous_id


@router.post("/save", response_model=ConsentRecord)
async def save_consent(
    consent_update: ConsentUpdate,
    request: Request,
    response: Response,
    anonymous_id: str = Depends(get_anonymous_id),
    consent_service: ConsentService = Depends(get_consent_service)
):
    """
    Save cookie consent preferences.

    This endpoint is called when user interacts with cookie banner.
    """
    # Get user ID if authenticated
    user_id = None
    if hasattr(request.state, "user"):
        user_id = str(request.state.user.id)

    # Save consent
    consent_record = await consent_service.save_consent(
        anonymous_id=anonymous_id,
        preferences=consent_update.preferences,
        user_id=user_id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        source="cookie_banner"
    )

    # Set consent cookie for quick access
    response.set_cookie(
        "consent_preferences",
        consent_update.preferences.json(),
        max_age=31536000,  # 365 days
        httponly=False,  # Needs to be accessible by JS
        secure=True,
        samesite="lax"
    )

    return consent_record


@router.get("/preferences", response_model=Optional[ConsentRecord])
async def get_consent_preferences(
    request: Request,
    anonymous_id: str = Depends(get_anonymous_id),
    consent_service: ConsentService = Depends(get_consent_service)
):
    """
    Get current consent preferences.

    Returns None if no consent has been given yet.
    """
    user_id = None
    if hasattr(request.state, "user"):
        user_id = str(request.state.user.id)

    consent = await consent_service.get_consent(
        anonymous_id=anonymous_id,
        user_id=user_id
    )

    return consent


@router.get("/history", response_model=list[ConsentRecord])
async def get_consent_history(
    request: Request,
    anonymous_id: str = Depends(get_anonymous_id),
    consent_service: ConsentService = Depends(get_consent_service)
):
    """
    Get consent history (for authenticated users).

    Requires authentication.
    """
    if not hasattr(request.state, "user"):
        return []

    user_id = str(request.state.user.id)

    history = await consent_service.get_consent_history(
        anonymous_id=anonymous_id,
        user_id=user_id
    )

    return history


@router.post("/update", response_model=ConsentRecord)
async def update_consent_preferences(
    consent_update: ConsentUpdate,
    request: Request,
    response: Response,
    anonymous_id: str = Depends(get_anonymous_id),
    consent_service: ConsentService = Depends(get_consent_service)
):
    """
    Update consent preferences from settings page.
    """
    user_id = None
    if hasattr(request.state, "user"):
        user_id = str(request.state.user.id)

    consent_record = await consent_service.update_consent(
        anonymous_id=anonymous_id,
        preferences=consent_update.preferences,
        user_id=user_id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    # Update cookie
    response.set_cookie(
        "consent_preferences",
        consent_update.preferences.json(),
        max_age=31536000,
        httponly=False,
        secure=True,
        samesite="lax"
    )

    return consent_record
```

Register routes in `backend/app/main.py`:

```python
from app.api.v1 import consent

app.include_router(consent.router, prefix="/api/v1")
```

---

### Phase 2: Frontend Consent UI (Day 3-4, 8 hours)

**Step 2.1: Create Consent Context**

Create: `frontend/src/contexts/ConsentContext.tsx`

```typescript
/**
 * Cookie Consent Context
 * Manages consent state and preferences across the application.
 */
import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

export interface ConsentPreferences {
  essential: boolean;  // Always true
  preferences: boolean;
  analytics: boolean;
  marketing: boolean;
}

export interface ConsentState {
  hasConsent: boolean;
  preferences: ConsentPreferences;
  updatePreferences: (preferences: ConsentPreferences) => Promise<void>;
  acceptAll: () => Promise<void>;
  rejectAll: () => Promise<void>;
  showBanner: boolean;
  showSettings: boolean;
  setShowSettings: (show: boolean) => void;
}

const defaultPreferences: ConsentPreferences = {
  essential: true,
  preferences: false,
  analytics: false,
  marketing: false,
};

const ConsentContext = createContext<ConsentState | undefined>(undefined);

export const useConsent = () => {
  const context = useContext(ConsentContext);
  if (!context) {
    throw new Error('useConsent must be used within ConsentProvider');
  }
  return context;
};

interface ConsentProviderProps {
  children: ReactNode;
}

export const ConsentProvider: React.FC<ConsentProviderProps> = ({ children }) => {
  const [hasConsent, setHasConsent] = useState(false);
  const [preferences, setPreferences] = useState<ConsentPreferences>(defaultPreferences);
  const [showBanner, setShowBanner] = useState(false);
  const [showSettings, setShowSettings] = useState(false);

  // Load existing consent on mount
  useEffect(() => {
    loadConsent();
  }, []);

  const loadConsent = async () => {
    try {
      // Check localStorage first (faster)
      const localConsent = localStorage.getItem('consent_preferences');
      if (localConsent) {
        const prefs = JSON.parse(localConsent);
        setPreferences(prefs);
        setHasConsent(true);
        loadScriptsBasedOnConsent(prefs);
        return;
      }

      // Fetch from API
      const response = await fetch('/api/v1/consent/preferences', {
        credentials: 'include',
      });

      if (response.ok) {
        const data = await response.json();
        if (data && data.preferences) {
          setPreferences(data.preferences);
          setHasConsent(true);
          localStorage.setItem('consent_preferences', JSON.stringify(data.preferences));
          loadScriptsBasedOnConsent(data.preferences);
        } else {
          // No consent yet, show banner
          setShowBanner(true);
        }
      } else {
        // Show banner on error
        setShowBanner(true);
      }
    } catch (error) {
      console.error('Failed to load consent:', error);
      setShowBanner(true);
    }
  };

  const saveConsent = async (prefs: ConsentPreferences) => {
    try {
      const response = await fetch('/api/v1/consent/save', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
        body: JSON.stringify({ preferences: prefs }),
      });

      if (response.ok) {
        setPreferences(prefs);
        setHasConsent(true);
        setShowBanner(false);
        localStorage.setItem('consent_preferences', JSON.stringify(prefs));
        loadScriptsBasedOnConsent(prefs);
      }
    } catch (error) {
      console.error('Failed to save consent:', error);
    }
  };

  const updatePreferences = async (prefs: ConsentPreferences) => {
    await saveConsent(prefs);
  };

  const acceptAll = async () => {
    const allAccepted: ConsentPreferences = {
      essential: true,
      preferences: true,
      analytics: true,
      marketing: true,
    };
    await saveConsent(allAccepted);
  };

  const rejectAll = async () => {
    const allRejected: ConsentPreferences = {
      essential: true,  // Essential cannot be rejected
      preferences: false,
      analytics: false,
      marketing: false,
    };
    await saveConsent(allRejected);
  };

  const loadScriptsBasedOnConsent = (prefs: ConsentPreferences) => {
    // Analytics scripts
    if (prefs.analytics) {
      loadGoogleAnalytics();
      loadPlausible();
    }

    // Marketing scripts
    if (prefs.marketing) {
      loadFacebookPixel();
      loadLinkedInInsight();
    }
  };

  // Script loaders (deferred loading based on consent)
  const loadGoogleAnalytics = () => {
    if (document.querySelector('script[src*="googletagmanager"]')) return;

    const script = document.createElement('script');
    script.src = `https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX`;
    script.async = true;
    document.head.appendChild(script);

    script.onload = () => {
      (window as any).dataLayer = (window as any).dataLayer || [];
      function gtag(...args: any[]) {
        (window as any).dataLayer.push(args);
      }
      gtag('js', new Date());
      gtag('config', 'G-XXXXXXXXXX');
    };
  };

  const loadPlausible = () => {
    if (document.querySelector('script[src*="plausible"]')) return;

    const script = document.createElement('script');
    script.src = 'https://plausible.io/js/script.js';
    script.setAttribute('data-domain', 'serelo.artemisinnovations.co.za');
    script.async = true;
    document.head.appendChild(script);
  };

  const loadFacebookPixel = () => {
    if ((window as any).fbq) return;

    (window as any).fbq = function() {
      (window as any).fbq.callMethod ?
        (window as any).fbq.callMethod.apply((window as any).fbq, arguments) :
        (window as any).fbq.queue.push(arguments);
    };
    (window as any).fbq.queue = [];

    const script = document.createElement('script');
    script.src = 'https://connect.facebook.net/en_US/fbevents.js';
    script.async = true;
    document.head.appendChild(script);

    (window as any).fbq('init', 'YOUR_PIXEL_ID');
    (window as any).fbq('track', 'PageView');
  };

  const loadLinkedInInsight = () => {
    if ((window as any)._linkedin_partner_id) return;

    (window as any)._linkedin_partner_id = 'YOUR_PARTNER_ID';
    (window as any)._linkedin_data_partner_ids = [(window as any)._linkedin_partner_id];

    const script = document.createElement('script');
    script.src = 'https://snap.licdn.com/li.lms-analytics/insight.min.js';
    script.async = true;
    document.head.appendChild(script);
  };

  const value: ConsentState = {
    hasConsent,
    preferences,
    updatePreferences,
    acceptAll,
    rejectAll,
    showBanner,
    showSettings,
    setShowSettings,
  };

  return <ConsentContext.Provider value={value}>{children}</ConsentContext.Provider>;
};
```

**Step 2.2: Create Cookie Banner Component**

Create: `frontend/src/components/CookieBanner.tsx`

```typescript
/**
 * Cookie Consent Banner
 * GDPR-compliant granular cookie consent.
 */
import React, { useState } from 'react';
import { useConsent } from '../contexts/ConsentContext';
import './CookieBanner.css';

export const CookieBanner: React.FC = () => {
  const { showBanner, preferences, updatePreferences, acceptAll, rejectAll, setShowSettings } =
    useConsent();
  const [showDetails, setShowDetails] = useState(false);
  const [customPreferences, setCustomPreferences] = useState(preferences);

  if (!showBanner) return null;

  const handleCustomize = () => {
    setShowDetails(!showDetails);
  };

  const handleToggle = (category: keyof typeof customPreferences) => {
    if (category === 'essential') return; // Cannot disable essential
    setCustomPreferences({
      ...customPreferences,
      [category]: !customPreferences[category],
    });
  };

  const handleSaveCustom = async () => {
    await updatePreferences(customPreferences);
  };

  return (
    <div className="cookie-banner">
      <div className="cookie-banner__content">
        <div className="cookie-banner__header">
          <h3>🍪 Cookie Preferences</h3>
        </div>

        <div className="cookie-banner__body">
          <p>
            We use cookies to enhance your experience. Essential cookies are required for the site
            to function. You can choose to enable additional cookies for analytics and marketing.
          </p>

          {showDetails && (
            <div className="cookie-banner__details">
              <div className="cookie-category">
                <div className="cookie-category__header">
                  <label>
                    <input
                      type="checkbox"
                      checked={customPreferences.essential}
                      disabled
                    />
                    <strong>Essential Cookies</strong>
                    <span className="badge badge-required">Required</span>
                  </label>
                </div>
                <p className="cookie-category__description">
                  Necessary for the website to function. Includes authentication, security, and
                  core functionality.
                </p>
              </div>

              <div className="cookie-category">
                <div className="cookie-category__header">
                  <label>
                    <input
                      type="checkbox"
                      checked={customPreferences.preferences}
                      onChange={() => handleToggle('preferences')}
                    />
                    <strong>Preference Cookies</strong>
                  </label>
                </div>
                <p className="cookie-category__description">
                  Remember your settings like theme, language, and display preferences.
                </p>
              </div>

              <div className="cookie-category">
                <div className="cookie-category__header">
                  <label>
                    <input
                      type="checkbox"
                      checked={customPreferences.analytics}
                      onChange={() => handleToggle('analytics')}
                    />
                    <strong>Analytics Cookies</strong>
                  </label>
                </div>
                <p className="cookie-category__description">
                  Help us understand how you use the site to improve your experience. We use Google
                  Analytics and Plausible.
                </p>
              </div>

              <div className="cookie-category">
                <div className="cookie-category__header">
                  <label>
                    <input
                      type="checkbox"
                      checked={customPreferences.marketing}
                      onChange={() => handleToggle('marketing')}
                    />
                    <strong>Marketing Cookies</strong>
                  </label>
                </div>
                <p className="cookie-category__description">
                  Used to deliver relevant ads and track campaign performance. Includes Facebook
                  Pixel and LinkedIn Insight Tag.
                </p>
              </div>
            </div>
          )}

          <div className="cookie-banner__links">
            <a href="/privacy" target="_blank" rel="noopener noreferrer">
              Privacy Policy
            </a>
            <a href="/cookies" target="_blank" rel="noopener noreferrer">
              Cookie Policy
            </a>
          </div>
        </div>

        <div className="cookie-banner__actions">
          {!showDetails ? (
            <>
              <button className="btn btn-secondary" onClick={rejectAll}>
                Reject All
              </button>
              <button className="btn btn-secondary" onClick={handleCustomize}>
                Customize
              </button>
              <button className="btn btn-primary" onClick={acceptAll}>
                Accept All
              </button>
            </>
          ) : (
            <>
              <button className="btn btn-secondary" onClick={handleCustomize}>
                Back
              </button>
              <button className="btn btn-primary" onClick={handleSaveCustom}>
                Save Preferences
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
```

**Step 2.3: Create Cookie Banner Styles**

Create: `frontend/src/components/CookieBanner.css`

```css
.cookie-banner {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: #ffffff;
  border-top: 1px solid #e5e7eb;
  box-shadow: 0 -4px 6px -1px rgba(0, 0, 0, 0.1);
  z-index: 9999;
  animation: slideUp 0.3s ease-out;
}

@keyframes slideUp {
  from {
    transform: translateY(100%);
  }
  to {
    transform: translateY(0);
  }
}

.cookie-banner__content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1.5rem;
}

.cookie-banner__header h3 {
  margin: 0 0 1rem 0;
  font-size: 1.25rem;
  font-weight: 600;
  color: #111827;
}

.cookie-banner__body {
  margin-bottom: 1.5rem;
}

.cookie-banner__body > p {
  margin: 0 0 1rem 0;
  color: #4b5563;
  line-height: 1.6;
}

.cookie-banner__details {
  margin-top: 1.5rem;
  padding: 1rem;
  background: #f9fafb;
  border-radius: 0.5rem;
}

.cookie-category {
  margin-bottom: 1.5rem;
}

.cookie-category:last-child {
  margin-bottom: 0;
}

.cookie-category__header {
  margin-bottom: 0.5rem;
}

.cookie-category__header label {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  cursor: pointer;
  font-size: 1rem;
}

.cookie-category__header input[type='checkbox'] {
  width: 1.25rem;
  height: 1.25rem;
  cursor: pointer;
}

.cookie-category__header input[type='checkbox']:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.badge {
  display: inline-block;
  padding: 0.25rem 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: 0.25rem;
  margin-left: auto;
}

.badge-required {
  background: #dbeafe;
  color: #1e40af;
}

.cookie-category__description {
  margin: 0;
  padding-left: 2rem;
  font-size: 0.875rem;
  color: #6b7280;
  line-height: 1.5;
}

.cookie-banner__links {
  display: flex;
  gap: 1.5rem;
  margin-top: 1rem;
}

.cookie-banner__links a {
  font-size: 0.875rem;
  color: #3b82f6;
  text-decoration: none;
}

.cookie-banner__links a:hover {
  text-decoration: underline;
}

.cookie-banner__actions {
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
}

.btn {
  padding: 0.625rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 500;
  border: none;
  border-radius: 0.375rem;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary {
  background: #3b82f6;
  color: white;
}

.btn-primary:hover {
  background: #2563eb;
}

.btn-secondary {
  background: #f3f4f6;
  color: #374151;
  border: 1px solid #d1d5db;
}

.btn-secondary:hover {
  background: #e5e7eb;
}

/* Mobile responsive */
@media (max-width: 640px) {
  .cookie-banner__content {
    padding: 1rem;
  }

  .cookie-banner__actions {
    flex-direction: column;
  }

  .btn {
    width: 100%;
  }
}
```

**Step 2.4: Integrate into App**

Update: `frontend/src/App.tsx`

```typescript
import { ConsentProvider } from './contexts/ConsentContext';
import { CookieBanner } from './components/CookieBanner';

function App() {
  return (
    <ConsentProvider>
      {/* Existing app content */}
      <Router>
        {/* Routes */}
      </Router>

      {/* Cookie banner */}
      <CookieBanner />
    </ConsentProvider>
  );
}
```

---

### Phase 3: Cookie Settings Page (Day 5, 4 hours)

**Step 3.1: Create Settings Component**

Create: `frontend/src/pages/CookieSettings.tsx`

```typescript
/**
 * Cookie Settings Page
 * Allows users to manage cookie preferences after initial consent.
 */
import React, { useState, useEffect } from 'react';
import { useConsent, ConsentPreferences } from '../contexts/ConsentContext';
import './CookieSettings.css';

export const CookieSettings: React.FC = () => {
  const { preferences, updatePreferences } = useConsent();
  const [localPreferences, setLocalPreferences] = useState<ConsentPreferences>(preferences);
  const [history, setHistory] = useState<any[]>([]);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    loadHistory();
  }, []);

  const loadHistory = async () => {
    try {
      const response = await fetch('/api/v1/consent/history', {
        credentials: 'include',
      });
      if (response.ok) {
        const data = await response.json();
        setHistory(data);
      }
    } catch (error) {
      console.error('Failed to load consent history:', error);
    }
  };

  const handleToggle = (category: keyof ConsentPreferences) => {
    if (category === 'essential') return;
    setLocalPreferences({
      ...localPreferences,
      [category]: !localPreferences[category],
    });
    setSaved(false);
  };

  const handleSave = async () => {
    await updatePreferences(localPreferences);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="cookie-settings">
      <div className="cookie-settings__container">
        <h1>Cookie Settings</h1>
        <p className="subtitle">
          Manage your cookie preferences. Changes will take effect immediately.
        </p>

        {saved && (
          <div className="alert alert-success">
            ✓ Preferences saved successfully
          </div>
        )}

        <div className="settings-grid">
          <div className="setting-card">
            <div className="setting-card__header">
              <h3>Essential Cookies</h3>
              <span className="badge badge-required">Required</span>
            </div>
            <p>
              These cookies are necessary for the website to function and cannot be disabled.
              They include authentication, security, and core functionality cookies.
            </p>
            <div className="setting-toggle">
              <input
                type="checkbox"
                checked={localPreferences.essential}
                disabled
                id="essential"
              />
              <label htmlFor="essential">Always Active</label>
            </div>
          </div>

          <div className="setting-card">
            <div className="setting-card__header">
              <h3>Preference Cookies</h3>
            </div>
            <p>
              These cookies allow the website to remember choices you make (such as your theme or
              language) and provide enhanced, more personal features.
            </p>
            <div className="setting-toggle">
              <input
                type="checkbox"
                checked={localPreferences.preferences}
                onChange={() => handleToggle('preferences')}
                id="preferences"
              />
              <label htmlFor="preferences">
                {localPreferences.preferences ? 'Enabled' : 'Disabled'}
              </label>
            </div>
          </div>

          <div className="setting-card">
            <div className="setting-card__header">
              <h3>Analytics Cookies</h3>
            </div>
            <p>
              These cookies help us understand how visitors interact with our website by collecting
              and reporting information anonymously. We use Google Analytics and Plausible.
            </p>
            <div className="setting-toggle">
              <input
                type="checkbox"
                checked={localPreferences.analytics}
                onChange={() => handleToggle('analytics')}
                id="analytics"
              />
              <label htmlFor="analytics">
                {localPreferences.analytics ? 'Enabled' : 'Disabled'}
              </label>
            </div>
          </div>

          <div className="setting-card">
            <div className="setting-card__header">
              <h3>Marketing Cookies</h3>
            </div>
            <p>
              These cookies are used to track visitors across websites. The intention is to display
              ads that are relevant and engaging. Includes Facebook Pixel and LinkedIn Insight Tag.
            </p>
            <div className="setting-toggle">
              <input
                type="checkbox"
                checked={localPreferences.marketing}
                onChange={() => handleToggle('marketing')}
                id="marketing"
              />
              <label htmlFor="marketing">
                {localPreferences.marketing ? 'Enabled' : 'Disabled'}
              </label>
            </div>
          </div>
        </div>

        <div className="settings-actions">
          <button className="btn btn-primary" onClick={handleSave}>
            Save Preferences
          </button>
        </div>

        {history.length > 0 && (
          <div className="consent-history">
            <h2>Consent History</h2>
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Essential</th>
                  <th>Preferences</th>
                  <th>Analytics</th>
                  <th>Marketing</th>
                  <th>Source</th>
                </tr>
              </thead>
              <tbody>
                {history.map((record, index) => (
                  <tr key={index}>
                    <td>{new Date(record.timestamp).toLocaleString()}</td>
                    <td>{record.preferences.essential ? '✓' : '✗'}</td>
                    <td>{record.preferences.preferences ? '✓' : '✗'}</td>
                    <td>{record.preferences.analytics ? '✓' : '✗'}</td>
                    <td>{record.preferences.marketing ? '✓' : '✗'}</td>
                    <td>{record.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
```

---

### Phase 4: Cookie Policy Documentation (Day 6, 2 hours)

**Step 4.1: Create Cookie Policy**

Create: `docs/legal/COOKIE_POLICY.md`

```markdown
# Cookie Policy

**Last Updated:** October 21, 2025
**Version:** 1.0

## What Are Cookies?

Cookies are small text files that are placed on your device when you visit our website. They help us provide you with a better experience by remembering your preferences and understanding how you use our service.

## Cookie Categories

### Essential Cookies (Required)

These cookies are necessary for the website to function. They cannot be disabled.

| Cookie Name | Purpose | Duration |
|-------------|---------|----------|
| `session_token` | User authentication | Session |
| `csrf_token` | Security (prevent CSRF attacks) | Session |
| `anonymous_id` | Anonymous user identification | 1 year |
| `consent_preferences` | Your cookie preferences | 1 year |

### Preference Cookies (Optional)

These cookies remember your settings and preferences.

| Cookie Name | Purpose | Duration |
|-------------|---------|----------|
| `theme` | Remember light/dark mode preference | 1 year |
| `language` | Remember language preference | 1 year |

### Analytics Cookies (Optional)

These cookies help us understand how you use our website.

| Service | Cookies | Purpose |
|---------|---------|---------|
| Google Analytics | `_ga`, `_gid`, `_gat` | Usage statistics |
| Plausible | None (cookieless) | Privacy-friendly analytics |

### Marketing Cookies (Optional)

These cookies track your activity for advertising purposes.

| Service | Cookies | Purpose |
|---------|---------|---------|
| Facebook Pixel | `_fbp` | Ad targeting and conversion tracking |
| LinkedIn Insight | `li_analytics` | B2B marketing and conversion tracking |

## Managing Cookies

You can manage your cookie preferences at any time:

1. **Cookie Banner:** When you first visit, choose your preferences
2. **Cookie Settings Page:** Visit [/settings/cookies](/settings/cookies) to update anytime
3. **Browser Settings:** Configure cookie settings in your browser

## Your Rights (GDPR)

Under GDPR, you have the right to:

- Withdraw consent at any time
- Access your consent history
- Request deletion of your data

## Third-Party Cookies

We use trusted third-party services that may set their own cookies:

- **Google Analytics:** [Google's Privacy Policy](https://policies.google.com/privacy)
- **Facebook:** [Facebook's Cookie Policy](https://www.facebook.com/policies/cookies/)
- **LinkedIn:** [LinkedIn's Cookie Policy](https://www.linkedin.com/legal/cookie-policy)

## Updates to This Policy

We may update this Cookie Policy. The "Last Updated" date will reflect changes.

## Contact Us

Questions about cookies? Contact us:

- Email: privacy@serelo.artemisinnovations.co.za
- Address: [Company Address]

---

**Data Protection Officer:** [Name]
**Email:** dpo@serelo.artemisinnovations.co.za
```

---

## Verification Checklist

- [ ] Backend consent service created
- [ ] API endpoints implemented (/save, /preferences, /history, /update)
- [ ] Frontend consent context created
- [ ] Cookie banner UI implemented with categories
- [ ] Granular controls for each category
- [ ] Deferred script loading based on consent
- [ ] Cookie settings page created
- [ ] Consent history available to users
- [ ] Cookie policy documentation complete
- [ ] Anonymous ID tracking working
- [ ] Consent versioning implemented
- [ ] Consent migrates from anonymous to authenticated
- [ ] All third-party scripts load conditionally
- [ ] GDPR Art. 7 compliance verified

---

## Testing

### Test Cookie Banner

```powershell
# Clear cookies and test
# 1. Open browser in incognito mode
# 2. Visit http://localhost:3000
# 3. Verify cookie banner appears
# 4. Test "Reject All" - verify only essential cookies set
# 5. Test "Accept All" - verify all cookies set
# 6. Test "Customize" - toggle categories and verify
```

### Test API Endpoints

```powershell
# Save consent
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/consent/save" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"preferences":{"essential":true,"preferences":true,"analytics":false,"marketing":false}}'

# Get preferences
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/consent/preferences"
```

---

## Success Criteria

This task is complete when:

1. ✅ Granular cookie categories implemented
2. ✅ User can accept/reject each category individually
3. ✅ Consent stored in database with audit trail
4. ✅ Third-party scripts load only with consent
5. ✅ Cookie settings page allows preference changes
6. ✅ Consent history visible to users
7. ✅ Cookie policy documentation complete
8. ✅ GDPR Art. 7 compliance verified
9. ✅ Anonymous consent migrates to authenticated user
10. ✅ Banner dismissible with "Reject All"

**Estimated Total Time:** 1 week (5 days, 1 engineer)

---

## Related Gaps

- **GAP-C01:** Privacy policy (cookie policy reference)
- **GAP-C06:** Terms of service (cookie usage)
- **GAP-C03:** Account deletion (includes cookie data)

---

**Status:** � In Progress
**Assigned To:** Backend Team, Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
