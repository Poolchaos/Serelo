# Secret Rotation Procedures

**Product:** Serelo Content Generation Platform
**Last Updated:** 2025-11-08
**Owner:** Security Operations

---

## 📋 Overview

This document provides step-by-step procedures for rotating production secrets without service downtime. All secrets must be rotated on schedule or immediately upon compromise.

---

## 🔄 Rotation Schedule

| Secret Type | Rotation Frequency | Last Rotated | Next Due |
|-------------|-------------------|--------------|----------|
| JWT Secret Key | 90 days | - | - |
| Database Passwords | 90 days | - | - |
| Redis Password | 90 days | - | - |
| S3/MinIO Keys | 180 days | - | - |
| OpenAI API Key | On request / compromise | - | - |
| Paystack Keys | On request / compromise | - | - |
| OAuth Client Secrets | 180 days | - | - |
| Social Token Encryption Key | 90 days | - | - |

---

## 🔐 JWT Secret Key Rotation

**Impact:** Medium - Existing tokens will be invalidated
**Downtime:** Zero (with dual-key support)
**User Impact:** Users must re-authenticate

### Prerequisites

- [ ] Maintenance window announced (24-48 hours notice)
- [ ] New secret generated (32+ characters, cryptographically secure)
- [ ] Jenkins credentials updated
- [ ] Rollback plan confirmed

### Procedure

#### Step 1: Generate New Secret

```bash
# Generate cryptographically secure 64-character secret
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Store securely:** Save to password manager before proceeding.

#### Step 2: Update Jenkins Credentials

```bash
# Navigate to Jenkins
# Manage Jenkins → Credentials → System → Global credentials

# Update credential ID: PROD_JWT_SECRET_KEY
# Type: Secret text
# Value: <NEW_SECRET>
```

#### Step 3: Deploy with New Secret

```bash
# Trigger Jenkins deployment pipeline
# New API containers will use new JWT secret

# Verify new containers are running
ssh prod-server "docker ps | grep serelo-api"
```

#### Step 4: Rolling Restart (Zero-Downtime)

```bash
# SSH to production server
ssh prod-server

# Restart API instances one at a time
docker restart serelo-api-1
# Wait 30 seconds, verify health
curl -f https://api.serelo.com/health || echo "ALERT: Health check failed"

docker restart serelo-api-2  # If running multiple instances
# Wait 30 seconds, verify health
```

#### Step 5: Verify Token Invalidation

```bash
# Test with old token (should fail)
curl -H "Authorization: Bearer <OLD_TOKEN>" \
  https://api.serelo.com/api/v1/users/me

# Expected: 401 Unauthorized

# Test login flow (should succeed)
curl -X POST https://api.serelo.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"..."}'

# Expected: 200 OK with new access_token
```

#### Step 6: Update Documentation

- [ ] Update rotation tracking table above
- [ ] Document any issues encountered
- [ ] Store old secret securely for 30 days (emergency rollback)

### Rollback Procedure

If issues occur within 30 days:

```bash
# Revert Jenkins credential to old value
# Re-deploy via Jenkins pipeline
# Users will need to re-authenticate again
```

---

## 🗄️ MongoDB Password Rotation

**Impact:** High - Database access disruption
**Downtime:** <5 minutes
**User Impact:** Brief API unavailability

### Procedure

#### Step 1: Generate New Password

```bash
# Generate secure 32-character password
openssl rand -base64 32 | tr -d "=+/" | cut -c1-32
```

#### Step 2: Add New User to MongoDB

```bash
# Connect to MongoDB container
docker exec -it serelo-mongodb mongo -u admin -p <CURRENT_ADMIN_PASSWORD>

# Create new user with same permissions
use admin
db.createUser({
  user: "serelo_admin_new",
  pwd: "<NEW_PASSWORD>",
  roles: [
    { role: "readWrite", db: "serelo_db" },
    { role: "dbAdmin", db: "serelo_db" }
  ]
})
```

#### Step 3: Update Application Configuration

```bash
# Update Jenkins credentials
# Credential ID: SERELO_ROOT_USERNAME → serelo_admin_new
# Credential ID: SERELO_ROOT_PASSWORD → <NEW_PASSWORD>

# Update connection string
# Credential ID: SERELO_MONGODB_URL
# Value: mongodb://serelo_admin_new:<NEW_PASSWORD>@mongodb:27017/serelo_db
```

#### Step 4: Deploy and Verify

```bash
# Deploy via Jenkins pipeline
# Monitor logs for successful database connection

docker logs serelo-api 2>&1 | grep -i mongo
# Expected: "Connected to MongoDB" messages
```

#### Step 5: Remove Old User

```bash
# After 24 hours of stable operation
docker exec -it serelo-mongodb mongo -u admin -p <CURRENT_ADMIN_PASSWORD>

use admin
db.dropUser("serelo_admin")  # Old username
```

---

## 🔴 Redis Password Rotation

**Impact:** Medium - Cache invalidation
**Downtime:** <2 minutes
**User Impact:** Brief performance degradation

### Procedure

#### Step 1: Generate New Password

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

#### Step 2: Update Redis Configuration

```bash
# SSH to production server
ssh prod-server

# Update Redis config
docker exec serelo-redis redis-cli CONFIG SET requirepass "<NEW_PASSWORD>"
docker exec serelo-redis redis-cli -a <NEW_PASSWORD> CONFIG REWRITE
```

#### Step 3: Update Application

```bash
# Update Jenkins credential
# Credential ID: SERELO_REDIS_URL
# Value: redis://:<NEW_PASSWORD>@redis:6379

# Deploy via Jenkins
# Services will reconnect with new password
```

#### Step 4: Restart Redis Clients

```bash
docker restart serelo-api
docker restart serelo-celery-worker
docker restart serelo-celery-beat

# Verify connections
docker logs serelo-api 2>&1 | grep -i redis
```

---

## 🪣 S3/MinIO Access Keys Rotation

**Impact:** Medium - File upload/download disruption
**Downtime:** Zero (with dual-key support)
**User Impact:** None if done correctly

### Procedure

#### Step 1: Create New Access Key

```bash
# If using MinIO
docker exec serelo-minio mc admin user add myminio serelo_new <NEW_SECRET_KEY>
docker exec serelo-minio mc admin policy attach myminio readwrite --user serelo_new

# If using AWS S3
aws iam create-access-key --user-name serelo-production
# Save AccessKeyId and SecretAccessKey
```

#### Step 2: Update Application (Dual-Key Phase)

```bash
# Update Jenkins credentials with NEW key
# Keep OLD key active in S3/MinIO

# Deploy application
# Monitor for S3 errors
```

#### Step 3: Verify New Key Works

```bash
# Test file upload
curl -X POST https://api.serelo.com/api/v1/sources/upload \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@test.pdf"

# Check MinIO logs
docker logs serelo-minio 2>&1 | grep "serelo_new"
```

#### Step 4: Deactivate Old Key

```bash
# After 48 hours of stable operation

# MinIO
docker exec serelo-minio mc admin user disable myminio serelo_old

# AWS S3
aws iam delete-access-key --user-name serelo-production --access-key-id <OLD_KEY_ID>
```

---

## 🤖 OpenAI API Key Rotation

**Impact:** High - Generation service disruption
**Downtime:** <1 minute
**User Impact:** Brief generation unavailability

### When to Rotate

- Scheduled: On request (no fixed schedule)
- Emergency: Immediately if key compromised or leaked

### Procedure

#### Step 1: Create New API Key

1. Go to https://platform.openai.com/api-keys
2. Click "Create new secret key"
3. Name: `serelo-production-YYYYMMDD`
4. Save key securely

#### Step 2: Update Jenkins and Deploy

```bash
# Update Jenkins credential
# Credential ID: PROD_OPENAI_API_KEY
# Value: sk-proj-...

# Deploy via Jenkins pipeline
# Monitor generation jobs
```

#### Step 3: Verify Generations Work

```bash
# Trigger test generation
curl -X POST https://api.serelo.com/api/v1/posts/generate \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"projectId":"...","sourceIds":[...],"voice":"Professional"}'

# Monitor job completion
curl https://api.serelo.com/api/v1/jobs/<JOB_ID>
```

#### Step 4: Revoke Old Key

```bash
# After 24 hours of stable operation
# Go to OpenAI dashboard → API Keys
# Revoke old key
```

---

## 💳 Paystack Keys Rotation

**Impact:** Critical - Payment processing disruption
**Downtime:** <1 minute
**User Impact:** Brief payment unavailability

### Procedure

#### Step 1: Generate New Keys

1. Go to https://dashboard.paystack.com/#/settings/developer
2. Click "Regenerate" for Secret Key
3. Copy both new Secret Key and Public Key
4. **DO NOT** proceed until both keys are securely stored

#### Step 2: Update Backend (Secret Key)

```bash
# Update Jenkins credential
# Credential ID: PROD_PAYSTACK_SECRET_KEY
# Value: sk_live_...

# Deploy API via Jenkins
```

#### Step 3: Update Frontend (Public Key)

```bash
# Update Jenkins credential
# Credential ID: SERELO_PAYSTACK_PUBLIC
# Value: pk_live_...

# Deploy Web via Jenkins
```

#### Step 4: Verify Payment Flow

```bash
# Test subscription signup in staging
# Then test in production (small amount)

# Monitor webhook verification
docker logs serelo-api 2>&1 | grep "paystack"
```

---

## 🔒 OAuth Client Secrets Rotation

**Impact:** Medium - OAuth login disruption
**Downtime:** Zero
**User Impact:** None (tokens remain valid)

### Google OAuth

```bash
# 1. Go to Google Cloud Console → APIs & Services → Credentials
# 2. Find "Serelo Production OAuth Client"
# 3. Click Edit → Reset Secret → Copy new secret
# 4. Update Jenkins credential: PROD_GOOGLE_AUTH_CLIENT_SECRET
# 5. Deploy API
# 6. Test Google login flow
```

### GitHub OAuth

```bash
# 1. Go to GitHub → Settings → Developer settings → OAuth Apps
# 2. Find "Serelo" → Generate new client secret
# 3. Update Jenkins credential: PROD_GITHUB_AUTH_CLIENT_SECRET
# 4. Deploy API
# 5. Test GitHub login flow
```

### Microsoft OAuth

```bash
# 1. Go to Azure Portal → App registrations → Serelo
# 2. Certificates & secrets → New client secret
# 3. Update Jenkins credential: PROD_MICROSOFT_AUTH_CLIENT_SECRET
# 4. Deploy API
# 5. Test Microsoft login flow
```

---

## 🔑 Social Token Encryption Key Rotation

**Impact:** High - Existing social tokens invalidated
**Downtime:** Zero
**User Impact:** Users must reconnect social accounts

### Procedure

```bash
# 1. Generate new encryption key
python3 -c "import secrets; print(secrets.token_hex(32))"

# 2. Update Jenkins credential
# Credential ID: SERELO_SOCIAL_ENCRYPTION_KEY
# Value: <NEW_KEY>

# 3. Deploy API
# Note: Existing encrypted tokens cannot be decrypted
# Users will need to re-authenticate social accounts

# 4. Optional: Migrate existing tokens
# Run migration script to re-encrypt with new key
docker exec serelo-api python /app/scripts/migrate_social_tokens.py \
  --old-key <OLD_KEY> --new-key <NEW_KEY>
```

---

## 🚨 Emergency Rotation (Compromised Secret)

If a secret is compromised or leaked:

### Immediate Actions (< 15 minutes)

1. **Revoke compromised secret** at source (OpenAI, Paystack, AWS, etc.)
2. **Generate new secret** immediately
3. **Update Jenkins credentials**
4. **Deploy emergency hotfix** via Jenkins
5. **Monitor for unauthorized access** in logs and audit trail

### Communication

```
SECURITY ALERT: [SECRET TYPE] Rotation

Status: IN PROGRESS
Impact: [Brief/Medium/Extended downtime expected]
ETA: [HH:MM UTC]

Actions:
- Compromised key revoked at [TIME]
- New key deployed at [TIME]
- Monitoring for unauthorized activity

Updates: Every 15 minutes until resolved
```

### Post-Incident

- [ ] Document incident in security log
- [ ] Review how secret was compromised
- [ ] Update security procedures to prevent recurrence
- [ ] Consider additional monitoring/alerting

---

## ✅ Rotation Checklist Template

Use this for each rotation:

- [ ] Maintenance window scheduled and announced
- [ ] New secret generated and stored securely
- [ ] Old secret backed up for rollback
- [ ] Jenkins credentials updated
- [ ] Application deployed successfully
- [ ] Service health verified
- [ ] Functionality tested end-to-end
- [ ] Old secret revoked/deleted (after grace period)
- [ ] Rotation tracking table updated
- [ ] Team notified of completion

---

## 📞 Emergency Contacts

| Issue | Contact | Backup |
|-------|---------|--------|
| Jenkins Access | DevOps Lead | Senior Engineer |
| MongoDB Issues | Database Admin | Operations Lead |
| AWS/S3 Issues | Cloud Architect | DevOps Lead |
| OpenAI Issues | Product Owner | Technical Lead |
| Paystack Issues | Finance Lead | Product Owner |

---

## 📚 Related Documentation

- [Backup and Recovery Procedures](./BACKUP_RECOVERY.md)
- [Production Deployment Guide](../PRODUCTION_DEPLOYMENT.md)
- [Security Incident Response](./INCIDENT_RESPONSE.md)
- [Jenkins Credentials Reference](../deployment/JENKINS_CREDENTIALS.md)

---

## 🔄 Document Maintenance

**Review Frequency:** After each rotation or quarterly

**Update Triggers:**
- New secret types added
- Rotation procedure changes
- Incident learnings

**Approval Required:** Security Lead + Operations Lead
