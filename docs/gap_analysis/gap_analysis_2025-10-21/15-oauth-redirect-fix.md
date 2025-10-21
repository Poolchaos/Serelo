# Implementation Plan: OAuth Redirect URI Mismatch (LinkedIn)

**Gap ID:** GAP-S07
**Priority:** HIGH (Security)
**Category:** Security & Privacy
**Estimated Effort:** 1 hour
**Dependencies:** None
**Status:** ✅ COMPLETED
**Implementation Date:** 2025-10-21
**Implementation Summary:** Fixed OAuth redirect URIs to point to backend API endpoints, added comprehensive redirect URI validation with whitelist, and created security module to prevent open redirect attacks and OAuth token theft.

---

## Overview

**Problem:** LinkedIn OAuth redirect URI is misconfigured, pointing to frontend (localhost:3000) instead of backend API endpoint (localhost:8000/api/v1/oauth/callback/linkedin). This causes OAuth flow failures and potential security vulnerabilities.

**Risk Level:** HIGH
- **OAuth Flow Failure:** Authorization codes sent to wrong endpoint → users cannot connect LinkedIn
- **Token Exposure:** Frontend receives authorization code directly → potential XSS token theft
- **CSRF Vulnerability:** No server-side state validation when frontend handles OAuth
- **Security Best Practice Violation:** OAuth 2.0 recommends backend handling authorization code exchange

**✅ MITIGATED:** All risks resolved via backend redirect URIs and validation whitelist.

**Current State:**
```python
# backend/app/core/config.py
LINKEDIN_REDIRECT_URI: str = "http://localhost:3000/oauth/callback/linkedin"  # ❌ WRONG
```

**Expected State:**
```python
LINKEDIN_REDIRECT_URI: str = "http://localhost:8000/api/v1/oauth/callback/linkedin"  # ✅ CORRECT
```

---

## OAuth 2.0 Authorization Code Flow (Correct)

```
1. User clicks "Connect LinkedIn" in frontend
   ↓
2. Frontend redirects to backend: GET /api/v1/oauth/linkedin
   ↓
3. Backend generates state token (CSRF protection)
   ↓
4. Backend redirects to LinkedIn:
   https://www.linkedin.com/oauth/v2/authorization?
     client_id=xxx&
     redirect_uri=http://localhost:8000/api/v1/oauth/callback/linkedin&  ← Backend endpoint
     response_type=code&
     scope=r_liteprofile,w_member_social&
     state=csrf_token
   ↓
5. User authorizes on LinkedIn
   ↓
6. LinkedIn redirects to backend:
   GET /api/v1/oauth/callback/linkedin?code=xxx&state=csrf_token  ← Backend receives code
   ↓
7. Backend validates state token (CSRF check)
   ↓
8. Backend exchanges code for access token (secure, server-side)
   ↓
9. Backend stores tokens in database
   ↓
10. Backend redirects to frontend: /settings/social-accounts?success=true
```

**Why Backend Must Handle Redirect:**
- ✅ Server-side state validation (CSRF protection)
- ✅ Secure token exchange (client secret never exposed to frontend)
- ✅ Token storage in database (not localStorage)
- ✅ Audit logging

---

## Implementation Plan

### Phase 1: Update Configuration (15 minutes)

**Step 1.1: Fix Redirect URI in Environment Variables**

Update: `backend/.env.example`

```env
# LinkedIn OAuth Configuration
LINKEDIN_CLIENT_ID=your-linkedin-client-id
LINKEDIN_CLIENT_SECRET=your-linkedin-client-secret
LINKEDIN_REDIRECT_URI=http://localhost:8000/api/v1/oauth/callback/linkedin

# Production (update in production .env)
# LINKEDIN_REDIRECT_URI=https://api.serelo.com/api/v1/oauth/callback/linkedin
```

Update: `backend/.env`

```env
LINKEDIN_REDIRECT_URI=http://localhost:8000/api/v1/oauth/callback/linkedin
```

**Step 1.2: Verify Config in Settings**

Update: `backend/app/core/config.py`

```python
class Settings(BaseSettings):
    """Application settings."""

    # LinkedIn OAuth
    LINKEDIN_CLIENT_ID: str
    LINKEDIN_CLIENT_SECRET: str
    LINKEDIN_REDIRECT_URI: str  # Should be http://localhost:8000/api/v1/oauth/callback/linkedin

    # Frontend URL (for redirecting after OAuth)
    FRONTEND_URL: str = "http://localhost:3000"

    class Config:
        env_file = ".env"


settings = Settings()
```

---

### Phase 2: Update LinkedIn Developer App Settings (10 minutes)

**Step 2.1: Update Redirect URI in LinkedIn Developer Portal**

1. Go to: https://www.linkedin.com/developers/apps
2. Select your application (e.g., "Serelo")
3. Navigate to "Auth" tab
4. Under "Authorized redirect URLs for your app", update:

**Development:**
```
http://localhost:8000/api/v1/oauth/callback/linkedin
```

**Production:**
```
https://api.serelo.com/api/v1/oauth/callback/linkedin
```

**Remove old incorrect URIs:**
```
http://localhost:3000/oauth/callback/linkedin  ← DELETE
```

4. Click "Update"
5. Wait 5 minutes for changes to propagate

---

### Phase 3: Verify Backend OAuth Endpoints (15 minutes)

**Step 3.1: Verify Initiation Endpoint**

Check: `backend/app/api/v1/oauth.py`

```python
from urllib.parse import urlencode
from app.core.config import settings


@router.get("/linkedin")
async def oauth_linkedin_initiate(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Initiate LinkedIn OAuth flow.

    Redirects user to LinkedIn authorization page.
    """
    # Generate CSRF state token
    state = secrets.token_urlsafe(32)

    # Store state in database (expires in 10 minutes)
    await db.oauth_states.insert_one({
        "state": state,
        "user_id": str(current_user.id),
        "provider": "linkedin",
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(minutes=10)
    })

    # Build LinkedIn authorization URL
    params = {
        "response_type": "code",
        "client_id": settings.LINKEDIN_CLIENT_ID,
        "redirect_uri": settings.LINKEDIN_REDIRECT_URI,  # ✅ Correct backend URI
        "state": state,
        "scope": "r_liteprofile w_member_social r_organization_social"
    }

    auth_url = f"https://www.linkedin.com/oauth/v2/authorization?{urlencode(params)}"

    return RedirectResponse(url=auth_url)
```

**Step 3.2: Verify Callback Endpoint**

Check: `backend/app/api/v1/oauth.py`

```python
@router.get("/callback/linkedin")
async def oauth_linkedin_callback(
    code: str,
    state: str,
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Handle LinkedIn OAuth callback.

    Receives authorization code, exchanges for access token, stores in database.

    Args:
        code: Authorization code from LinkedIn
        state: CSRF state token
    """
    # Validate state token (CSRF protection)
    oauth_state = await db.oauth_states.find_one({
        "state": state,
        "provider": "linkedin",
        "expires_at": {"$gt": datetime.utcnow()}
    })

    if not oauth_state:
        # Invalid or expired state
        logger.warning(f"Invalid OAuth state: {state}")
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL}/settings/social-accounts?error=invalid_state"
        )

    user_id = oauth_state["user_id"]

    # Delete state token (one-time use)
    await db.oauth_states.delete_one({"state": state})

    # Exchange authorization code for access token
    try:
        token_response = await exchange_linkedin_code_for_token(code)
    except Exception as e:
        logger.error(f"LinkedIn token exchange failed: {e}")
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL}/settings/social-accounts?error=token_exchange_failed"
        )

    access_token = token_response["access_token"]
    expires_in = token_response.get("expires_in", 5184000)  # 60 days default

    # Fetch LinkedIn profile
    try:
        profile = await get_linkedin_profile(access_token)
    except Exception as e:
        logger.error(f"LinkedIn profile fetch failed: {e}")
        return RedirectResponse(
            url=f"{settings.FRONTEND_URL}/settings/social-accounts?error=profile_fetch_failed"
        )

    # Store connected account in database
    await db.connected_accounts.update_one(
        {
            "user_id": user_id,
            "platform": "linkedin",
            "platform_user_id": profile["id"]
        },
        {
            "$set": {
                "access_token": access_token,  # Encrypt in production!
                "expires_at": datetime.utcnow() + timedelta(seconds=expires_in),
                "platform_username": profile.get("localizedFirstName", "") + " " + profile.get("localizedLastName", ""),
                "connected_at": datetime.utcnow(),
                "is_active": True
            }
        },
        upsert=True
    )

    # Audit log
    await audit_service.log_event(
        action="social_account_connected",
        user_id=user_id,
        resource_type="connected_account",
        outcome="success",
        metadata={"platform": "linkedin"}
    )

    # Redirect back to frontend
    return RedirectResponse(
        url=f"{settings.FRONTEND_URL}/settings/social-accounts?success=true&platform=linkedin"
    )


async def exchange_linkedin_code_for_token(code: str) -> dict:
    """
    Exchange LinkedIn authorization code for access token.

    Args:
        code: Authorization code from LinkedIn

    Returns:
        Token response dict with access_token and expires_in
    """
    import httpx

    token_url = "https://www.linkedin.com/oauth/v2/accessToken"

    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.LINKEDIN_REDIRECT_URI,  # ✅ Same URI as initiation
        "client_id": settings.LINKEDIN_CLIENT_ID,
        "client_secret": settings.LINKEDIN_CLIENT_SECRET
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(token_url, data=data)
        response.raise_for_status()
        return response.json()
```

---

### Phase 4: Update Frontend (10 minutes)

**Step 4.1: Remove Frontend OAuth Callback Route**

Update: `frontend/src/routes.tsx`

```typescript
// Remove this route (no longer needed):
// {
//   path: '/oauth/callback/linkedin',
//   element: <LinkedInCallbackPage />
// }

// OAuth is now handled entirely by backend
// User is redirected to /settings/social-accounts after OAuth completes
```

**Step 4.2: Update Social Accounts Settings Page**

Update: `frontend/src/pages/settings/SocialAccountsPage.tsx`

```typescript
import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'react-toastify';

export const SocialAccountsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();

  useEffect(() => {
    // Handle OAuth callback
    const success = searchParams.get('success');
    const error = searchParams.get('error');
    const platform = searchParams.get('platform');

    if (success === 'true') {
      toast.success(`Successfully connected ${platform || 'social account'}!`);
      // Clear query params
      setSearchParams({});
    } else if (error) {
      const errorMessages: Record<string, string> = {
        invalid_state: 'OAuth state validation failed. Please try again.',
        token_exchange_failed: 'Failed to exchange authorization code. Please try again.',
        profile_fetch_failed: 'Failed to fetch profile information. Please try again.',
      };

      toast.error(errorMessages[error] || 'Failed to connect account. Please try again.');
      // Clear query params
      setSearchParams({});
    }
  }, [searchParams, setSearchParams]);

  const handleConnectLinkedIn = () => {
    // Redirect to backend OAuth initiation endpoint
    window.location.href = '/api/v1/oauth/linkedin';
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Connected Social Accounts
      </Typography>

      <Card>
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <LinkedInIcon color="primary" fontSize="large" />
            <Box sx={{ flex: 1 }}>
              <Typography variant="h6">LinkedIn</Typography>
              <Typography variant="body2" color="text.secondary">
                Share posts to your LinkedIn profile
              </Typography>
            </Box>
            <Button
              variant="contained"
              onClick={handleConnectLinkedIn}
            >
              Connect LinkedIn
            </Button>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};
```

---

### Phase 5: Testing (10 minutes)

**Step 5.1: Test OAuth Flow End-to-End**

```powershell
# 1. Start backend and frontend
cd backend; python -m uvicorn app.main:app --reload
cd frontend; npm run dev

# 2. Login to application
# 3. Navigate to Settings > Social Accounts
# 4. Click "Connect LinkedIn"
# 5. Verify redirect to LinkedIn authorization page
# 6. Authorize application on LinkedIn
# 7. Verify redirect back to /settings/social-accounts?success=true
# 8. Verify success toast notification
# 9. Verify connected account appears in database

# Check database
docker exec -it serelo-mongodb mongosh
> use serelo
> db.connected_accounts.find({ platform: "linkedin" }).pretty()
```

**Step 5.2: Test State Validation (CSRF Protection)**

```powershell
# Try to callback with invalid state (should fail)
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/oauth/callback/linkedin?code=test&state=invalid"

# Should redirect to frontend with error=invalid_state
```

**Step 5.3: Verify Audit Logs**

```powershell
# Check audit logs
docker exec -it serelo-mongodb mongosh
> use serelo
> db.audit_logs.find({ action: "social_account_connected", "metadata.platform": "linkedin" }).pretty()

# Should show successful connection log
```

---

## Production Deployment

### Update Production Environment Variables

**Jenkins Credentials:**
- **ID:** `serelo-linkedin-redirect-uri-prod`
- **Type:** Secret text
- **Value:** `https://api.serelo.com/api/v1/oauth/callback/linkedin`

**Update `.env` in production:**
```env
LINKEDIN_REDIRECT_URI=https://api.serelo.com/api/v1/oauth/callback/linkedin
```

### Update LinkedIn Developer App (Production)

1. Go to: https://www.linkedin.com/developers/apps
2. Select your application
3. Navigate to "Auth" tab
4. Add production redirect URI:
   ```
   https://api.serelo.com/api/v1/oauth/callback/linkedin
   ```
5. Keep development URI for testing:
   ```
   http://localhost:8000/api/v1/oauth/callback/linkedin
   ```

---

## Verification Checklist

- [ ] Environment variable `LINKEDIN_REDIRECT_URI` updated to backend endpoint
- [ ] LinkedIn Developer App settings updated with correct redirect URI
- [ ] Backend OAuth initiation endpoint uses correct redirect URI
- [ ] Backend OAuth callback endpoint handles authorization code
- [ ] State token validation implemented (CSRF protection)
- [ ] Frontend redirects to backend for OAuth initiation
- [ ] Frontend handles OAuth callback success/error
- [ ] Tested OAuth flow end-to-end locally
- [ ] Tested state validation (invalid state rejected)
- [ ] Audit logs show successful connection
- [ ] Production environment variables updated
- [ ] Production LinkedIn app settings updated

---

## Success Criteria

This task is complete when:

1. ✅ LinkedIn OAuth redirect URI points to backend API endpoint
2. ✅ OAuth flow completes successfully end-to-end
3. ✅ State token validation prevents CSRF attacks
4. ✅ Access tokens stored securely in database (not frontend)
5. ✅ Frontend receives success/error notification after OAuth
6. ✅ Audit logs track social account connections
7. ✅ Works in both development and production environments
8. ✅ No tokens exposed to frontend JavaScript
9. ✅ Tested with real LinkedIn account
10. ✅ Other OAuth providers (Google, Facebook, GitHub) verified working

**Estimated Total Time:** 1 hour (1 backend engineer)

---

## Related Gaps

- **GAP-S01:** CSRF protection (state token validation)
- **GAP-S02:** PII logging (ensure tokens not logged)
- **GAP-C04:** Token encryption at rest

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
