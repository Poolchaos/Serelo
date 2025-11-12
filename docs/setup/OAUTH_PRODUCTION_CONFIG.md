# Serelo Production OAuth Configuration

## Production Environment URLs

**Frontend:** `https://app.serelo.artemisinnovations.co.za`
**API:** `https://api.serelo.artemisinnovations.co.za`

---

## Google Cloud Console Setup

### Quick Links
- **Google Cloud Console:** https://console.cloud.google.com/
- **OAuth Credentials:** https://console.cloud.google.com/apis/credentials
- **OAuth Consent Screen:** https://console.cloud.google.com/apis/credentials/consent

---

## OAuth Consent Screen Configuration

```
User Type: External
App Name: Serelo
User Support Email: support@artemisinnovations.co.za
Developer Contact: your-email@artemisinnovations.co.za

Authorized Domain:
  - artemisinnovations.co.za

Scopes Required:
  - openid
  - .../auth/userinfo.email
  - .../auth/userinfo.profile
```

---

## OAuth Client Configuration

### Authorized JavaScript Origins
```
https://app.serelo.artemisinnovations.co.za
https://api.serelo.artemisinnovations.co.za
```

### Authorized Redirect URIs
```
https://app.serelo.artemisinnovations.co.za/auth/callback/google
https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google/callback
```

**Note:** The frontend callback is the primary one. The API callback can be used for server-side flows.

---

## Environment Variables

Add to your production `.env` or environment configuration:

```bash
# Frontend URL
FRONTEND_URL=https://app.serelo.artemisinnovations.co.za

# Google OAuth Credentials
GOOGLE_AUTH_CLIENT_ID=xxxxx.apps.googleusercontent.com
GOOGLE_AUTH_CLIENT_SECRET=GOCSPX-xxxxx

# OAuth State Secret (generate with: python -c "import secrets; print(secrets.token_urlsafe(32))")
OAUTH_STATE_SECRET=your-secure-random-32-char-string
```

---

## Docker Compose Configuration

Add to `docker-compose.yml` under the API service:

```yaml
services:
  api:
    environment:
      - GOOGLE_AUTH_CLIENT_ID=${GOOGLE_AUTH_CLIENT_ID}
      - GOOGLE_AUTH_CLIENT_SECRET=${GOOGLE_AUTH_CLIENT_SECRET}
      - OAUTH_STATE_SECRET=${OAUTH_STATE_SECRET}
      - FRONTEND_URL=https://app.serelo.artemisinnovations.co.za
```

---

## API Endpoints

### User Initiates OAuth Flow
```http
GET https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google
```
Redirects user to Google consent screen.

### User Returns from Google (Callback)
```http
GET https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google/callback?code=xxx&state=xxx
```
Handled automatically by the OAuth service.

### Link Account (Requires Authentication)
```http
GET https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google?linking=true
Authorization: Bearer <access_token>
```

---

## Security Checklist

- [ ] OAuth credentials saved securely (not in Git)
- [ ] OAUTH_STATE_SECRET is cryptographically random (32+ chars)
- [ ] HTTPS enabled on both domains
- [ ] Redirect URIs match exactly (no trailing slashes)
- [ ] Redis is running (required for state management)
- [ ] CORS configured for frontend domain
- [ ] Different credentials for dev/staging/production

---

## Testing Flow

1. User clicks "Sign in with Google" on frontend
2. Frontend calls: `GET /api/v1/auth/oauth/google`
3. API redirects to Google with PKCE challenge
4. User approves on Google consent screen
5. Google redirects to: `https://app.serelo.artemisinnovations.co.za/auth/callback/google?code=xxx&state=xxx`
6. Frontend extracts code/state and calls API callback endpoint
7. API validates state, exchanges code for token, creates/logs in user
8. API returns JWT tokens + user info
9. Frontend stores tokens and redirects to dashboard

---

## Troubleshooting

### Error: "redirect_uri_mismatch"
- Check redirect URIs in Google Console match exactly
- Verify HTTPS (not HTTP) in production
- No trailing slashes

### Error: "invalid_client"
- Wrong CLIENT_ID or CLIENT_SECRET
- Check environment variables are loaded
- Verify you're using production credentials (not dev)

### Error: "Email not provided"
- Email scope not approved by user
- Check consent screen scopes include userinfo.email

---

## Generate Secrets

### OAUTH_STATE_SECRET
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Or using OpenSSL:
```bash
openssl rand -base64 32
```

---

## References

- Full Setup Guide: `docs/guides/GOOGLE_OAUTH_SETUP.md`
- OAuth Schemas: `backend/app/schemas/oauth.py`
- OAuth Service: `backend/app/services/auth_oauth_service.py`
- OAuth Endpoints: `backend/app/api/v1/auth.py` (lines 720+)
