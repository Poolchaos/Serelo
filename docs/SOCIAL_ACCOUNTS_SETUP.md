# Social Accounts Setup Guide

**Version:** 1.0  
**Date:** October 16, 2025  
**Status:** ✅ Ready for Testing

---

## Overview

This guide walks through setting up the Social Publishing Suite's account connection features, including OAuth apps for Facebook and LinkedIn, environment variables, and testing the complete OAuth flow.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Backend Environment Setup](#backend-environment-setup)
3. [Facebook OAuth App Setup](#facebook-oauth-app-setup)
4. [LinkedIn OAuth App Setup](#linkedin-oauth-app-setup)
5. [Frontend Configuration](#frontend-configuration)
6. [Testing the OAuth Flow](#testing-the-oauth-flow)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

- **Backend Running:** FastAPI server must be running on `http://localhost:8000`
- **Frontend Running:** React dev server must be running on `http://localhost:3000`
- **Database:** MongoDB instance accessible
- **Python 3.10+:** For cryptography package
- **Developer Accounts:**
  - Facebook Developer account
  - LinkedIn Developer account

---

## Backend Environment Setup

### 1. Generate Encryption Key

The Social Publishing Suite uses Fernet encryption (AES-128 CBC) to encrypt OAuth tokens at rest.

**Generate a Fernet key:**

```bash
# PowerShell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**Example output:**
```
9xV8k2mP4nQ7rT1wY6zB3hG5jL8oN0sD2fK4vM9aE7c=
```

⚠️ **IMPORTANT:** Store this key securely. If lost, all encrypted tokens become unrecoverable.

---

### 2. Backend Environment Variables

Add the following to your backend `.env` file or environment:

```bash
# ============================================================================
# Social Publishing Suite Configuration
# ============================================================================

# Token Encryption (REQUIRED)
SOCIAL_TOKEN_ENCRYPTION_KEY=9xV8k2mP4nQ7rT1wY6zB3hG5jL8oN0sD2fK4vM9aE7c=

# Facebook OAuth (REQUIRED)
FACEBOOK_CLIENT_ID=your_facebook_app_id
FACEBOOK_CLIENT_SECRET=your_facebook_app_secret
FACEBOOK_REDIRECT_URI=http://localhost:3000/auth/facebook/callback

# LinkedIn OAuth (REQUIRED)
LINKEDIN_CLIENT_ID=your_linkedin_client_id
LINKEDIN_CLIENT_SECRET=your_linkedin_client_secret
LINKEDIN_REDIRECT_URI=http://localhost:3000/auth/linkedin/callback

# OAuth State TTL (Optional - defaults to 600 seconds)
OAUTH_STATE_TTL=600
```

---

## Facebook OAuth App Setup

### 1. Create Facebook App

1. Go to [Facebook Developers](https://developers.facebook.com/)
2. Click **"My Apps"** → **"Create App"**
3. Select **"Business"** as the app type
4. Fill in app details:
   - **App Name:** Serelo Social Publishing
   - **App Contact Email:** your-email@example.com
5. Click **"Create App"**

---

### 2. Configure Facebook Login

1. In the left sidebar, click **"Add Product"**
2. Find **"Facebook Login"** and click **"Set Up"**
3. Select **"Web"** as the platform
4. Enter **Site URL:** `http://localhost:3000`
5. Click **"Save"** and **"Continue"**

---

### 3. Add OAuth Redirect URIs

1. Go to **"Facebook Login"** → **"Settings"**
2. In **"Valid OAuth Redirect URIs"**, add:
   ```
   http://localhost:3000/auth/facebook/callback
   https://yourdomain.com/auth/facebook/callback  (for production)
   ```
3. Click **"Save Changes"**

---

### 4. Request Pages Management Permissions

1. Go to **"App Review"** → **"Permissions and Features"**
2. Search for and request:
   - ✅ **pages_manage_posts** - Required for publishing
   - ✅ **pages_read_engagement** - Required for analytics (future)
   - ✅ **pages_show_list** - Required to list user's Pages
3. Fill in the use case description
4. Submit for review (can test in development mode before approval)

---

### 5. Get App Credentials

1. Go to **"Settings"** → **"Basic"**
2. Copy the following:
   - **App ID** → Use as `FACEBOOK_CLIENT_ID`
   - **App Secret** (click "Show") → Use as `FACEBOOK_CLIENT_SECRET`

---

### 6. Enable Development Mode

For testing without app review approval:

1. In the app dashboard, find the **Mode Toggle** at the top
2. Set to **"Development"**
3. Add test users in **"Roles"** → **"Test Users"**

---

## LinkedIn OAuth App Setup

### 1. Create LinkedIn App

1. Go to [LinkedIn Developers](https://www.linkedin.com/developers/)
2. Click **"Create App"**
3. Fill in app details:
   - **App Name:** Serelo Social Publishing
   - **LinkedIn Page:** Select your company page (required)
   - **Privacy Policy URL:** https://yourdomain.com/privacy
   - **App Logo:** Upload a logo (required)
4. Check the **Legal Agreement** checkbox
5. Click **"Create App"**

---

### 2. Configure Products

1. Go to the **"Products"** tab
2. Request access to:
   - ✅ **Share on LinkedIn** - Required for posting
   - ✅ **Sign In with LinkedIn** - Required for authentication
3. Click **"Request Access"** for each
4. Wait for approval (usually instant for Share on LinkedIn)

---

### 3. Add OAuth Redirect URIs

1. Go to the **"Auth"** tab
2. Under **"OAuth 2.0 Settings"**, add **Authorized Redirect URLs**:
   ```
   http://localhost:3000/auth/linkedin/callback
   https://yourdomain.com/auth/linkedin/callback  (for production)
   ```
3. Click **"Update"**

---

### 4. Get App Credentials

1. In the **"Auth"** tab, copy:
   - **Client ID** → Use as `LINKEDIN_CLIENT_ID`
   - **Client Secret** → Use as `LINKEDIN_CLIENT_SECRET`

---

### 5. Verify OAuth Scopes

In the **"Auth"** tab under **"OAuth 2.0 Scopes"**, ensure you have:

- ✅ `r_liteprofile` - Basic profile info
- ✅ `r_emailaddress` - Email (for user identification)
- ✅ `w_member_social` - Post to personal profile
- ✅ `w_organization_social` - Post to organization pages (if applicable)

---

## Frontend Configuration

### 1. Frontend Environment Variables

Create or update `frontend/.env`:

```bash
# API Base URL
VITE_API_URL=http://localhost:8000

# OAuth Popup Window Dimensions (Optional)
VITE_OAUTH_POPUP_WIDTH=600
VITE_OAUTH_POPUP_HEIGHT=700
```

---

### 2. Verify API Client Configuration

Check `frontend/src/services/apiClient.ts` uses the correct base URL:

```typescript
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
```

---

## Testing the OAuth Flow

### 1. Start Both Servers

**Terminal 1 - Backend:**
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

---

### 2. Test Facebook Connection

1. Navigate to `http://localhost:3000/social-accounts`
2. Click **"Connect Facebook Page"** button
3. **OAuth popup should open** with Facebook login
4. Log in and select the Page to connect
5. **Popup should close automatically**
6. Check for success toast notification
7. **Verify account appears in list** with "Active" status

**Expected Behavior:**
- ✅ Popup opens centered on screen
- ✅ Redirects to Facebook OAuth consent
- ✅ After approval, redirects to `/auth/facebook/callback`
- ✅ Callback page posts message to parent window
- ✅ Main page receives message, calls API to complete connection
- ✅ Account card appears with Facebook logo and Page name

---

### 3. Test LinkedIn Connection

1. In Social Accounts page, click **"Connect LinkedIn Profile"**
2. OAuth popup opens with LinkedIn login
3. Authorize the app
4. Popup closes, success notification appears
5. Account card displays with LinkedIn profile

**Expected Behavior:**
- ✅ Similar flow to Facebook
- ✅ Account shows profile name and avatar
- ✅ Status is "Active"
- ✅ "Connected" timestamp is current

---

### 4. Test Quota Display

1. Check the **"Plan & Usage"** card at the top
2. Verify it shows:
   - Current plan (Free, Starter, Pro)
   - Accounts connected count (e.g., "2 / 2 accounts")
   - Posts published this month
   - Progress bar for usage
3. If at limit, connect buttons should be **disabled**

---

### 5. Test Account Actions

**Verify Account:**
1. Click the **"Verify"** button (🔄 icon) on an account card
2. Loading spinner appears on button
3. Success toast: "Account verified successfully"
4. "Last Verified" timestamp updates

**Disconnect Account:**
1. Click the **"Disconnect"** button (🗑️ icon)
2. Confirmation modal appears:
   - "Disconnect [Account Name]?"
   - Warning about scheduled posts
3. Click **"Disconnect"**
4. Account card disappears
5. Quota count decrements

---

### 6. Browser Console Checks

Open browser DevTools and check for:

**No errors in Console:**
```
✅ No CORS errors
✅ No 401/403 errors
✅ postMessage communication successful
```

**Network Tab:**
```
✅ GET /api/v1/social/accounts → 200 OK
✅ GET /api/v1/social/quota → 200 OK
✅ POST /api/v1/social/auth/{platform}/callback → 200 OK
✅ DELETE /api/v1/social/accounts/{id} → 200 OK
```

**Console Logs (if debug enabled):**
```javascript
OAuth callback received: { success: true, platform: "facebook" }
Account connected successfully
```

---

## Troubleshooting

### Issue: "OAuth popup blocked by browser"

**Cause:** Browser's popup blocker is active

**Solution:**
1. Allow popups for `localhost:3000`
2. In Chrome: Click the popup blocked icon in address bar
3. Select "Always allow popups from localhost"

---

### Issue: "Invalid redirect URI" error

**Cause:** Redirect URI mismatch between app settings and backend env var

**Solution:**
1. Verify `FACEBOOK_REDIRECT_URI` / `LINKEDIN_REDIRECT_URI` exactly matches:
   - Protocol: `http` or `https`
   - Domain: `localhost:3000` or your domain
   - Path: `/auth/{platform}/callback`
2. Update both backend `.env` and platform OAuth settings
3. Restart backend server

---

### Issue: "Token encryption failed"

**Cause:** Invalid or missing `SOCIAL_TOKEN_ENCRYPTION_KEY`

**Solution:**
1. Regenerate key: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
2. Update `.env` file
3. Restart backend
4. Reconnect all accounts (old tokens are unrecoverable)

---

### Issue: "Account shows 'Expired' status"

**Cause:** OAuth token has expired

**Solution:**
1. Click the **"Verify"** button on the account card
2. If verification fails, the account needs to be reconnected:
   - Click **"Disconnect"**
   - Click **"Connect [Platform]"** again
3. For production, implement automatic token refresh (future enhancement)

---

### Issue: "Quota shows wrong limits"

**Cause:** User's plan not properly reflected in `SocialMediaQuota` collection

**Solution:**
1. Check MongoDB:
   ```javascript
   db.social_media_quotas.findOne({ user_id: ObjectId("user_id") })
   ```
2. Verify `max_connected_accounts` matches user's plan:
   - Free: 0
   - Starter: 2
   - Pro: -1 (unlimited)
3. Update manually if needed:
   ```javascript
   db.social_media_quotas.updateOne(
     { user_id: ObjectId("user_id") },
     { $set: { max_connected_accounts: 2 } }
   )
   ```

---

### Issue: "CORS errors in browser console"

**Cause:** Backend CORS middleware not configured for frontend origin

**Solution:**
1. Check `backend/app/main.py` CORS settings:
   ```python
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["http://localhost:3000"],  # Add frontend URL
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   ```
2. Restart backend

---

### Issue: "postMessage not received by parent window"

**Cause:** Origin mismatch or popup closed before message sent

**Solution:**
1. Check callback page sends message:
   ```typescript
   if (window.opener) {
     window.opener.postMessage({ success: true, platform }, 'http://localhost:3000');
   }
   ```
2. Verify useOAuth hook listens for correct origin:
   ```typescript
   if (event.origin !== 'http://localhost:3000') return;
   ```
3. Ensure popup isn't closed before message is sent (keep callback page open for 1-2 seconds)

---

## Database Verification

### Check Connected Accounts

```javascript
// MongoDB Shell
db.connected_accounts.find({ user_id: ObjectId("user_id") }).pretty()
```

**Expected Fields:**
- `platform`: "facebook" or "linkedin"
- `account_type`: "page" or "profile"
- `encrypted_access_token`: Should be a long encrypted string
- `status`: "active"
- `token_expires_at`: Future date

---

### Check Encryption

```javascript
// Verify token is encrypted (should NOT be readable)
db.connected_accounts.findOne({ user_id: ObjectId("user_id") }).encrypted_access_token
// Should look like: "gAAAAABl..."
```

⚠️ **Never log or expose `encrypted_access_token` in plaintext!**

---

## Next Steps

Once OAuth flows are working:

1. ✅ **Test with multiple accounts** - Connect 2+ Facebook Pages and LinkedIn profiles
2. ✅ **Test quota enforcement** - Try connecting more than plan allows
3. ✅ **Test account verification** - Verify all accounts successfully
4. ✅ **Test disconnection** - Disconnect and reconnect accounts
5. 🔄 **Enhance Content Generator** - Add social channel selection
6. 🔜 **Phase 2: Scheduling** - Build publishing profiles and content calendar

---

## Security Checklist

Before deploying to production:

- [ ] Use HTTPS for all redirect URIs
- [ ] Store `SOCIAL_TOKEN_ENCRYPTION_KEY` in secure vault (AWS Secrets Manager, Azure Key Vault)
- [ ] Rotate encryption key periodically (requires re-connecting all accounts)
- [ ] Enable rate limiting on OAuth endpoints
- [ ] Monitor for suspicious OAuth activity
- [ ] Implement automatic token refresh
- [ ] Add audit logging for all account connections/disconnections
- [ ] Review platform API usage and respect rate limits
- [ ] Set up alerts for token encryption failures
- [ ] Implement backup strategy for encrypted tokens

---

## Support Resources

- **Facebook Graph API Docs:** https://developers.facebook.com/docs/graph-api/
- **LinkedIn API Docs:** https://docs.microsoft.com/en-us/linkedin/
- **OAuth 2.0 RFC:** https://datatracker.ietf.org/doc/html/rfc6749
- **Fernet Encryption:** https://cryptography.io/en/latest/fernet/

---

**Document Owner:** Engineering Team  
**Last Updated:** October 16, 2025  
**Status:** ✅ Ready for Testing
