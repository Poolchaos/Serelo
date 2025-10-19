# .env Configuration Checklist

Quick checklist to populate your `.env` file with the newly added variables.

---

## ✅ What You Already Have Configured

- ✅ MongoDB (localhost:27017)
- ✅ Redis (localhost:6379)
- ✅ S3/MinIO (localhost:9000)
- ✅ JWT Secret Key
- ✅ OpenAI API Key
- ✅ Paystack Keys (test mode)
- ✅ LinkedIn OAuth (for publishing)
- ✅ Social Token Encryption Key

---

## ⏰ To Do Now (Critical)

### 1. Generate OAuth State Secret
**Required for OAuth security (even if not using OAuth yet)**

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy the output and add to `.env`:
```bash
OAUTH_STATE_SECRET=<paste-generated-string-here>
```

**Time:** 30 seconds
**Priority:** 🔴 Critical

---

## 📋 To Do Soon (Important)

### 2. Configure Email (SMTP)
**Required for:** User verification emails, password reset emails

**Gmail Setup (easiest):**
1. Enable 2FA on Gmail: https://myaccount.google.com/security
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Add to `.env`:
   ```bash
   SMTP_USERNAME=your-email@gmail.com
   SMTP_PASSWORD=xxxx xxxx xxxx xxxx
   ```

**Time:** 5 minutes
**Priority:** 🟡 Important (users can register without it, but no email verification)

---

### 3. Set Up Google OAuth
**Required for:** "Sign in with Google" functionality

**Steps:**
1. Read: `docs/OAUTH_QUICK_START.md` (15-minute guide)
2. Go to: https://console.cloud.google.com/
3. Create OAuth credentials
4. Add to `.env`:
   ```bash
   GOOGLE_AUTH_CLIENT_ID=xxxxx.apps.googleusercontent.com
   GOOGLE_AUTH_CLIENT_SECRET=GOCSPX-xxxxx
   ```

**Time:** 15-20 minutes
**Priority:** 🟡 Important (nice to have, not required for basic functionality)

---

## 🔵 Optional (Can Skip for Now)

### 4. GitHub OAuth (Phase 2)
**For:** "Sign in with GitHub" functionality

Leave empty in `.env`:
```bash
GITHUB_AUTH_CLIENT_ID=
GITHUB_AUTH_CLIENT_SECRET=
```

**Priority:** 🔵 Optional (Phase 2 feature)

---

### 5. Microsoft OAuth (Phase 2)
**For:** "Sign in with Microsoft" functionality

Leave empty in `.env`:
```bash
MICROSOFT_AUTH_CLIENT_ID=
MICROSOFT_AUTH_CLIENT_SECRET=
```

**Priority:** 🔵 Optional (Phase 2 feature)

---

## 🎯 Minimal Working Configuration

To get the app running with OAuth backend support:

### Must Have:
```bash
OAUTH_STATE_SECRET=<generate-with-python-command-above>
FRONTEND_URL=http://localhost:3001  # ✅ Already set
```

### Should Have (for full functionality):
```bash
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-gmail-app-password
GOOGLE_AUTH_CLIENT_ID=xxxxx.apps.googleusercontent.com
GOOGLE_AUTH_CLIENT_SECRET=GOCSPX-xxxxx
```

### Can Skip:
```bash
GITHUB_AUTH_CLIENT_ID=  # Leave empty
GITHUB_AUTH_CLIENT_SECRET=  # Leave empty
MICROSOFT_AUTH_CLIENT_ID=  # Leave empty
MICROSOFT_AUTH_CLIENT_SECRET=  # Leave empty
```

---

## 📝 Current Status of Your .env

| Variable | Status | Action Needed |
|----------|--------|---------------|
| `MONGODB_URL` | ✅ Configured | None |
| `REDIS_URL` | ✅ Configured | None |
| `S3_ENDPOINT` | ✅ Configured | None |
| `JWT_SECRET_KEY` | ✅ Configured | None |
| `OPENAI_API_KEY` | ✅ Configured | None |
| `PAYSTACK_SECRET_KEY` | ✅ Configured | None |
| `FRONTEND_URL` | ✅ Configured | None |
| `OAUTH_STATE_SECRET` | ❌ Empty | **Generate now** |
| `SMTP_USERNAME` | ❌ Empty | Configure for emails |
| `SMTP_PASSWORD` | ❌ Empty | Configure for emails |
| `GOOGLE_AUTH_CLIENT_ID` | ❌ Empty | Configure for Google login |
| `GOOGLE_AUTH_CLIENT_SECRET` | ❌ Empty | Configure for Google login |
| `GITHUB_AUTH_CLIENT_ID` | ❌ Empty | Optional (Phase 2) |
| `GITHUB_AUTH_CLIENT_SECRET` | ❌ Empty | Optional (Phase 2) |
| `MICROSOFT_AUTH_CLIENT_ID` | ❌ Empty | Optional (Phase 2) |
| `MICROSOFT_AUTH_CLIENT_SECRET` | ❌ Empty | Optional (Phase 2) |

---

## 🚀 Quick Start Commands

### 1. Generate OAuth State Secret (30 seconds)
```bash
# Run this command:
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Copy output and paste into .env:
# OAUTH_STATE_SECRET=<paste-here>
```

### 2. Test Configuration (optional)
```bash
# Check Redis is running:
redis-cli ping
# Should return: PONG

# Check MongoDB is running:
docker ps | grep mongo
# Should show running container

# Test app startup:
cd backend
python -m uvicorn app.main:app --reload
# Should start without errors
```

---

## 📚 Documentation References

| Topic | Document | Time |
|-------|----------|------|
| **OAuth Setup** | `docs/OAUTH_QUICK_START.md` | 15 min |
| **Google OAuth Details** | `docs/guides/GOOGLE_OAUTH_SETUP.md` | Reference |
| **Email Configuration** | `docs/ENV_CONFIGURATION_GUIDE.md` | 5 min |
| **Production Setup** | `docs/OAUTH_PRODUCTION_CONFIG.md` | Reference |

---

## ✨ Summary

**Right Now (30 seconds):**
1. Generate `OAUTH_STATE_SECRET` with Python command
2. Add to `.env`
3. Done! Backend OAuth infrastructure is ready

**Next (15 minutes - optional):**
1. Follow `docs/OAUTH_QUICK_START.md`
2. Set up Google OAuth credentials
3. Add to `.env`
4. Test Google login flow

**Later (5 minutes - optional):**
1. Configure Gmail SMTP
2. Test email sending
3. Enable email verification

---

## 🆘 Need Help?

**Question:** "Do I need to configure all of these?"
**Answer:** No! Minimum required is just `OAUTH_STATE_SECRET`. Everything else is optional.

**Question:** "Will the app work without Google OAuth configured?"
**Answer:** Yes! Users can still register/login with email+password. Google OAuth is just an additional login method.

**Question:** "What if I don't configure SMTP?"
**Answer:** Users can register, but won't receive verification emails. They'll be auto-verified in development mode.

---

**Ready to start?** Run the Python command above to generate `OAUTH_STATE_SECRET` and add it to your `.env` file! 🚀
