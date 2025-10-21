# Implementation Plan: Backup & Disaster Recovery Documentation

**Gap ID:** GAP-D02
**Priority:** HIGH (Operational Resilience)
**Category:** Documentation & Operations
**Estimated Effort:** 2 weeks (1 week implementation + 1 week testing)
**Dependencies:** GAP-O05 (Database migrations for schema consistency)

---

## Overview

**Problem:** No documented backup strategy or disaster recovery (DR) procedures. In case of:
- Data center outage
- Database corruption
- Accidental data deletion
- Ransomware attack
- Natural disaster

...there's no tested recovery process. Data loss could be catastrophic.

**Risk Level:** HIGH
- **Data Loss Risk:** User content, subscriptions, payment history permanently lost
- **Downtime Risk:** No defined Recovery Time Objective (RTO) or Recovery Point Objective (RPO)
- **Compliance Risk:** GDPR Art. 32 requires backup/recovery capabilities
- **Business Continuity:** Cannot recover from disasters
- **Legal Liability:** Data loss could violate user agreements

**Current State:**
- No automated backups configured
- No backup retention policy
- No tested restore procedures
- No DR runbooks
- No off-site backup storage
- No monitoring of backup health

---

## Backup & DR Requirements

### Recovery Objectives

| Metric | Target | Current | Priority |
|--------|--------|---------|----------|
| **RPO** (Data Loss) | < 1 hour | Unknown | CRITICAL |
| **RTO** (Downtime) | < 4 hours | Unknown | HIGH |
| **Backup Frequency** | Every 6 hours | None | CRITICAL |
| **Retention** | 30 days | None | HIGH |
| **Test Frequency** | Monthly | Never | HIGH |

### Compliance Requirements

**GDPR Article 32 (Security of Processing):**
> "...ability to restore the availability and access to personal data in a timely manner in the event of a physical or technical incident."

**POPIA Section 19 (Security Measures):**
> "...have due regard to...the ability to restore the availability of and access to personal information in a timely manner in the event of a physical or technical incident."

---

## Implementation Plan

### Phase 1: MongoDB Backup Strategy (Week 1, Days 1-2)

**Step 1.1: Automated MongoDB Backups**

Create: `scripts/backup_mongodb.sh`

```bash
#!/bin/bash
#
# MongoDB backup script with compression and encryption.
#
# Usage: ./backup_mongodb.sh
#
# Environment variables required:
# - MONGODB_URL: MongoDB connection string
# - BACKUP_S3_BUCKET: S3 bucket for backups
# - BACKUP_ENCRYPTION_KEY: Encryption key for backups

set -e

# Configuration
BACKUP_DIR="/var/backups/mongodb"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="serelo_backup_${TIMESTAMP}"
RETENTION_DAYS=30

# Ensure backup directory exists
mkdir -p "${BACKUP_DIR}"

echo "Starting MongoDB backup: ${BACKUP_NAME}"
echo "Timestamp: $(date)"

# Step 1: Create backup using mongodump
echo "Running mongodump..."
mongodump \
    --uri="${MONGODB_URL}" \
    --out="${BACKUP_DIR}/${BACKUP_NAME}" \
    --gzip \
    --numParallelCollections=4

if [ $? -ne 0 ]; then
    echo "ERROR: mongodump failed"
    exit 1
fi

echo "Backup created: ${BACKUP_DIR}/${BACKUP_NAME}"

# Step 2: Calculate backup size
BACKUP_SIZE=$(du -sh "${BACKUP_DIR}/${BACKUP_NAME}" | cut -f1)
echo "Backup size: ${BACKUP_SIZE}"

# Step 3: Create compressed archive
echo "Creating compressed archive..."
cd "${BACKUP_DIR}"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}/"

if [ $? -ne 0 ]; then
    echo "ERROR: Compression failed"
    exit 1
fi

# Step 4: Encrypt backup
echo "Encrypting backup..."
openssl enc -aes-256-cbc \
    -salt \
    -in "${BACKUP_NAME}.tar.gz" \
    -out "${BACKUP_NAME}.tar.gz.enc" \
    -pass pass:"${BACKUP_ENCRYPTION_KEY}"

if [ $? -ne 0 ]; then
    echo "ERROR: Encryption failed"
    exit 1
fi

# Step 5: Upload to S3 (off-site storage)
echo "Uploading to S3..."
aws s3 cp \
    "${BACKUP_NAME}.tar.gz.enc" \
    "s3://${BACKUP_S3_BUCKET}/mongodb/${BACKUP_NAME}.tar.gz.enc" \
    --storage-class STANDARD_IA

if [ $? -ne 0 ]; then
    echo "ERROR: S3 upload failed"
    exit 1
fi

echo "Backup uploaded to S3: s3://${BACKUP_S3_BUCKET}/mongodb/${BACKUP_NAME}.tar.gz.enc"

# Step 6: Verify backup integrity
echo "Verifying backup integrity..."
S3_MD5=$(aws s3api head-object \
    --bucket "${BACKUP_S3_BUCKET}" \
    --key "mongodb/${BACKUP_NAME}.tar.gz.enc" \
    --query 'ETag' \
    --output text | tr -d '"')

LOCAL_MD5=$(md5sum "${BACKUP_NAME}.tar.gz.enc" | cut -d' ' -f1)

if [ "${S3_MD5}" != "${LOCAL_MD5}" ]; then
    echo "ERROR: Backup integrity check failed"
    exit 1
fi

echo "Backup integrity verified"

# Step 7: Cleanup old local backups
echo "Cleaning up old local backups (retention: ${RETENTION_DAYS} days)..."
find "${BACKUP_DIR}" -name "serelo_backup_*.tar.gz*" -mtime +${RETENTION_DAYS} -delete

# Step 8: Cleanup old S3 backups
echo "S3 lifecycle policy handles S3 retention"

# Step 9: Log backup metadata
BACKUP_METADATA=$(cat <<EOF
{
  "timestamp": "${TIMESTAMP}",
  "backup_name": "${BACKUP_NAME}",
  "size": "${BACKUP_SIZE}",
  "location": "s3://${BACKUP_S3_BUCKET}/mongodb/${BACKUP_NAME}.tar.gz.enc",
  "status": "success",
  "md5": "${LOCAL_MD5}"
}
EOF
)

echo "${BACKUP_METADATA}" > "${BACKUP_DIR}/${BACKUP_NAME}_metadata.json"
aws s3 cp \
    "${BACKUP_DIR}/${BACKUP_NAME}_metadata.json" \
    "s3://${BACKUP_S3_BUCKET}/mongodb/metadata/${BACKUP_NAME}_metadata.json"

echo "Backup metadata saved"
echo "Backup completed successfully at $(date)"

# Cleanup unencrypted files
rm -rf "${BACKUP_DIR}/${BACKUP_NAME}"
rm -f "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz"

echo "Local cleanup complete"
```

**Step 1.2: Configure Backup Schedule**

Create: `kubernetes/cronjob-mongodb-backup.yaml` (or add to crontab)

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: mongodb-backup
  namespace: serelo-prod
spec:
  # Run every 6 hours: 00:00, 06:00, 12:00, 18:00 UTC
  schedule: "0 */6 * * *"
  concurrencyPolicy: Forbid  # Don't run if previous backup still running
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 3
  jobTemplate:
    spec:
      backoffLimit: 2  # Retry twice on failure
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: mongodb-backup
            image: serelo-backup-tools:latest
            imagePullPolicy: Always
            command:
            - /bin/bash
            - /scripts/backup_mongodb.sh
            env:
            - name: MONGODB_URL
              valueFrom:
                secretKeyRef:
                  name: serelo-secrets
                  key: mongodb-url
            - name: BACKUP_S3_BUCKET
              valueFrom:
                secretKeyRef:
                  name: serelo-secrets
                  key: backup-s3-bucket
            - name: BACKUP_ENCRYPTION_KEY
              valueFrom:
                secretKeyRef:
                  name: serelo-secrets
                  key: backup-encryption-key
            - name: AWS_ACCESS_KEY_ID
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: access-key-id
            - name: AWS_SECRET_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: secret-access-key
            volumeMounts:
            - name: backup-scripts
              mountPath: /scripts
            - name: backup-storage
              mountPath: /var/backups
          volumes:
          - name: backup-scripts
            configMap:
              name: backup-scripts
              defaultMode: 0755
          - name: backup-storage
            persistentVolumeClaim:
              claimName: backup-storage-pvc
```

**For Docker Compose (Development):**

Add to `docker-compose.prod.yml`:

```yaml
services:
  backup-cron:
    image: mongo:7.0
    container_name: serelo-backup-cron
    restart: unless-stopped
    environment:
      - MONGODB_URL=${MONGODB_URL}
      - BACKUP_S3_BUCKET=${BACKUP_S3_BUCKET}
      - BACKUP_ENCRYPTION_KEY=${BACKUP_ENCRYPTION_KEY}
    volumes:
      - ./scripts:/scripts
      - backup-data:/var/backups
    command: >
      sh -c "apt-get update &&
             apt-get install -y awscli cron &&
             echo '0 */6 * * * /scripts/backup_mongodb.sh >> /var/log/backup.log 2>&1' | crontab - &&
             cron -f"
    networks:
      - serelo-network

volumes:
  backup-data:
    driver: local
```

---

### Phase 2: Redis & MinIO Backups (Week 1, Days 3-4)

**Step 2.1: Redis Backup Script**

Create: `scripts/backup_redis.sh`

```bash
#!/bin/bash
#
# Redis backup script with RDB snapshot upload.

set -e

BACKUP_DIR="/var/backups/redis"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="redis_backup_${TIMESTAMP}.rdb"

mkdir -p "${BACKUP_DIR}"

echo "Starting Redis backup: ${BACKUP_NAME}"

# Trigger Redis BGSAVE
echo "Triggering Redis BGSAVE..."
redis-cli -h "${REDIS_HOST}" -a "${REDIS_PASSWORD}" BGSAVE

# Wait for BGSAVE to complete
while [ "$(redis-cli -h "${REDIS_HOST}" -a "${REDIS_PASSWORD}" LASTSAVE)" -eq "$(redis-cli -h "${REDIS_HOST}" -a "${REDIS_PASSWORD}" LASTSAVE)" ]; do
    sleep 2
done

echo "BGSAVE completed"

# Copy RDB file
cp /var/lib/redis/dump.rdb "${BACKUP_DIR}/${BACKUP_NAME}"

# Compress and encrypt
gzip "${BACKUP_DIR}/${BACKUP_NAME}"
openssl enc -aes-256-cbc \
    -salt \
    -in "${BACKUP_DIR}/${BACKUP_NAME}.gz" \
    -out "${BACKUP_DIR}/${BACKUP_NAME}.gz.enc" \
    -pass pass:"${BACKUP_ENCRYPTION_KEY}"

# Upload to S3
aws s3 cp \
    "${BACKUP_DIR}/${BACKUP_NAME}.gz.enc" \
    "s3://${BACKUP_S3_BUCKET}/redis/${BACKUP_NAME}.gz.enc"

echo "Redis backup completed"

# Cleanup old backups
find "${BACKUP_DIR}" -name "redis_backup_*.rdb*" -mtime +7 -delete
```

**Step 2.2: MinIO Backup (S3 to S3 Replication)**

Create: `scripts/backup_minio.sh`

```bash
#!/bin/bash
#
# MinIO backup using mc mirror for incremental sync.

set -e

echo "Starting MinIO backup..."

# Configure mc aliases
mc alias set source "${MINIO_ENDPOINT}" "${MINIO_ACCESS_KEY}" "${MINIO_SECRET_KEY}"
mc alias set backup "${BACKUP_S3_ENDPOINT}" "${AWS_ACCESS_KEY_ID}" "${AWS_SECRET_ACCESS_KEY}"

# Mirror buckets to backup S3
mc mirror --overwrite source/serelo-uploads backup/${BACKUP_S3_BUCKET}/minio/serelo-uploads/

echo "MinIO backup completed"
```

---

### Phase 3: Restore Procedures (Week 1, Days 5-7)

**Step 3.1: MongoDB Restore Script**

Create: `scripts/restore_mongodb.sh`

```bash
#!/bin/bash
#
# MongoDB restore script.
#
# Usage: ./restore_mongodb.sh <backup_name>
# Example: ./restore_mongodb.sh serelo_backup_20251021_120000

set -e

if [ $# -ne 1 ]; then
    echo "Usage: $0 <backup_name>"
    exit 1
fi

BACKUP_NAME=$1
RESTORE_DIR="/var/backups/mongodb/restore"

mkdir -p "${RESTORE_DIR}"

echo "=========================================="
echo "MONGODB RESTORE"
echo "=========================================="
echo "Backup: ${BACKUP_NAME}"
echo "Target: ${MONGODB_URL}"
echo ""
read -p "This will OVERWRITE the current database. Continue? (yes/no): " CONFIRM

if [ "${CONFIRM}" != "yes" ]; then
    echo "Restore cancelled"
    exit 0
fi

# Step 1: Download backup from S3
echo "Downloading backup from S3..."
aws s3 cp \
    "s3://${BACKUP_S3_BUCKET}/mongodb/${BACKUP_NAME}.tar.gz.enc" \
    "${RESTORE_DIR}/${BACKUP_NAME}.tar.gz.enc"

# Step 2: Decrypt backup
echo "Decrypting backup..."
openssl enc -aes-256-cbc -d \
    -in "${RESTORE_DIR}/${BACKUP_NAME}.tar.gz.enc" \
    -out "${RESTORE_DIR}/${BACKUP_NAME}.tar.gz" \
    -pass pass:"${BACKUP_ENCRYPTION_KEY}"

# Step 3: Extract archive
echo "Extracting archive..."
cd "${RESTORE_DIR}"
tar -xzf "${BACKUP_NAME}.tar.gz"

# Step 4: Create pre-restore backup
echo "Creating pre-restore backup..."
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
mongodump \
    --uri="${MONGODB_URL}" \
    --out="${RESTORE_DIR}/pre_restore_${TIMESTAMP}" \
    --gzip

echo "Pre-restore backup saved to: ${RESTORE_DIR}/pre_restore_${TIMESTAMP}"

# Step 5: Restore database
echo "Restoring database..."
mongorestore \
    --uri="${MONGODB_URL}" \
    --dir="${RESTORE_DIR}/${BACKUP_NAME}" \
    --gzip \
    --drop \
    --numParallelCollections=4

if [ $? -ne 0 ]; then
    echo "ERROR: Restore failed"
    echo "Pre-restore backup available at: ${RESTORE_DIR}/pre_restore_${TIMESTAMP}"
    exit 1
fi

echo "Restore completed successfully"

# Step 6: Verify restore
echo "Verifying restore..."
mongo "${MONGODB_URL}" --eval "db.adminCommand({dbStats: 1})"

echo "Restore verification complete"
echo ""
echo "=========================================="
echo "RESTORE SUCCESSFUL"
echo "=========================================="
```

**Step 3.2: Point-in-Time Recovery (PITR)**

For production, consider MongoDB Atlas or MongoDB Enterprise with PITR:

```bash
# MongoDB Atlas PITR (via Atlas UI or API)
# Can restore to any point in time within retention window

# Example: Restore to 2 hours ago
RESTORE_TIMESTAMP=$(date -u -d '2 hours ago' +%Y-%m-%dT%H:%M:%SZ)

curl -X POST \
    -u "${ATLAS_PUBLIC_KEY}:${ATLAS_PRIVATE_KEY}" \
    "https://cloud.mongodb.com/api/atlas/v1.0/groups/${PROJECT_ID}/clusters/${CLUSTER_NAME}/backup/restoreJobs" \
    -d '{
        "deliveryType": "automated",
        "targetClusterName": "serelo-restore",
        "targetGroupId": "'${PROJECT_ID}'",
        "pointInTimeUTCSeconds": "'${RESTORE_TIMESTAMP}'"
    }'
```

---

### Phase 4: Disaster Recovery Runbooks (Week 2, Days 1-3)

**Step 4.1: Create DR Runbook**

Create: `docs/DR_RUNBOOK.md`

```markdown
# Disaster Recovery Runbook

## Emergency Contacts

| Role | Name | Phone | Email |
|------|------|-------|-------|
| On-Call Engineer | [TBD] | [PHONE] | [EMAIL] |
| Database Admin | [TBD] | [PHONE] | [EMAIL] |
| Infrastructure Lead | [TBD] | [PHONE] | [EMAIL] |
| CTO | [TBD] | [PHONE] | [EMAIL] |

## DR Scenarios

### Scenario 1: Complete Data Center Outage

**Detection:**
- All health checks failing
- No response from production domain
- AWS status page shows regional issues

**Recovery Steps:**

1. **Assessment (5 minutes)**
   ```bash
   # Check AWS status
   curl https://status.aws.amazon.com/

   # Check services
   ping serelo.com
   curl https://app.serelo.artemisinnovations.co.za//health/live
   ```

2. **Activate DR Site (30 minutes)**
   ```bash
   # Switch to DR region
   aws route53 change-resource-record-sets \
       --hosted-zone-id ${HOSTED_ZONE_ID} \
       --change-batch file://failover-to-dr.json

   # Scale up DR cluster
   kubectl scale deployment serelo-api --replicas=3 -n serelo-dr
   ```

3. **Verify DR Site (10 minutes)**
   ```bash
   # Check health
   curl https://dr.serelo.com/health/ready

   # Check database connectivity
   mongo ${DR_MONGODB_URL} --eval "db.adminCommand({ping: 1})"
   ```

4. **Communication (Ongoing)**
   - Update status page: https://status.serelo.com
   - Tweet: "@serelo is experiencing technical difficulties. We're working on a fix. Updates: status.serelo.com"
   - Email affected users (if extended outage)

5. **Monitor Recovery**
   - Check error rates in Grafana
   - Monitor user reports
   - Track RTO (target: < 4 hours)

### Scenario 2: Database Corruption

**Detection:**
- Application errors: "Database connection failed"
- MongoDB logs show corruption errors
- Data inconsistencies reported by users

**Recovery Steps:**

1. **Stop Writes (Immediate)**
   ```bash
   # Put API in maintenance mode
   kubectl set env deployment/serelo-api MAINTENANCE_MODE=true

   # Or use feature flag
   curl -X POST https://api.serelo.com/admin/feature-flags \
       -d '{"maintenance_mode": true}'
   ```

2. **Assess Damage (15 minutes)**
   ```bash
   # Check MongoDB logs
   kubectl logs deployment/mongodb -n serelo-prod | grep -i "corrupt"

   # Run repair (if safe)
   mongo --eval "db.repairDatabase()"
   ```

3. **Restore from Backup (1-2 hours)**
   ```bash
   # List available backups
   aws s3 ls s3://${BACKUP_S3_BUCKET}/mongodb/

   # Choose latest good backup
   ./scripts/restore_mongodb.sh serelo_backup_20251021_120000
   ```

4. **Verify Data Integrity (30 minutes)**
   ```bash
   # Run data validation
   python scripts/validate_data_integrity.py

   # Check user counts
   mongo --eval "db.users.count()"

   # Check post counts
   mongo --eval "db.posts.count()"
   ```

5. **Resume Operations (10 minutes)**
   ```bash
   # Exit maintenance mode
   kubectl set env deployment/serelo-api MAINTENANCE_MODE=false

   # Monitor for errors
   kubectl logs -f deployment/serelo-api
   ```

### Scenario 3: Ransomware Attack

**Detection:**
- Files encrypted with ransom note
- Unusual file modifications
- Suspicious database access patterns

**Response Steps:**

1. **Isolate Immediately (5 minutes)**
   ```bash
   # Disconnect from internet
   aws ec2 modify-instance-attribute \
       --instance-id ${INSTANCE_ID} \
       --no-source-dest-check

   # Revoke all access keys
   aws iam update-access-key --access-key-id ${KEY_ID} --status Inactive

   # Change all passwords
   ```

2. **Preserve Evidence**
   - Take snapshots of affected systems
   - Save logs to secure location
   - Document timeline

3. **Notify Authorities**
   - Contact law enforcement
   - Notify cyber insurance
   - Prepare breach notification (if personal data affected)

4. **Recover from Clean Backup**
   - Use backup from before attack (check metadata timestamps)
   - Rebuild infrastructure from scratch
   - Don't restore from potentially compromised backups

5. **Post-Incident**
   - Forensic analysis
   - Security audit
   - Update security measures

## Recovery Time Objectives

| Scenario | RTO | RPO | Priority |
|----------|-----|-----|----------|
| Data center outage | 4 hours | 1 hour | P0 |
| Database corruption | 2 hours | 6 hours | P0 |
| Ransomware | 24 hours | 6 hours | P0 |
| Accidental deletion | 1 hour | 6 hours | P1 |

## Testing Schedule

- **Monthly:** Restore test (dev environment)
- **Quarterly:** Full DR drill (with failover)
- **Annually:** Tabletop exercise (all stakeholders)
```

---

### Phase 5: Backup Monitoring (Week 2, Days 4-5)

**Step 5.1: Backup Health Monitoring**

Create: `backend/app/monitoring/backup_health.py`

```python
"""
Backup health monitoring.

Checks:
- Backup frequency (should run every 6 hours)
- Backup size (should be consistent)
- S3 storage availability
- Last successful backup time
"""
import boto3
from datetime import datetime, timedelta
from prometheus_client import Gauge, Counter
import logging

logger = logging.getLogger(__name__)

# Metrics
backup_age_hours = Gauge(
    'serelo_backup_age_hours',
    'Hours since last successful backup',
    ['backup_type']
)

backup_size_bytes = Gauge(
    'serelo_backup_size_bytes',
    'Size of last backup in bytes',
    ['backup_type']
)

backup_failures = Counter(
    'serelo_backup_failures_total',
    'Number of backup failures',
    ['backup_type', 'reason']
)


class BackupHealthMonitor:
    """Monitor backup health and alert on issues."""

    def __init__(self, s3_bucket: str):
        self.s3_client = boto3.client('s3')
        self.s3_bucket = s3_bucket

    def check_mongodb_backup_health(self) -> bool:
        """
        Check MongoDB backup health.

        Returns True if healthy, False if issues detected.
        """
        try:
            # List recent backups
            response = self.s3_client.list_objects_v2(
                Bucket=self.s3_bucket,
                Prefix='mongodb/',
                MaxKeys=10
            )

            if 'Contents' not in response or len(response['Contents']) == 0:
                logger.error("No MongoDB backups found in S3")
                backup_failures.labels(backup_type='mongodb', reason='no_backups').inc()
                return False

            # Get latest backup
            latest_backup = max(response['Contents'], key=lambda x: x['LastModified'])

            # Check age
            backup_age = datetime.now(latest_backup['LastModified'].tzinfo) - latest_backup['LastModified']
            backup_age_hours.labels(backup_type='mongodb').set(backup_age.total_seconds() / 3600)

            if backup_age > timedelta(hours=7):  # Expected every 6 hours
                logger.warning(f"MongoDB backup is old: {backup_age}")
                backup_failures.labels(backup_type='mongodb', reason='stale_backup').inc()
                return False

            # Check size
            backup_size = latest_backup['Size']
            backup_size_bytes.labels(backup_type='mongodb').set(backup_size)

            if backup_size < 1_000_000:  # Less than 1MB is suspicious
                logger.warning(f"MongoDB backup is too small: {backup_size} bytes")
                backup_failures.labels(backup_type='mongodb', reason='small_backup').inc()
                return False

            logger.info(f"MongoDB backup healthy: age={backup_age}, size={backup_size}")
            return True

        except Exception as e:
            logger.error(f"Backup health check failed: {e}")
            backup_failures.labels(backup_type='mongodb', reason='check_failed').inc()
            return False
```

**Step 5.2: Prometheus Alert Rules**

Create: `monitoring/alerts/backup.yml`

```yaml
groups:
- name: backup_alerts
  interval: 5m
  rules:

  # Alert if backup is old
  - alert: BackupStale
    expr: serelo_backup_age_hours{backup_type="mongodb"} > 7
    for: 15m
    labels:
      severity: critical
      team: infrastructure
    annotations:
      summary: "MongoDB backup is stale"
      description: "Last backup was {{ $value }} hours ago (expected every 6 hours)"
      runbook: "https://docs.serelo.com/runbooks/backup-failure"

  # Alert if backup size drops significantly
  - alert: BackupSizeDropped
    expr: |
      (
        serelo_backup_size_bytes{backup_type="mongodb"}
        /
        serelo_backup_size_bytes{backup_type="mongodb"} offset 1d
      ) < 0.5
    for: 5m
    labels:
      severity: warning
      team: infrastructure
    annotations:
      summary: "Backup size dropped significantly"
      description: "Current backup is {{ $value | humanizePercentage }} of previous size"

  # Alert on backup failures
  - alert: BackupFailures
    expr: rate(serelo_backup_failures_total[1h]) > 0
    for: 5m
    labels:
      severity: critical
      team: infrastructure
    annotations:
      summary: "Backup failures detected"
      description: "{{ $value }} backup failures in the last hour"
```

---

### Phase 6: DR Testing (Week 2, Days 6-7)

**Step 6.1: Automated Restore Tests**

Create: `scripts/test_restore.sh`

```bash
#!/bin/bash
#
# Automated restore test (runs in test environment).
#
# This script:
# 1. Restores latest backup to test database
# 2. Runs data validation
# 3. Reports results

set -e

echo "Starting automated restore test..."

# Use test environment
export MONGODB_URL="${TEST_MONGODB_URL}"

# Get latest backup
LATEST_BACKUP=$(aws s3 ls s3://${BACKUP_S3_BUCKET}/mongodb/ | sort | tail -n 1 | awk '{print $4}')
BACKUP_NAME=$(echo ${LATEST_BACKUP} | sed 's/.tar.gz.enc//')

echo "Testing restore of: ${BACKUP_NAME}"

# Restore to test database
./scripts/restore_mongodb.sh ${BACKUP_NAME}

# Run validation
python scripts/validate_data_integrity.py

# Check counts
USERS=$(mongo ${TEST_MONGODB_URL} --quiet --eval "db.users.count()")
POSTS=$(mongo ${TEST_MONGODB_URL} --quiet --eval "db.posts.count()")

echo "Restore test results:"
echo "  Users: ${USERS}"
echo "  Posts: ${POSTS}"

if [ ${USERS} -lt 100 ]; then
    echo "ERROR: User count too low"
    exit 1
fi

echo "Restore test PASSED"
```

**Run monthly via cron:**

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: restore-test
spec:
  schedule: "0 2 1 * *"  # 2 AM on 1st of every month
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: restore-test
            image: serelo-backup-tools:latest
            command: ["/scripts/test_restore.sh"]
```

---

## Documentation

Create: `docs/BACKUP_RESTORE_GUIDE.md`

```markdown
# Backup & Restore Guide

## Backup Schedule

| Resource | Frequency | Retention | Storage |
|----------|-----------|-----------|---------|
| MongoDB | Every 6 hours | 30 days | S3 Standard-IA |
| Redis | Daily | 7 days | S3 Standard-IA |
| MinIO | Daily (incremental) | 30 days | S3 Glacier |
| Application Logs | Real-time | 90 days | CloudWatch |

## Quick Restore

### Emergency Restore (MongoDB)

```bash
# 1. List available backups
aws s3 ls s3://serelo-backups/mongodb/

# 2. Choose backup (format: serelo_backup_YYYYMMDD_HHMMSS)
export BACKUP_NAME="serelo_backup_20251021_120000"

# 3. Run restore
./scripts/restore_mongodb.sh ${BACKUP_NAME}

# 4. Verify
mongo ${MONGODB_URL} --eval "db.users.count()"
```

### Testing Restores

```bash
# Test restore (non-destructive, uses test DB)
./scripts/test_restore.sh
```

## Backup Verification

Check backup health:
- Grafana dashboard: "Backup Health"
- Metrics: `serelo_backup_age_hours`, `serelo_backup_size_bytes`
- Alerts: PagerDuty if backups fail

## Recovery Objectives

- **RPO:** < 1 hour (max data loss)
- **RTO:** < 4 hours (max downtime)

## Monthly DR Drill Checklist

- [ ] Restore latest backup to test environment
- [ ] Run data validation scripts
- [ ] Check application functionality
- [ ] Measure restore time (target: < 2 hours)
- [ ] Document any issues
- [ ] Update runbook if needed
```

---

## Verification Checklist

- [ ] MongoDB backup script created
- [ ] Redis backup script created
- [ ] MinIO backup script created
- [ ] Backup encryption configured
- [ ] S3 bucket with versioning enabled
- [ ] Backup schedule configured (every 6 hours)
- [ ] Restore scripts created and tested
- [ ] DR runbook documented
- [ ] Emergency contact list updated
- [ ] Backup monitoring implemented
- [ ] Prometheus alerts configured
- [ ] Monthly restore test automated
- [ ] Tested full restore in test environment
- [ ] Tested DR failover
- [ ] Team trained on DR procedures
- [ ] Documentation complete

---

## Success Criteria

1. ✅ Automated backups running every 6 hours
2. ✅ Backups encrypted at rest
3. ✅ Backups stored off-site (different region)
4. ✅ 30-day retention policy enforced
5. ✅ Restore tested monthly (100% success rate)
6. ✅ RPO < 1 hour achieved
7. ✅ RTO < 4 hours tested
8. ✅ DR runbook documented
9. ✅ Monitoring and alerting active
10. ✅ Team trained on procedures

**Estimated Total Time:** 2 weeks (1 DevOps engineer)

---

## Related Gaps

- **GAP-O05:** Database migrations (schema consistency for restores)
- **GAP-O01:** Monitoring (backup health metrics)
- **GAP-D01:** Incident response (DR is part of incident response)
- **GAP-C03:** Data breach notification (backups help with recovery)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
