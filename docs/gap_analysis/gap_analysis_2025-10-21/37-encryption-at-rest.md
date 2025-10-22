# Implementation Plan: Encryption at Rest

**Gap ID:** GAP-S11
**Priority:** MEDIUM (Security)
**Category:** Security - Data Protection
**Estimated Effort:** 3 days
**Dependencies:** None

---

## Overview

**Problem:** No verified encryption at rest for sensitive data:
- MongoDB data not encrypted
- Redis cache not encrypted
- MinIO/S3 storage encryption status unknown
- Database backups not encrypted
- Secrets in environment files

**Risk Level:** MEDIUM
- **Security:** Data breach if storage compromised
- **Compliance:** GDPR Art. 32, POPIA Section 19 require encryption
- **Legal:** Fines up to €20M (GDPR) or R10M (POPIA)
- **Reputation:** Loss of customer trust

**Current State:**
- ❌ MongoDB running without encryption at rest
- ❌ Redis storing session data unencrypted
- ❌ MinIO buckets not configured for encryption
- ❌ Backup files stored without encryption

**Required by Law:**
- **GDPR Art. 32(1)(a):** "Encryption of personal data"
- **POPIA Section 19(1):** "Secure processing of special personal information"

---

## Encryption Strategy

### Production Environment
- **MongoDB Atlas:** Enable encryption at rest (free on M10+)
- **Redis:** Enable encrypted volumes (AWS EBS encryption)
- **MinIO/S3:** Enable SSE-S3 or SSE-KMS
- **Backups:** Encrypt with AES-256 before upload

### Development Environment
- **MongoDB:** Optional (test data only)
- **Redis:** Optional
- **MinIO:** Optional
- **Rationale:** Dev environment contains no real user data

---

## Implementation Plan

### Phase 1: MongoDB Encryption at Rest (4 hours)

**Option 1: MongoDB Atlas (Recommended)**

MongoDB Atlas provides automatic encryption at rest on M10+ clusters.

**Step 1.1: Verify Current Configuration**

```powershell
# Check if using MongoDB Atlas
$MONGODB_URL = $env:MONGODB_URL
if ($MONGODB_URL -match "mongodb\+srv://.*\.mongodb\.net") {
    Write-Host "✅ Using MongoDB Atlas"
} else {
    Write-Host "⚠️ Using self-hosted MongoDB"
}
```

**Step 1.2: Enable Encryption (Atlas)**

1. Log in to MongoDB Atlas: https://cloud.mongodb.com/
2. Navigate to your cluster
3. Click **Configuration** → **Advanced Configuration**
4. Enable **Encryption at Rest**
   - **Provider:** AWS KMS (recommended) or Azure Key Vault
   - **Key:** Create new CMK (Customer Master Key)
5. Apply changes (requires cluster restart)

**Step 1.3: Verify Encryption Enabled**

```python
# Script to verify MongoDB encryption
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio

async def verify_encryption():
    client = AsyncIOMotorClient(os.getenv('MONGODB_URL'))

    # Get server info
    server_info = await client.server_info()

    # Check encryption status (Atlas-specific)
    admin_db = client.admin
    result = await admin_db.command('getParameter', 'encryptionKeyManagement')

    if result.get('ok') == 1:
        print("✅ Encryption at rest is ENABLED")
        print(f"   Provider: {result.get('provider', 'Unknown')}")
    else:
        print("❌ Encryption at rest is DISABLED or not verifiable")

asyncio.run(verify_encryption())
```

**Option 2: Self-Hosted MongoDB (Enterprise)**

```yaml
# mongod.conf
security:
  enableEncryption: true
  encryptionKeyFile: /etc/mongodb/encryption-key
  encryptionCipherMode: AES256-CBC

# Generate encryption key
openssl rand -base64 32 > /etc/mongodb/encryption-key
chmod 600 /etc/mongodb/encryption-key
```

---

### Phase 2: Redis Encryption (3 hours)

**Step 2.1: Enable EBS Volume Encryption (AWS)**

For EC2-hosted Redis:

```bash
# Create encrypted EBS volume
aws ec2 create-volume \
  --availability-zone eu-west-1a \
  --size 20 \
  --volume-type gp3 \
  --encrypted \
  --kms-key-id alias/aws/ebs

# Attach to EC2 instance
aws ec2 attach-volume \
  --volume-id vol-1234567890abcdef \
  --instance-id i-1234567890abcdef \
  --device /dev/sdf

# Mount volume
sudo mkfs -t ext4 /dev/sdf
sudo mount /dev/sdf /var/lib/redis
```

**Step 2.2: Use Redis Cloud (Managed, Encrypted by Default)**

```powershell
# Update docker-compose.yml for Redis Cloud
services:
  # Remove local Redis container
  # redis:
  #   image: redis:6-alpine

  api:
    environment:
      - REDIS_URL=redis://default:password@redis-12345.c1.us-east-1-2.ec2.cloud.redislabs.com:12345
```

**Step 2.3: Verify Redis Encryption**

```python
# Test Redis connection with TLS
import redis
import os

client = redis.Redis.from_url(
    os.getenv('REDIS_URL'),
    ssl=True,
    ssl_cert_reqs='required'
)

# Test connection
client.ping()
print("✅ Redis connection with TLS successful")
```

---

### Phase 3: MinIO/S3 Encryption (4 hours)

**Step 3.1: Enable SSE-S3 Encryption**

Update: `docker-compose.yml` or MinIO configuration

```yaml
services:
  minio:
    image: minio/minio:latest
    environment:
      - MINIO_ROOT_USER=admin
      - MINIO_ROOT_PASSWORD=${MINIO_ROOT_PASSWORD}
      # Enable SSE (server-side encryption)
      - MINIO_SSE_AUTO_ENCRYPTION=on
    command: server /data --console-address ":9001"
```

**Step 3.2: Configure Bucket Encryption**

```python
# Script to enable bucket encryption
from minio import Minio
from minio.sse import SseS3
import os

client = Minio(
    os.getenv('MINIO_ENDPOINT'),
    access_key=os.getenv('MINIO_ACCESS_KEY'),
    secret_key=os.getenv('MINIO_SECRET_KEY'),
    secure=True
)

# Enable default encryption on bucket
client.set_bucket_encryption(
    'serelo-uploads',
    SseS3()  # AES256 encryption
)

print("✅ Bucket encryption enabled")
```

**Step 3.3: Verify Files Are Encrypted**

```python
# Check if object is encrypted
from minio import Minio

client = Minio(...)

# Upload test file
client.fput_object(
    'serelo-uploads',
    'test-encryption.txt',
    '/tmp/test.txt',
    sse=SseS3()  # Force encryption
)

# Get object metadata
stat = client.stat_object('serelo-uploads', 'test-encryption.txt')

if 'x-amz-server-side-encryption' in stat.metadata:
    print(f"✅ Object encrypted with {stat.metadata['x-amz-server-side-encryption']}")
else:
    print("❌ Object NOT encrypted")
```

**For AWS S3 (Production):**

```bash
# Enable default encryption on S3 bucket
aws s3api put-bucket-encryption \
  --bucket serelo-uploads-production \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      },
      "BucketKeyEnabled": true
    }]
  }'

# Verify encryption
aws s3api get-bucket-encryption --bucket serelo-uploads-production
```

---

### Phase 4: Backup Encryption (4 hours)

**Step 4.1: Encrypt MongoDB Backups**

Update: `backend/scripts/backup_mongodb.sh`

```bash
#!/bin/bash
#
# MongoDB backup with AES-256 encryption
#

set -e

BACKUP_DIR="/tmp/mongodb-backup-$(date +%Y%m%d-%H%M%S)"
ENCRYPTION_KEY="${BACKUP_ENCRYPTION_KEY}"  # From environment

# Create backup
mongodump --uri="${MONGODB_URL}" --out="${BACKUP_DIR}"

# Compress
tar -czf "${BACKUP_DIR}.tar.gz" -C /tmp "$(basename ${BACKUP_DIR})"

# Encrypt with AES-256
openssl enc -aes-256-cbc \
  -salt \
  -in "${BACKUP_DIR}.tar.gz" \
  -out "${BACKUP_DIR}.tar.gz.enc" \
  -pass "pass:${ENCRYPTION_KEY}"

# Upload encrypted backup to S3
aws s3 cp "${BACKUP_DIR}.tar.gz.enc" \
  s3://serelo-backups/mongodb/

# Cleanup
rm -rf "${BACKUP_DIR}" "${BACKUP_DIR}.tar.gz" "${BACKUP_DIR}.tar.gz.enc"

echo "✅ Encrypted backup uploaded"
```

**Step 4.2: Decrypt Backup for Restore**

Create: `backend/scripts/restore_mongodb.sh`

```bash
#!/bin/bash
#
# Restore MongoDB from encrypted backup
#

set -e

BACKUP_FILE=$1
ENCRYPTION_KEY="${BACKUP_ENCRYPTION_KEY}"

if [ -z "$BACKUP_FILE" ]; then
  echo "Usage: ./restore_mongodb.sh <backup-file.tar.gz.enc>"
  exit 1
fi

# Download from S3
aws s3 cp "s3://serelo-backups/mongodb/${BACKUP_FILE}" /tmp/

# Decrypt
openssl enc -aes-256-cbc -d \
  -in "/tmp/${BACKUP_FILE}" \
  -out "/tmp/${BACKUP_FILE%.enc}" \
  -pass "pass:${ENCRYPTION_KEY}"

# Decompress
tar -xzf "/tmp/${BACKUP_FILE%.enc}" -C /tmp

# Restore
BACKUP_DIR=$(basename "${BACKUP_FILE%.tar.gz.enc}")
mongorestore --uri="${MONGODB_URL}" --drop "/tmp/${BACKUP_DIR}"

# Cleanup
rm -rf "/tmp/${BACKUP_FILE}" "/tmp/${BACKUP_FILE%.enc}" "/tmp/${BACKUP_DIR}"

echo "✅ Database restored from encrypted backup"
```

**Step 4.3: Store Encryption Key Securely**

```bash
# Store encryption key in AWS Secrets Manager
aws secretsmanager create-secret \
  --name serelo/backup-encryption-key \
  --secret-string "$(openssl rand -base64 32)"

# Retrieve in scripts
BACKUP_ENCRYPTION_KEY=$(aws secretsmanager get-secret-value \
  --secret-id serelo/backup-encryption-key \
  --query SecretString \
  --output text)
```

---

### Phase 5: Documentation (2 hours)

Create: `docs/security/ENCRYPTION.md`

```markdown
# Encryption Documentation

**Last Updated:** 2025-10-21
**Owner:** Security Team

---

## Encryption at Rest

### MongoDB Atlas
- **Status:** ✅ ENABLED
- **Provider:** AWS KMS
- **Algorithm:** AES-256
- **Key Management:** AWS managed keys
- **Cluster:** M10 (production)

### Redis
- **Status:** ✅ ENABLED
- **Method:** Encrypted EBS volumes (AWS)
- **Algorithm:** AES-256-XTS
- **Key Management:** AWS KMS

### MinIO/S3
- **Status:** ✅ ENABLED
- **Method:** SSE-S3 (server-side encryption)
- **Algorithm:** AES-256
- **Default Encryption:** All buckets

### Backups
- **Status:** ✅ ENABLED
- **Method:** OpenSSL AES-256-CBC
- **Key Storage:** AWS Secrets Manager
- **Key Rotation:** Annual (January)

---

## Encryption in Transit

### HTTPS/TLS
- **Status:** ✅ ENABLED
- **Protocol:** TLS 1.2, TLS 1.3
- **Certificate:** Let's Encrypt (auto-renewal)
- **HSTS:** Enabled (1 year)

### Database Connections
- **MongoDB:** TLS 1.2+ (enforced by Atlas)
- **Redis:** TLS 1.2+ (Redis Cloud)
- **MinIO:** HTTPS only

---

## Key Management

### Production Keys
- **Location:** AWS Secrets Manager + KMS
- **Access:** Restricted to production IAM roles
- **Rotation:** Annual for encryption keys
- **Backup:** Keys backed up to offline storage

### Development Keys
- **Location:** `.env` file (gitignored)
- **Access:** Development team only
- **Rotation:** Not required (test data only)

---

## Compliance

### GDPR Art. 32
✅ Encryption of personal data at rest and in transit

### POPIA Section 19
✅ Appropriate security measures for processing special personal information

---

## Verification Procedures

### Monthly Checks
- [ ] MongoDB encryption status
- [ ] Redis volume encryption
- [ ] S3 bucket encryption policy
- [ ] Backup encryption test (restore from encrypted backup)
- [ ] TLS certificate expiry

### Annual Review
- [ ] Encryption key rotation
- [ ] Algorithm review (upgrade if needed)
- [ ] Compliance audit

---

## Emergency Procedures

### Key Compromise
1. Immediately rotate compromised key
2. Re-encrypt all data with new key
3. Investigate breach source
4. Notify affected users (if required)

### Data Breach
1. Isolate affected systems
2. Verify encryption was active
3. Assess if encrypted data was accessed
4. Follow incident response plan

---

**Questions?** Contact: security@artemisinnovations.co.za
```

---

## Testing

### Verification Tests

```powershell
# Test 1: Verify MongoDB encryption
python -c "
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio
import os

async def test():
    client = AsyncIOMotorClient(os.getenv('MONGODB_URL'))
    result = await client.admin.command('getParameter', 'encryptionKeyManagement')
    print('MongoDB encryption:', 'ENABLED' if result.get('ok') else 'DISABLED')

asyncio.run(test())
"

# Test 2: Verify S3 bucket encryption
aws s3api get-bucket-encryption --bucket serelo-uploads-production

# Expected output:
# {
#     "ServerSideEncryptionConfiguration": {
#         "Rules": [
#             {
#                 "ApplyServerSideEncryptionByDefault": {
#                     "SSEAlgorithm": "AES256"
#                 },
#                 "BucketKeyEnabled": true
#             }
#         ]
#     }
# }

# Test 3: Verify backup encryption
./backend/scripts/backup_mongodb.sh
# Should produce .tar.gz.enc file

# Test restore from encrypted backup
./backend/scripts/restore_mongodb.sh mongodb-backup-20251021.tar.gz.enc
# Should successfully restore database

# Test 4: Verify Redis TLS
redis-cli --tls --cacert /path/to/ca.crt -h redis.example.com ping
# Expected: PONG
```

---

## Verification Checklist

- [ ] MongoDB Atlas encryption at rest enabled
- [ ] MongoDB encryption verified (getParameter command)
- [ ] Redis using encrypted volumes or Redis Cloud
- [ ] MinIO/S3 default encryption enabled on all buckets
- [ ] Test file uploaded to S3 shows encryption metadata
- [ ] Backup script encrypts files with AES-256
- [ ] Restore script successfully decrypts backups
- [ ] Encryption keys stored in AWS Secrets Manager
- [ ] Documentation created (`ENCRYPTION.md`)
- [ ] Monthly verification checklist created
- [ ] Team trained on encryption procedures

---

## Success Criteria

1. ✅ MongoDB data encrypted at rest (Atlas or Enterprise)
2. ✅ Redis data encrypted at rest (EBS volumes)
3. ✅ S3/MinIO objects encrypted by default
4. ✅ All backups encrypted before upload
5. ✅ Encryption keys managed securely (Secrets Manager)
6. ✅ Documentation complete and accessible
7. ✅ Compliance requirements met (GDPR Art. 32, POPIA Section 19)
8. ✅ Encryption can be verified programmatically
9. ✅ Restore from encrypted backup tested successfully
10. ✅ Zero plaintext sensitive data on disk

**Estimated Total Time:** 3 days (1 DevOps engineer + 1 security engineer)

---

## Related Gaps

- **GAP-S01:** Secrets in Git History (Plan 01) - Key management
- **GAP-S02:** PII in Logs (Plan 02) - Complementary data protection
- **GAP-D02:** Backup & DR (Plan 28) - Backup encryption integration
- **GAP-S08:** HTTPS Enforcement (Plan 29) - Encryption in transit

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** Security Team
