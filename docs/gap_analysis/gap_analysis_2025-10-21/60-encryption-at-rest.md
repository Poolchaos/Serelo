# Implementation Plan 60: Encryption at Rest Verification

**Target Gap:** GAP-S11
**Priority:** MEDIUM - Security
**Estimated Effort:** 3 days
**Owner:** DevOps Engineer

## Overview

Verify and document encryption at rest for all data stores (MongoDB, Redis, MinIO/S3). Enable encryption where missing.

## Objectives

1. Audit current encryption status
2. Enable MongoDB encryption at rest
3. Enable MinIO/S3 server-side encryption
4. Document encryption configuration
5. Verify encryption with test data
6. Establish key rotation procedures

## Current State

**Problems:**
- ❌ No documentation of encryption status
- ⚠️ MongoDB runs in Docker (likely no encryption)
- ⚠️ Redis no encryption at rest
- ⚠️ MinIO encryption status unknown

**Data Sensitivity:**
- **MongoDB:** User PII, OAuth tokens (encrypted), post content
- **Redis:** Session data, Celery tasks (temporary)
- **MinIO:** Uploaded source files (PDFs, DOC files)

## Implementation

### Phase 1: Audit Current State

**Script:** `scripts/audit_encryption.sh`

```bash
#!/bin/bash

echo "=== Encryption at Rest Audit ==="

# Check MongoDB
echo -e "\n1. MongoDB:"
docker exec serelo-mongo mongosh --eval "
  db.adminCommand({ getParameter: 1, encryptionAtRest: 1 })
" 2>/dev/null || echo "  ❌ MongoDB encryption not configured"

# Check Redis
echo -e "\n2. Redis:"
docker exec serelo-redis redis-cli CONFIG GET dir
docker exec serelo-redis ls -la /data
echo "  ⚠️  Redis does not support encryption at rest natively"

# Check MinIO
echo -e "\n3. MinIO:"
docker exec serelo-minio mc admin info local | grep -i encrypt || echo "  Status unknown"

# Check disk encryption (host level)
echo -e "\n4. Host Disk Encryption:"
lsblk -f | grep -i crypt || echo "  ⚠️  No disk-level encryption detected"

echo -e "\n=== Audit Complete ==="
```

### Phase 2: MongoDB Encryption

**Option A: MongoDB Enterprise (Encryption at Rest)**

MongoDB Community Edition does NOT support native encryption at rest. Options:

1. **Upgrade to MongoDB Enterprise** ($$$ - not recommended for startup)
2. **Use encrypted volumes** (Docker volume encryption)
3. **MongoDB Atlas** (encryption included)

**Recommendation:** Use MongoDB Atlas (already planned for production)

**Atlas Setup:**

```yaml
# MongoDB Atlas Configuration
Cluster: M10 (Production minimum)
Provider: AWS
Region: us-east-1
Encryption at Rest: ✅ Enabled (default)
Encryption Method: AWS KMS (Key Management Service)
Key Rotation: Automatic (every 90 days)
```

**Verify Atlas encryption:**

```bash
# Check cluster encryption status
curl -u "$ATLAS_PUBLIC_KEY:$ATLAS_PRIVATE_KEY" \
  "https://cloud.mongodb.com/api/atlas/v1.0/groups/$PROJECT_ID/clusters/$CLUSTER_NAME" \
  | jq '.encryptionAtRestProvider'

# Should return: "AWS"
```

**Option B: Docker Volume Encryption (Development)**

For local development, use encrypted Docker volumes:

```bash
# Create encrypted volume using LUKS
cryptsetup luksFormat /dev/sdb
cryptsetup open /dev/sdb mongodb_encrypted
mkfs.ext4 /dev/mapper/mongodb_encrypted
mount /dev/mapper/mongodb_encrypted /var/lib/mongodb

# Update docker-compose.yml
volumes:
  mongodb_data:
    driver: local
    driver_opts:
      type: none
      device: /var/lib/mongodb
      o: bind
```

**Simplified Approach (Dev Environment):**

Development: Accept no encryption (test data only)
Staging: Use MongoDB Atlas (encryption included)
Production: Use MongoDB Atlas (encryption included)

### Phase 3: Redis Encryption

Redis does not support native encryption at rest. Options:

1. **Accept risk** (data is temporary, sessions expire)
2. **Encrypted disk volumes** (host-level)
3. **Redis Enterprise** ($$$ - overkill)

**Risk Assessment:**

- **Data stored:** Session tokens (expire 24h), Celery task queue (temporary)
- **Sensitivity:** LOW (tokens already encrypted, tasks ephemeral)
- **Decision:** Accept no encryption for Redis

**Mitigation:**
- Use short TTLs (24h for sessions)
- Don't store PII in Redis
- Document risk in security policy

### Phase 4: MinIO/S3 Encryption

**MinIO Server-Side Encryption (SSE-S3):**

**File:** `docker-compose.yml`

```yaml
services:
  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD}
      # Enable server-side encryption
      MINIO_KMS_SECRET_KEY: "serelo-minio-key:${MINIO_ENCRYPTION_KEY}"
    volumes:
      - minio_data:/data
```

**Generate encryption key:**

```bash
# Generate 32-byte key
openssl rand -base64 32 > minio_encryption.key

# Add to .env
echo "MINIO_ENCRYPTION_KEY=$(cat minio_encryption.key)" >> .env
```

**Configure bucket encryption:**

```bash
# Using mc (MinIO client)
mc alias set local http://localhost:9000 $MINIO_ROOT_USER $MINIO_ROOT_PASSWORD

# Enable SSE-S3 for bucket
mc encrypt set sse-s3 local/serelo-sources
mc encrypt set sse-s3 local/serelo-images

# Verify encryption
mc encrypt info local/serelo-sources
# Output: sse-s3 (AES-256)
```

**Python SDK (automatic encryption):**

```python
from minio import Minio
from minio.sse import SseS3

client = Minio(
    settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=settings.MINIO_USE_SSL
)

# Upload with SSE-S3 encryption
client.fput_object(
    "serelo-sources",
    "user123/document.pdf",
    "/tmp/upload.pdf",
    sse=SseS3()  # Automatic AES-256 encryption
)
```

**Production S3 (AWS):**

```python
import boto3

s3 = boto3.client('s3')

# Enable default encryption for bucket
s3.put_bucket_encryption(
    Bucket='serelo-sources',
    ServerSideEncryptionConfiguration={
        'Rules': [{
            'ApplyServerSideEncryptionByDefault': {
                'SSEAlgorithm': 'AES256'  # or 'aws:kms' for KMS
            },
            'BucketKeyEnabled': True
        }]
    }
)
```

### Phase 5: Documentation

**File:** `docs/security/ENCRYPTION.md`

```markdown
# Encryption at Rest

## Overview

This document describes encryption at rest configuration for all Serelo data stores.

## Data Stores

### 1. MongoDB

**Environment:** Development
- **Status:** ❌ **Not Encrypted**
- **Justification:** Test data only, acceptable risk
- **Mitigation:** Never use production data in dev environment

**Environment:** Staging & Production
- **Status:** ✅ **Encrypted**
- **Provider:** MongoDB Atlas
- **Encryption:** AWS KMS (Key Management Service)
- **Algorithm:** AES-256
- **Key Rotation:** Automatic (every 90 days)
- **Verification:**
  ```bash
  curl -u "$ATLAS_KEY:$ATLAS_SECRET" \
    "https://cloud.mongodb.com/api/atlas/v1.0/groups/$PROJECT_ID/clusters/serelo-prod" \
    | jq '.encryptionAtRestProvider'
  # Expected: "AWS"
  ```

### 2. Redis

**Environment:** All
- **Status:** ⚠️  **Not Encrypted**
- **Justification:**
  - Data is temporary (24h TTL for sessions)
  - No PII stored in Redis
  - Celery tasks are ephemeral
- **Risk Level:** LOW
- **Mitigation:**
  - Short TTLs
  - No sensitive data in cache
  - Regular key eviction

### 3. MinIO/S3 (File Storage)

**Environment:** Development (MinIO)
- **Status:** ✅ **Encrypted**
- **Encryption:** SSE-S3 (Server-Side Encryption)
- **Algorithm:** AES-256
- **Key Management:** MinIO KMS (environment variable)
- **Configuration:**
  ```bash
  mc encrypt set sse-s3 local/serelo-sources
  mc encrypt set sse-s3 local/serelo-images
  ```

**Environment:** Production (AWS S3)
- **Status:** ✅ **Encrypted**
- **Encryption:** SSE-S3 or SSE-KMS
- **Algorithm:** AES-256
- **Key Management:** AWS KMS
- **Bucket Policy:** Enforces encryption on all uploads
- **Verification:**
  ```bash
  aws s3api get-bucket-encryption --bucket serelo-sources-prod
  ```

## Key Management

### Development
- **MinIO Key:** Stored in `.env` (not committed to git)
- **Rotation:** Manual (every 6 months)

### Production
- **AWS KMS:** Managed by AWS
- **Rotation:** Automatic (every 90 days)
- **Access:** Limited to production IAM role

## Encryption in Transit (Reference)

All data in transit uses TLS 1.2+:
- API: HTTPS (Nginx with Let's Encrypt)
- MongoDB: TLS connection string
- Redis: TLS enabled in production
- S3: HTTPS only

## Compliance

**GDPR Art. 32:** ✅ "Appropriate technical measures including encryption"
**POPIA Section 19:** ✅ "Reasonable technical measures to secure data"

## Key Rotation Schedule

| Component | Frequency | Method | Last Rotated |
|-----------|-----------|--------|--------------|
| MongoDB (Atlas) | 90 days | Automatic (AWS KMS) | 2025-09-15 |
| MinIO Dev | 180 days | Manual | 2025-06-01 |
| S3 Production | 90 days | Automatic (AWS KMS) | 2025-09-20 |

## Incident Response

If encryption key is compromised:
1. Rotate key immediately (AWS KMS or MinIO)
2. Re-encrypt all data with new key
3. Audit access logs for unauthorized access
4. Notify affected users if data breach confirmed

## Testing

Verify encryption is working:

```bash
# Test MinIO encryption
./scripts/test_encryption.sh

# Test S3 encryption
aws s3api head-object \
  --bucket serelo-sources-prod \
  --key test-file.pdf \
  | jq '.ServerSideEncryption'
# Expected: "AES256" or "aws:kms"
```

## References

- [MongoDB Atlas Encryption](https://docs.atlas.mongodb.com/security-aws-kms/)
- [AWS S3 Encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryption.html)
- [MinIO Encryption](https://min.io/docs/minio/linux/operations/server-side-encryption.html)
```

### Phase 6: Verification Script

**File:** `scripts/test_encryption.sh`

```bash
#!/bin/bash

echo "=== Testing Encryption at Rest ==="

# Test MinIO encryption
echo -e "\n1. Testing MinIO encryption..."
echo "test content" > /tmp/test_encryption.txt

mc cp /tmp/test_encryption.txt local/serelo-sources/test_file.txt
mc stat local/serelo-sources/test_file.txt | grep -i encrypt

if [ $? -eq 0 ]; then
  echo "  ✅ MinIO encryption verified"
else
  echo "  ❌ MinIO encryption FAILED"
fi

# Cleanup
mc rm local/serelo-sources/test_file.txt
rm /tmp/test_encryption.txt

# Test S3 encryption (production)
if [ "$ENV" = "production" ]; then
  echo -e "\n2. Testing S3 encryption..."
  echo "test" > /tmp/test.txt
  aws s3 cp /tmp/test.txt s3://serelo-sources-prod/test_encryption.txt

  aws s3api head-object \
    --bucket serelo-sources-prod \
    --key test_encryption.txt \
    | jq '.ServerSideEncryption'

  aws s3 rm s3://serelo-sources-prod/test_encryption.txt
  rm /tmp/test.txt
fi

echo -e "\n=== Encryption Test Complete ==="
```

## Testing

### Manual Verification

1. **Upload file to MinIO:** Verify encrypted in storage
2. **Check MongoDB Atlas:** Verify encryption enabled in console
3. **Run audit script:** Confirm all checks pass

### Validation Checklist

- [ ] MongoDB Atlas encryption enabled
- [ ] MinIO SSE-S3 encryption enabled
- [ ] S3 bucket encryption configured
- [ ] Documentation complete
- [ ] Verification script works
- [ ] Key rotation schedule documented

## Rollout

**Day 1:** Audit current state (2 hours)
**Day 2:** Enable MinIO encryption (4 hours)
**Day 2:** Verify MongoDB Atlas (2 hours)
**Day 3:** Document everything (8 hours)

## Success Criteria

- ✅ All production data encrypted at rest
- ✅ Encryption verified with test uploads
- ✅ Documentation complete
- ✅ Key rotation procedures defined
- ✅ Compliance requirements met

## Dependencies

- MongoDB Atlas account (production)
- AWS KMS (for S3 encryption)
- MinIO client (`mc`)

## Future Enhancements

1. Client-side encryption (encrypt before upload)
2. Field-level encryption (MongoDB CSFLE)
3. Homomorphic encryption (query encrypted data)
4. Hardware Security Module (HSM) integration
