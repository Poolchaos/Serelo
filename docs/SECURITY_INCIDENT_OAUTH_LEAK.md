# 🚨 URGENT: OAuth Credentials Leaked - Action Required

**Date:** October 19, 2025  
**Severity:** CRITICAL  
**Status:** DOCUMENTATION FIXED - CREDENTIALS MUST BE ROTATED

---

## What Happened

OAuth credentials (Google Client ID/Secret, GitHub Client ID/Secret, OAuth State Secret) were accidentally included in documentation files and committed to git, making them visible in the repository history.

**Affected Files:**
- `docs/JENKINS_OAUTH_SETUP.md`
- `docs/JENKINS_CREDENTIALS_QUICK_REF.md`
- `docs/JENKINS_OAUTH_CREDENTIALS.md`
- `docs/OAUTH_DEPLOYMENT_READINESS.md`

**Leaked Credentials:**
- Google OAuth Client ID
- Google OAuth Client Secret
- GitHub OAuth App Client ID
- GitHub OAuth App Client Secret
- OAuth State Secret (HMAC signing key)

---

## ✅ Immediate Actions Taken

1. **Removed all credential values from documentation** - replaced with placeholders
2. **Added security warnings** to all OAuth documentation files
3. **Fixed commit created** - ready to push

---

## 🔴 REQUIRED ACTIONS (DO THESE NOW)

### 1. Rotate Google OAuth Credentials (5 minutes)

**Google Cloud Console:** https://console.cloud.google.com/apis/credentials

1. Go to your Google Cloud project
2. Navigate to **APIs & Services** → **Credentials**
3. Find your OAuth 2.0 Client ID
4. Click **Delete** to remove the compromised credentials
5. Click **Create Credentials** → **OAuth 2.0 Client ID**
6. Select **Web application**
7. Add authorized redirect URI:
   ```
   https://api.serelo.artemisinnovations.co.za/api/v1/auth/oauth/google/callback
   ```
8. Click **Create**
9. **Copy the new Client ID and Client Secret**

### 2. Rotate GitHub OAuth Credentials (3 minutes)

**GitHub OAuth Apps:** https://github.com/settings/developers

1. Go to your GitHub OAuth Apps
2. Find your Serelo OAuth App
3. Click on the app
4. Click **Generate a new client secret**
5. **Delete the old client secret**
6. **Copy the new client secret**

Note: You can keep the same Client ID if you want, or create a new OAuth App entirely.

### 3. Generate New OAuth State Secret (1 minute)

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy the output.

### 4. Update Local `.env` File

Update `backend/.env` with your **new** credentials:

```bash
# Google OAuth (NEW CREDENTIALS)
GOOGLE_AUTH_CLIENT_ID=<NEW_CLIENT_ID_FROM_GOOGLE>
GOOGLE_AUTH_CLIENT_SECRET=<NEW_CLIENT_SECRET_FROM_GOOGLE>

# GitHub OAuth (NEW CREDENTIALS)
GITHUB_AUTH_CLIENT_ID=<EXISTING_OR_NEW_CLIENT_ID>
GITHUB_AUTH_CLIENT_SECRET=<NEW_CLIENT_SECRET_FROM_GITHUB>

# OAuth State Secret (NEW SECRET)
OAUTH_STATE_SECRET=<NEW_SECRET_FROM_PYTHON_COMMAND>

# Frontend URL (unchanged)
FRONTEND_URL=http://localhost:3001
```

### 5. Test Locally

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Visit: http://localhost:8000/api/v1/auth/oauth/google/login

### 6. Update Jenkins Credentials

**Before deploying to production**, update Jenkins with your **new** credentials:

1. Go to Jenkins → Manage Credentials
2. Find and **update** (or delete & recreate):
   - `SERELO_GOOGLE_AUTH_CLIENT_ID` - new value
   - `SERELO_GOOGLE_AUTH_CLIENT_SECRET` - new value
   - `SERELO_GITHUB_AUTH_CLIENT_SECRET` - new value
   - `SERELO_OAUTH_STATE_SECRET` - new value

### 7. Commit & Deploy

```bash
# Add the security fixes
git add docs/

# Commit the security fix
git commit -m "security: Remove leaked OAuth credentials from documentation

- Replace all credential values with placeholders
- Add security warnings to OAuth documentation
- Credentials have been rotated"

# Push to trigger deployment
git push origin main
```

---

## 🔒 Security Impact Assessment

### Google OAuth
- **Risk:** Moderate - Someone could use your credentials to authenticate as your application
- **Mitigation:** Rotating credentials immediately prevents unauthorized access
- **Domain Restrictions:** Your redirect URI is restricted to your domain, limiting abuse

### GitHub OAuth
- **Risk:** Moderate - Similar to Google, someone could impersonate your app
- **Mitigation:** Generating new client secret invalidates old one immediately

### OAuth State Secret
- **Risk:** High - Used for HMAC signing of CSRF protection tokens
- **Mitigation:** Rotating immediately prevents potential CSRF attacks
- **Note:** Existing OAuth sessions will be invalidated

---

## 📋 Verification Checklist

After rotating credentials:

- [ ] Google OAuth credentials deleted in Google Cloud Console
- [ ] New Google OAuth credentials created
- [ ] GitHub OAuth client secret regenerated
- [ ] New OAuth state secret generated
- [ ] Local `.env` updated with new values
- [ ] Local testing successful (OAuth login works)
- [ ] Jenkins credentials updated with new values
- [ ] Documentation changes committed and pushed
- [ ] Production deployment successful
- [ ] Production OAuth login tested (Google & GitHub)

---

## 🛡️ Prevention Measures

**Going forward:**

1. **Never include actual credential values in documentation** - always use placeholders
2. **Review commits before pushing** - check for sensitive data
3. **Use git-secrets or similar tools** - prevents committing secrets
4. **Keep credentials in `.env` only** - never in tracked files
5. **GitGuardian alerts** - respond immediately to leaked credential alerts

---

## Git History Note

⚠️ **The leaked credentials are still in git history**. While we've removed them from current files, they remain in commit history. This is why **rotation is critical**.

To completely clean git history (optional, complex):
- Use `git filter-branch` or BFG Repo-Cleaner
- Force push to overwrite history
- All collaborators must re-clone

**Recommendation:** Since this is a private repo, rotating credentials is sufficient. Don't spend time rewriting history unless required.

---

## Next Steps After Rotation

1. ✅ Rotate all credentials (Google, GitHub, State Secret)
2. ✅ Update local `.env`
3. ✅ Test locally
4. ✅ Update Jenkins credentials
5. ✅ Commit security fix
6. ✅ Deploy to production
7. ✅ Test production OAuth flows
8. ✅ Monitor for any suspicious activity
9. ✅ Document incident in security log

---

## Support

If you encounter any issues:
- **Google OAuth errors:** Verify redirect URI matches exactly
- **GitHub OAuth errors:** Ensure new secret is copied correctly
- **Redis errors:** Check `OAUTH_STATE_SECRET` is set in both local and production
- **Jenkins build fails:** Verify all credential IDs are correct in Jenkins

---

**Status:** Ready to rotate. Follow steps above immediately to secure your OAuth implementation.
