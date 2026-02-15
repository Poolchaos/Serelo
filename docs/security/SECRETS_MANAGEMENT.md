# Secrets Management Guide

**Version:** 1.0
**Last Updated:** October 21, 2025
**Owner:** DevOps / Security Team

---

## Overview

This document describes how secrets (API keys, passwords, tokens) are managed in the Serelo project to prevent exposure and maintain security.

---

## Current State (As of October 21, 2025)

### ✅ Git History Audit - VERIFIED CLEAN

**Audit Date:** October 21, 2025
**Auditor:** Autonomous AI Developer (Claude 4.5)
**Method:** Git log analysis for secret patterns

**Results:**
- ✅ No `.env` files found in git history
- ✅ No OpenAI API keys (`sk-proj-*`, `sk-*`) found in commits
- ✅ No JWT secrets found in commits
- ✅ No Paystack keys found in commits
- ✅ `.gitignore` properly configured with `.env` entry

**Conclusion:** Repository history is clean. No secret rotation required due to git exposure.

### Secrets Inventory

The following secrets are currently in use (stored in `.env` file, **never committed**):

| Secret Type | Environment Variable | Purpose | Rotation Schedule |
|------------|---------------------|---------|------------------|
| MongoDB Password | `MONGO_PASSWORD` | Database authentication | Every 90 days |
| JWT Secret Key | `JWT_SECRET_KEY` | Access token signing | Every 90 days |
| JWT Refresh Secret | `JWT_REFRESH_SECRET_KEY` | Refresh token signing | Every 90 days |
| OpenAI API Key | `OPENAI_API_KEY` | GPT-4o content generation | On compromise only |
| Paystack Secret | `PAYSTACK_SECRET_KEY` | Payment processing | On compromise only |
| Facebook App Secret | `FACEBOOK_APP_SECRET` | OAuth integration | On compromise only |
| LinkedIn App Secret | `LINKEDIN_APP_SECRET` | OAuth integration | On compromise only |
| reCAPTCHA Secret | `RECAPTCHA_SECRET_KEY` | Bot detection | On compromise only |
| MinIO Root Password | `MINIO_ROOT_PASSWORD` | Object storage | Every 90 days |
| Redis Password | `REDIS_PASSWORD` | Cache/broker auth | Every 90 days |
| Social Token Encryption Key | `SOCIAL_TOKEN_ENCRYPTION_KEY` | Encrypt OAuth tokens in DB | Every 90 days |

---

## Preventive Controls

### 1. Git Pre-Commit Hook

**Location:** `.git/hooks/pre-commit`

**Protection:**
- Blocks commits containing `.env` files
- Detects common API key patterns (OpenAI, Paystack)
- Provides clear error messages to developers

**Testing:**
```powershell
# Try to commit a .env file (should fail)
git add .env
git commit -m "test"
# Expected: Error message, commit blocked
```

**Bypass (Emergency Only):**
```powershell
git commit --no-verify -m "message"
```
⚠️ **WARNING:** Only use `--no-verify` after manual review confirms no secrets are present.

### 2. .gitignore Configuration

**Protected Files:**
- `.env` (root)
- `backend/.env`
- `frontend/.env`
- `**/*.env` (any .env in subdirectories)

**Verification:**
```powershell
git status
# .env should never appear in untracked files or staged changes
```

### 3. Environment Variable Management

**Development:**
- Use `.env` file (gitignored)
- Copy from `.env.example` and fill in real values
- Never share `.env` via Slack, email, or commit

**Production:**
- Use environment variables set in deployment platform
- Or use secret management service (Azure Key Vault, AWS Secrets Manager)
- Never hardcode secrets in `docker-compose.prod.yml`

**CI/CD:**
- Use GitHub Secrets or Jenkins Credentials
- Reference secrets by name, never inline values

---

## Secret Rotation Procedures

### When to Rotate Secrets

**Immediate Rotation Required:**
- Secret exposed in git history (even if removed)
- Secret shared via insecure channel (Slack, email)
- Team member with access leaves company
- Suspected compromise or unauthorized access
- After security incident

**Scheduled Rotation:**
- Internal secrets (JWT, database passwords): Every 90 days
- External API keys: Only on compromise (vendor manages rotation)

### How to Rotate Secrets

#### 1. JWT Secrets (JWT_SECRET_KEY, JWT_REFRESH_SECRET_KEY)

```powershell
# Generate new secrets (32+ bytes, base64 encoded)
$secret = [System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
echo $secret

# Update .env file with new values
# Restart backend services
docker-compose restart backend
```

**⚠️ Impact:** All users will be logged out and must re-authenticate.

#### 2. Database Passwords (MONGO_PASSWORD, MINIO_ROOT_PASSWORD)

```powershell
# MongoDB
docker exec -it serelo-mongodb-1 mongosh
> use admin
> db.changeUserPassword("serelo_user", "NEW_PASSWORD_HERE")

# Update .env
# Restart services
docker-compose restart
```

#### 3. External API Keys (OpenAI, Paystack, OAuth)

1. Log into provider dashboard
2. Revoke old key/secret
3. Generate new key/secret
4. Update `.env`
5. Test integration
6. Restart services

**Testing After Rotation:**
```powershell
# Test OpenAI
curl -X POST http://localhost:8000/api/v1/health/integrations/openai

# Test Paystack
curl -X POST http://localhost:8000/api/v1/health/integrations/paystack
```

---

## Incident Response (Secret Exposure)

### If a Secret is Committed to Git

**IMMEDIATE ACTIONS:**

1. **Assume Compromise:** Treat the secret as public knowledge
2. **Rotate Immediately:** Follow rotation procedure for exposed secret
3. **Audit Impact:**
   - Check logs for unauthorized access
   - Review billing for unexpected charges (OpenAI, Paystack)
   - Check for unauthorized data access (MongoDB)
4. **Rewrite Git History (if recent):**
   ```powershell
   # Contact DevOps lead before executing
   # This requires team coordination
   ```
5. **Document Incident:** Update this file with incident details

### If a Secret is Shared Insecurely

1. Rotate the secret immediately
2. Notify security team
3. Review communication channels for other exposures

---

## Developer Guidelines

### ✅ DO:
- Copy `.env.example` to `.env` for local development
- Store secrets in `.env` (gitignored)
- Use environment variables in code: `os.getenv("SECRET_NAME")`
- Ask DevOps for production secret values (never commit)
- Report suspected secret exposure immediately

### ❌ DON'T:
- Commit `.env` files to git
- Hardcode secrets in source code
- Share secrets via Slack, email, or screenshots
- Log secret values (even in debug mode)
- Use `--no-verify` without manual review
- Reuse secrets across environments (dev vs. prod)

---

## Future Improvements

**Planned Enhancements:**
- [ ] Implement secret scanning in CI/CD (GitHub Advanced Security or GitGuardian)
- [ ] Migrate production secrets to Azure Key Vault or AWS Secrets Manager
- [ ] Add secret rotation automation (Vault, Kubernetes secrets rotation)
- [ ] Implement secret expiry monitoring and alerting
- [ ] Add secret access auditing (who accessed which secret when)

---

## References

- OWASP Secret Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
- NIST SP 800-57: Key Management Best Practices
- Gap Analysis: `docs/gap_analysis/gap_analysis_2025-10-21.md` (GAP-S01)

---

**Document Status:** ✅ Active
**Next Review:** January 21, 2026 (90 days)
**Change Log:**
- 2025-10-21: Initial version, git history audit completed
