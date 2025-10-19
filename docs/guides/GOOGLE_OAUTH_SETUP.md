# Google OAuth Setup Guide for Serelo

**Production URLs:**
- Frontend: https://app.serelo.artemisinnovations.co.za
- API: https://api.serelo.artemisinnovations.co.za

## Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **"Select a project"** → **"New Project"**
3. Project details:
   - **Project Name:** `Serelo` or `Serelo Production`
   - **Organization:** Artemis Innovations (if applicable)
   - Click **"Create"**

## Step 2: Enable Google+ API

1. In your project, go to **"APIs & Services"** → **"Library"**
2. Search for **"Google+ API"** (or "Google People API")
3. Click **"Enable"**

## Step 3: Configure OAuth Consent Screen

### Choose User Type
1. Go to **"APIs & Services"** → **"OAuth consent screen"**
2. Select **"External"** (for public use) or **"Internal"** (if you have Google Workspace)
3. Click **"Create"**

### App Information
Fill in the following:

**App name:** `Serelo`

**User support email:** Your support email (e.g., `support@artemisinnovations.co.za`)

**App logo:** (Optional) Upload your Serelo logo (120x120px minimum)

**App domain information:**
- **Application home page:** `https://app.serelo.artemisinnovations.co.za`
- **Application privacy policy:** `https://app.serelo.artemisinnovations.co.za/privacy`
- **Application terms of service:** `https://app.serelo.artemisinnovations.co.za/terms`

**Authorized domains:**
- Add: `artemisinnovations.co.za`

**Developer contact information:** Your email address

Click **"Save and Continue"**

### Scopes
1. Click **"Add or Remove Scopes"**
2. Add the following scopes:
   - ✅ `.../auth/userinfo.email` - See your primary Google Account email address
   - ✅ `.../auth/userinfo.profile` - See your personal info, including any personal info you've made publicly available
   - ✅ `openid` - Associate you with your personal info on Google

3. Click **"Update"** → **"Save and Continue"**

### Test Users (if External)
If you selected "External" user type and haven't published:
1. Add test user emails who can access during development
2. Click **"Add Users"** and enter email addresses
3. Click **"Save and Continue"**

### Summary
Review and click **"Back to Dashboard"**

## Step 4: Create OAuth 2.0 Credentials

1. Go to **"APIs & Services"** → **"Credentials"**
2. Click **"+ Create Credentials"** → **"OAuth client ID"**

### Application Type
- Select: **"Web application"**

### Name
- Enter: `Serelo Web Client` or `Serelo Production`

### Authorized JavaScript Origins
Add both:
```
https://app.serelo.artemisinnovations.co.za
https://api.serelo.artemisinnovations.co.za
```

### Authorized Redirect URIs
Add the following redirect URIs:
```
https://app.serelo.artemisinnovations.co.za/auth/callback/google
https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google/callback
```

**Important:** The frontend callback handles the user flow, API callback is for direct server-side handling.

Click **"Create"**

## Step 5: Save Your Credentials

After creation, you'll see a dialog with:
- **Client ID:** `xxxxx.apps.googleusercontent.com`
- **Client Secret:** `GOCSPX-xxxxx`

**⚠️ IMPORTANT:** Save these securely! You'll add them to your environment variables.

You can also download the JSON file for backup.

## Step 6: Configure Backend Environment Variables

Add to your backend `.env` file (or environment configuration):

```bash
# OAuth User Authentication (Google Login)
GOOGLE_AUTH_CLIENT_ID="YOUR_CLIENT_ID.apps.googleusercontent.com"
GOOGLE_AUTH_CLIENT_SECRET="GOCSPX-YOUR_CLIENT_SECRET"
OAUTH_STATE_SECRET="your-random-secret-key-min-32-chars-long"

# Frontend URL (used for OAuth redirects)
FRONTEND_URL="https://app.serelo.artemisinnovations.co.za"
```

### Generate OAUTH_STATE_SECRET

Run this Python command to generate a secure secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Or use OpenSSL:

```bash
openssl rand -base64 32
```

## Step 7: Update Docker Compose (if using Docker)

Add to your `docker-compose.yml` under the API service:

```yaml
services:
  api:
    environment:
      # ... existing vars ...
      - GOOGLE_AUTH_CLIENT_ID=${GOOGLE_AUTH_CLIENT_ID}
      - GOOGLE_AUTH_CLIENT_SECRET=${GOOGLE_AUTH_CLIENT_SECRET}
      - OAUTH_STATE_SECRET=${OAUTH_STATE_SECRET}
      - FRONTEND_URL=https://app.serelo.artemisinnovations.co.za
```

## Step 8: Test OAuth Flow

### Test Endpoints

1. **Initiate OAuth (Login/Register):**
   ```
   GET https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google
   ```
   This redirects to Google's consent screen

2. **Initiate OAuth (Link Account - requires authentication):**
   ```
   GET https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google?linking=true
   Authorization: Bearer <access_token>
   ```

3. **OAuth Callback (automatic after user consents):**
   ```
   GET https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google/callback?code=xxx&state=xxx
   ```

### Testing Checklist

✅ **New User Registration:**
- User clicks "Sign in with Google"
- User is redirected to Google consent screen
- User approves permissions
- User is redirected back to your app
- New account is created
- User receives access + refresh tokens

✅ **Existing User Login:**
- User with Google account clicks "Sign in with Google"
- User logs in successfully
- Receives new tokens

✅ **Link Google to Existing Account:**
- User with password account logs in normally
- Goes to settings → Login Methods
- Clicks "Link Google Account"
- Successfully links Google account
- Can now log in with either password or Google

✅ **OAuth-only User (No Password):**
- User registered via Google
- Cannot use password reset (appropriate error shown)
- Can set password from account settings

## Step 9: Local Development Setup (Optional)

For local testing, create a separate OAuth client:

### Create Development OAuth Client

1. In Google Cloud Console → Credentials → Create OAuth Client ID
2. **Name:** `Serelo Development`
3. **Authorized JavaScript origins:**
   ```
   http://localhost:3001
   http://localhost:3000
   ```
4. **Authorized redirect URIs:**
   ```
   http://localhost:3001/auth/callback/google
   http://localhost:8000/api/v1/auth/oauth/google/callback
   ```

5. Use these credentials in your local `.env`:
   ```bash
   GOOGLE_AUTH_CLIENT_ID="dev-client-id.apps.googleusercontent.com"
   GOOGLE_AUTH_CLIENT_SECRET="GOCSPX-dev-secret"
   FRONTEND_URL="http://localhost:3001"
   ```

## Security Best Practices

### 1. Keep Secrets Secure
- ✅ Never commit OAuth secrets to Git
- ✅ Use environment variables or secret managers (AWS Secrets Manager, Azure Key Vault)
- ✅ Rotate secrets periodically
- ✅ Different credentials for dev/staging/production

### 2. Validate Redirect URIs
- ✅ Only add exact URLs you control
- ✅ Use HTTPS in production (never HTTP)
- ✅ Avoid wildcards in redirect URIs

### 3. Monitor Usage
- Check Google Cloud Console → "APIs & Services" → "Dashboard"
- Monitor for suspicious activity
- Set up quotas and alerts

### 4. PKCE Implementation
- ✅ Already implemented in your OAuth service
- ✅ Protects against authorization code interception
- ✅ SHA256 code challenge method

### 5. State Parameter
- ✅ Already implemented with HMAC signatures
- ✅ Stored in Redis with 10-minute TTL
- ✅ Prevents CSRF attacks

## Common Issues & Solutions

### Issue: "redirect_uri_mismatch" Error
**Solution:** Ensure the redirect URI in your Google Console exactly matches the one in your code. Check for:
- Trailing slashes
- HTTP vs HTTPS
- Exact path matching

### Issue: "invalid_client" Error
**Solution:**
- Verify CLIENT_ID and CLIENT_SECRET are correct
- Check if OAuth client is enabled
- Ensure you're using the right credentials for the environment

### Issue: "access_denied" by user
**Solution:** This is normal - user clicked "Cancel". Handle gracefully in your frontend.

### Issue: "Email not provided by OAuth provider"
**Solution:**
- Ensure email scope is requested
- User may have denied email access
- Check consent screen scopes

## Deployment Checklist

Before deploying to production:

- [ ] OAuth consent screen configured with correct URLs
- [ ] Production OAuth client created
- [ ] Redirect URIs match exactly (including protocol)
- [ ] Environment variables set in production
- [ ] OAUTH_STATE_SECRET is cryptographically secure
- [ ] Redis is running and accessible (for state management)
- [ ] Frontend callback page implemented
- [ ] HTTPS enabled on both frontend and API
- [ ] CORS configured correctly
- [ ] Privacy policy and Terms of Service URLs are valid
- [ ] Test all OAuth scenarios in production

## Support & Resources

- [Google OAuth 2.0 Documentation](https://developers.google.com/identity/protocols/oauth2)
- [OAuth 2.0 Playground](https://developers.google.com/oauthplayground/) - Test your setup
- [Google Cloud Console](https://console.cloud.google.com/)

## Next Steps

After setting up Google OAuth:

1. **Implement frontend components** (Tasks 9-11 in your todo list)
2. **Create account management endpoints** (Task 7)
3. **Update password reset logic** (Task 8)
4. **Write comprehensive tests** (Task 13)
5. **Consider adding GitHub/Microsoft OAuth** (Phase 2)

---

**Need Help?**
- Google Cloud Console: https://console.cloud.google.com/
- Contact: support@artemisinnovations.co.za
