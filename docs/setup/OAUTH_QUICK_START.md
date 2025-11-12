# Google OAuth Quick Start Guide

**⏱️ Time Required:** 15-20 minutes
**👤 For:** Artemis Innovations / Serelo Production Setup

---

## Step 1: Access Google Cloud Console (2 min)

1. Go to: https://console.cloud.google.com/
2. Sign in with your Google Workspace account
3. Click **"Select a project"** → **"New Project"**
4. Name: `Serelo`
5. Click **"Create"**

---

## Step 2: Configure OAuth Consent Screen (5 min)

1. Navigate to: **"APIs & Services"** → **"OAuth consent screen"**
2. Select **"External"** → Click **"Create"**

3. Fill in **App Information:**
   ```
   App name: Serelo
   User support email: support@artemisinnovations.co.za
   Application home page: https://app.serelo.artemisinnovations.co.za
   Application privacy policy: https://app.serelo.artemisinnovations.co.za/privacy
   Application terms of service: https://app.serelo.artemisinnovations.co.za/terms

   Authorized domains: artemisinnovations.co.za

   Developer contact: your-email@artemisinnovations.co.za
   ```

4. Click **"Save and Continue"**

5. **Scopes** → Click **"Add or Remove Scopes"**
   - Select: `openid`
   - Select: `.../auth/userinfo.email`
   - Select: `.../auth/userinfo.profile`
   - Click **"Update"** → **"Save and Continue"**

6. **Test users** (optional during development)
   - Add your email addresses
   - Click **"Save and Continue"**

7. **Summary** → Click **"Back to Dashboard"**

---

## Step 3: Create OAuth Credentials (5 min)

1. Navigate to: **"APIs & Services"** → **"Credentials"**
2. Click **"+ Create Credentials"** → **"OAuth client ID"**

3. **Application type:** Web application
4. **Name:** `Serelo Production`

5. **Authorized JavaScript origins:**
   ```
   https://app.serelo.artemisinnovations.co.za
   https://api.serelo.artemisinnovations.co.za
   ```

6. **Authorized redirect URIs:**
   ```
   https://app.serelo.artemisinnovations.co.za/auth/callback/google
   https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google/callback
   ```

7. Click **"Create"**

8. **Save your credentials:**
   - **Client ID:** `xxxxx-xxxxx.apps.googleusercontent.com`
   - **Client Secret:** `GOCSPX-xxxxx`

   ⚠️ **Copy these now! You'll need them in the next step.**

---

## Step 4: Configure Backend Environment (3 min)

1. Open your production `.env` file or environment configuration

2. Add these variables:
   ```bash
   # Frontend URL
   FRONTEND_URL=https://app.serelo.artemisinnovations.co.za

   # Google OAuth (paste your credentials from Step 3)
   GOOGLE_AUTH_CLIENT_ID=xxxxx-xxxxx.apps.googleusercontent.com
   GOOGLE_AUTH_CLIENT_SECRET=GOCSPX-xxxxx

   # Generate OAuth State Secret
   OAUTH_STATE_SECRET=your-secure-random-32-char-string
   ```

3. **Generate OAUTH_STATE_SECRET:**

   Run this command:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Or:
   ```bash
   openssl rand -base64 32
   ```

   Copy the output and paste as `OAUTH_STATE_SECRET`

4. **Save the file**

---

## Step 5: Deploy & Test (5 min)

### If using Docker:

1. Update `docker-compose.yml`:
   ```yaml
   services:
     api:
       environment:
         - GOOGLE_AUTH_CLIENT_ID=${GOOGLE_AUTH_CLIENT_ID}
         - GOOGLE_AUTH_CLIENT_SECRET=${GOOGLE_AUTH_CLIENT_SECRET}
         - OAUTH_STATE_SECRET=${OAUTH_STATE_SECRET}
         - FRONTEND_URL=https://app.serelo.artemisinnovations.co.za
   ```

2. Restart services:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

### Test the OAuth Flow:

1. Open browser: `https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google`
2. You should be redirected to Google's consent screen
3. Sign in with your Google account
4. After approval, you'll be redirected to your callback URL

✅ **If you see the callback URL with `?code=xxx&state=xxx`, OAuth is working!**

---

## Common Issues & Fixes

### ❌ "redirect_uri_mismatch"
**Fix:** Go back to Google Console → Credentials → Edit your OAuth client
- Ensure redirect URIs match **exactly** (including `https://` and no trailing slash)
- Check: `https://app.serelo.artemisinnovations.co.za/auth/callback/google`

### ❌ "invalid_client"
**Fix:**
- Verify `GOOGLE_AUTH_CLIENT_ID` and `GOOGLE_AUTH_CLIENT_SECRET` are correct
- Check environment variables are loaded: `docker-compose config | grep GOOGLE`

### ❌ "access_denied"
**Fix:** User clicked "Cancel" - this is expected behavior

### ❌ "Email not provided"
**Fix:** Go back to OAuth consent screen → Scopes
- Ensure `userinfo.email` scope is selected

---

## Next Steps

After OAuth is working:

1. **Implement Frontend:** Add "Sign in with Google" button to your login page
2. **Create Callback Page:** Handle the OAuth callback in your React app
3. **Account Settings:** Add UI to link/unlink Google account
4. **Test Scenarios:**
   - New user registration via Google
   - Existing user login via Google
   - Link Google to existing password account

---

## Development Environment (Optional)

To test locally, create a **separate** OAuth client:

1. **Name:** `Serelo Development`
2. **Authorized JavaScript origins:**
   ```
   http://localhost:3000
   http://localhost:8000
   ```
3. **Authorized redirect URIs:**
   ```
   http://localhost:3000/auth/callback/google
   http://localhost:8000/api/v1/auth/oauth/google/callback
   ```
4. Use these credentials in your local `.env` file

---

## Security Reminders

- ✅ Never commit OAuth secrets to Git
- ✅ Use HTTPS in production (not HTTP)
- ✅ Different credentials for dev/staging/production
- ✅ Rotate secrets periodically
- ✅ Monitor usage in Google Cloud Console

---

## Resources

- **Full Setup Guide:** `docs/guides/GOOGLE_OAUTH_SETUP.md`
- **Production Config:** `docs/OAUTH_PRODUCTION_CONFIG.md`
- **Implementation Summary:** `docs/features/OAUTH_IMPLEMENTATION_SUMMARY.md`
- **Google Cloud Console:** https://console.cloud.google.com/
- **OAuth 2.0 Docs:** https://developers.google.com/identity/protocols/oauth2

---

## Support

**Questions?**
- Email: support@artemisinnovations.co.za
- Check logs: `docker-compose logs api | grep -i oauth`

**Test Endpoints:**
- Initiate: `https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google`
- Callback: (automatic from Google)
- Health: `https://api.serelo.artemisinnovations.co.za/health`
