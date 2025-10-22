# .env Configuration Guide - Missing Values

This guide helps you populate the newly added environment variables in your `.env` file.

---

## 📧 Email Configuration (SMTP)

**Purpose:** Send verification emails, password reset emails, etc.

### Gmail Setup (Recommended for Development)

1. **Enable 2-Factor Authentication** on your Gmail account
2. Go to: https://myaccount.google.com/apppasswords
3. Generate an "App Password" for "Mail"
4. Copy the 16-character password

**Add to `.env`:**
```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx  # 16-char app password from step 3
EMAIL_FROM=noreply@artemisinnovations.co.za
EMAIL_FROM_NAME=Serelo
```

### Alternative Email Providers

**SendGrid:**
```bash
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USERNAME=apikey
SMTP_PASSWORD=your-sendgrid-api-key
```

**Mailgun:**
```bash
SMTP_HOST=smtp.mailgun.org
SMTP_PORT=587
SMTP_USERNAME=postmaster@your-domain.mailgun.org
SMTP_PASSWORD=your-mailgun-password
```

---

## 🌐 Frontend Configuration

**Purpose:** OAuth redirects, email links, CORS

**For Development (localhost):**
```bash
FRONTEND_URL=http://localhost:3000
```

**For Production:**
```bash
FRONTEND_URL=https://app.serelo.artemisinnovations.co.za
```

---

## 🔐 OAuth User Authentication

### Google OAuth (Required for Google Login)

**Purpose:** Allow users to register/login with Google accounts

**Setup Steps:**
1. Follow: `docs/OAUTH_QUICK_START.md` or `docs/guides/GOOGLE_OAUTH_SETUP.md`
2. Go to: https://console.cloud.google.com/
3. Create OAuth client credentials
4. Copy Client ID and Secret

**Add to `.env`:**
```bash
GOOGLE_AUTH_CLIENT_ID=xxxxx-xxxxx.apps.googleusercontent.com
GOOGLE_AUTH_CLIENT_SECRET=GOCSPX-xxxxxxxxxxxxx
```

**Important:** Make sure redirect URIs are configured:
- Development: `http://localhost:3000/auth/callback/google`
- Production: `https://app.serelo.artemisinnovations.co.za/auth/callback/google`

---

### GitHub OAuth (Optional - Phase 2)

**Purpose:** Allow users to register/login with GitHub accounts

**Setup Steps:**
1. Go to: https://github.com/settings/developers
2. Click "New OAuth App"
3. Fill in:
   - **Application name:** Serelo
   - **Homepage URL:** `https://app.serelo.artemisinnovations.co.za`
   - **Authorization callback URL:** `https://app.serelo.artemisinnovations.co.za/auth/callback/github`
4. Click "Register application"
5. Copy Client ID and generate Client Secret

**Add to `.env`:**
```bash
GITHUB_AUTH_CLIENT_ID=your-github-client-id
GITHUB_AUTH_CLIENT_SECRET=your-github-client-secret
```

**Leave empty for now if not using GitHub login.**

---

### Microsoft OAuth (Optional - Phase 2)

**Purpose:** Allow users to register/login with Microsoft accounts

**Setup Steps:**
1. Go to: https://portal.azure.com/
2. Navigate to "Azure Active Directory" → "App registrations"
3. Click "New registration"
4. Fill in:
   - **Name:** Serelo
   - **Supported account types:** Accounts in any organizational directory and personal Microsoft accounts
   - **Redirect URI:** `https://app.serelo.artemisinnovations.co.za/auth/callback/microsoft`
5. Copy Application (client) ID
6. Go to "Certificates & secrets" → "New client secret"
7. Copy the secret value

**Add to `.env`:**
```bash
MICROSOFT_AUTH_CLIENT_ID=your-microsoft-client-id
MICROSOFT_AUTH_CLIENT_SECRET=your-microsoft-client-secret
```

**Leave empty for now if not using Microsoft login.**

---

### OAuth State Secret (Required)

**Purpose:** CSRF protection for OAuth flows (HMAC signing of state tokens)

**Generate secure random string (32+ characters):**

**Option 1 - Python:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Option 2 - OpenSSL:**
```bash
openssl rand -base64 32
```

**Option 3 - PowerShell:**
```powershell
-join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})
```

**Add to `.env`:**
```bash
OAUTH_STATE_SECRET=your-generated-32-plus-character-random-string
```

**⚠️ IMPORTANT:**
- Must be at least 32 characters
- Must be cryptographically secure random
- Never commit to Git
- Different for dev/staging/production

---

## 🎯 Quick Start for Development

If you just want to get started quickly with minimal configuration:

### Minimal Setup (No OAuth, No Email)

**Already configured:**
- ✅ MongoDB (localhost)
- ✅ Redis (localhost)
- ✅ S3/MinIO (localhost)
- ✅ JWT secrets
- ✅ OpenAI API key
- ✅ Paystack keys
- ✅ Social media publishing (LinkedIn configured)

**Leave empty (optional features):**
- Email (SMTP) - users can register but won't get verification emails
- Google OAuth - users must use password login
- GitHub/Microsoft OAuth - not needed for Phase 1

**Must configure:**
1. **FRONTEND_URL** (already set to `http://localhost:3000`)
2. **OAUTH_STATE_SECRET** (generate even if not using OAuth yet - for future):
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

---

## 🚀 Production Setup

For production deployment, you **must** configure:

### Required:
- ✅ All MongoDB/Redis URLs (use production hostnames)
- ✅ JWT_SECRET_KEY (generate new secure key)
- ✅ FRONTEND_URL (production URL)
- ✅ OAUTH_STATE_SECRET (generate secure key)
- ✅ Email SMTP (for user verification)

### Highly Recommended:
- ✅ Google OAuth (modern user experience)
- ✅ Paystack (billing)

### Optional:
- GitHub/Microsoft OAuth (Phase 2)
- Social media publishing OAuth (if using that feature)

---

## 📋 Summary of What's Missing in Your .env

Based on your current `.env` file, you need to populate:

### **Critical (Do Now):**
```bash
OAUTH_STATE_SECRET=  # Generate: python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### **Important (For Full Functionality):**
```bash
# Email
SMTP_USERNAME=  # Your Gmail address
SMTP_PASSWORD=  # Gmail app password

# Google OAuth
GOOGLE_AUTH_CLIENT_ID=  # From Google Cloud Console
GOOGLE_AUTH_CLIENT_SECRET=  # From Google Cloud Console
```

### **Optional (Can Leave Empty):**
```bash
GITHUB_AUTH_CLIENT_ID=
GITHUB_AUTH_CLIENT_SECRET=
MICROSOFT_AUTH_CLIENT_ID=
MICROSOFT_AUTH_CLIENT_SECRET=
FACEBOOK_APP_ID=
FACEBOOK_APP_SECRET=
FACEBOOK_CLIENT_ID=
FACEBOOK_CLIENT_SECRET=
```

---

## 🔒 Security Best Practices

1. **Never commit `.env` to Git** (already in `.gitignore`)
2. **Different secrets for dev/staging/production**
3. **Rotate secrets periodically** (every 90 days)
4. **Use environment-specific values:**
   - Dev: localhost URLs
   - Prod: production domain URLs
5. **Store production secrets securely:**
   - AWS Secrets Manager
   - Azure Key Vault
   - HashiCorp Vault
   - Or at minimum: encrypted storage

---

## 🧪 Testing Your Configuration

### Test Email (Optional):
```bash
cd backend
python -c "
from app.services.email_service import email_service
import asyncio
asyncio.run(email_service.send_verification_email(
    'your-email@gmail.com',
    'Test User',
    'test-token-123'
))
"
```

### Test OAuth State Secret:
```bash
python -c "
import hmac
import hashlib
secret = 'your-oauth-state-secret'
assert len(secret) >= 32, 'Secret too short!'
print('✅ OAuth state secret is valid')
"
```

### Test Redis Connection:
```bash
redis-cli ping
# Should return: PONG
```

---

## 📚 References

- **OAuth Setup:** `docs/OAUTH_QUICK_START.md`
- **Google OAuth Details:** `docs/guides/GOOGLE_OAUTH_SETUP.md`
- **Production Config:** `docs/OAUTH_PRODUCTION_CONFIG.md`
- **Full Implementation:** `docs/features/OAUTH_IMPLEMENTATION_SUMMARY.md`

---

## ❓ Need Help?

**Common Issues:**

1. **"Import error: app.services.email_service"**
   - SMTP settings are used by the app but won't break if missing
   - Email features just won't work until configured

2. **"OAuth endpoints return 500"**
   - Check OAUTH_STATE_SECRET is set
   - Check Redis is running: `redis-cli ping`
   - Check GOOGLE_AUTH_CLIENT_ID/SECRET are set

3. **"redirect_uri_mismatch" from Google**
   - Check redirect URIs in Google Console match exactly
   - Verify FRONTEND_URL is correct in `.env`

**Contact:**
- Email: support@artemisinnovations.co.za
- Check logs: `docker-compose logs api`
