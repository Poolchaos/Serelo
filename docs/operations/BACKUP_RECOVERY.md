# Backup and Disaster Recovery Procedures

**Product:** Serelo Content Generation Platform
**Last Updated:** 2025-11-08
**Owner:** Operations Team

---

## 📋 Overview

This document outlines backup procedures, disaster recovery processes, and RTO/RPO targets for Serelo production infrastructure.

---

## 🎯 Recovery Objectives

| Component | RTO (Recovery Time Objective) | RPO (Recovery Point Objective) | Priority |
|-----------|-------------------------------|--------------------------------|----------|
| MongoDB Database | 2 hours | 15 minutes | CRITICAL |
| MinIO/S3 Storage | 4 hours | 1 hour | HIGH |
| Redis Cache | 30 minutes | N/A (ephemeral) | MEDIUM |
| Application State | 15 minutes | N/A (stateless) | LOW |

**Definitions:**
- **RTO:** Maximum acceptable downtime
- **RPO:** Maximum acceptable data loss (time between backups)

---

## 🗄️ MongoDB Database Backups

### Backup Strategy

**Method:** Automated `mongodump` with compression and encryption

**Schedule:**
- **Full Backups:** Daily at 02:00 UTC
- **Incremental Backups:** Every 6 hours (08:00, 14:00, 20:00 UTC)
- **Point-in-Time Recovery:** Enabled via replica set oplog

**Retention Policy:**
- Daily backups: 30 days
- Weekly backups (Sunday): 90 days
- Monthly backups (1st of month): 1 year

### Backup Procedure

```bash
#!/bin/bash
# Location: /opt/serelo/scripts/backup-mongodb.sh

set -e

BACKUP_DIR="/backups/mongodb"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="serelo_db_${TIMESTAMP}"
ENCRYPTION_KEY_FILE="/secrets/backup-encryption.key"

# Create backup directory
mkdir -p "${BACKUP_DIR}/${BACKUP_NAME}"

# Perform mongodump
docker exec serelo-mongodb mongodump \
  --uri="mongodb://${MONGODB_USER}:${MONGODB_PASSWORD}@mongodb:27017/${MONGODB_DB}" \
  --out="/backup/${BACKUP_NAME}" \
  --gzip

# Encrypt backup
tar czf - "${BACKUP_DIR}/${BACKUP_NAME}" | \
  openssl enc -aes-256-cbc -salt -pbkdf2 \
  -pass file:${ENCRYPTION_KEY_FILE} \
  -out "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz.enc"

# Upload to offsite storage (S3)
aws s3 cp \
  "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz.enc" \
  "s3://serelo-backups/mongodb/${BACKUP_NAME}.tar.gz.enc" \
  --storage-class STANDARD_IA

# Verify backup integrity
aws s3api head-object \
  --bucket serelo-backups \
  --key "mongodb/${BACKUP_NAME}.tar.gz.enc" \
  || { echo "Backup verification failed!"; exit 1; }

# Clean up local backup (keep only last 7 days locally)
find "${BACKUP_DIR}" -name "serelo_db_*.tar.gz.enc" -mtime +7 -delete

echo "✅ MongoDB backup completed: ${BACKUP_NAME}"
```

### Restore Procedure

```bash
#!/bin/bash
# Location: /opt/serelo/scripts/restore-mongodb.sh

set -e

BACKUP_NAME=$1
BACKUP_DIR="/backups/mongodb"
ENCRYPTION_KEY_FILE="/secrets/backup-encryption.key"

if [ -z "$BACKUP_NAME" ]; then
  echo "Usage: $0 <backup_name>"
  echo "Example: $0 serelo_db_20251108_020000"
  exit 1
fi

# Download from S3
aws s3 cp \
  "s3://serelo-backups/mongodb/${BACKUP_NAME}.tar.gz.enc" \
  "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz.enc"

# Decrypt backup
openssl enc -aes-256-cbc -d -pbkdf2 \
  -pass file:${ENCRYPTION_KEY_FILE} \
  -in "${BACKUP_DIR}/${BACKUP_NAME}.tar.gz.enc" | \
  tar xzf - -C "${BACKUP_DIR}"

# Stop application to prevent writes during restore
docker stop serelo-api serelo-celery-worker serelo-celery-beat

# Perform restore
docker exec serelo-mongodb mongorestore \
  --uri="mongodb://${MONGODB_USER}:${MONGODB_PASSWORD}@mongodb:27017" \
  --drop \
  --gzip \
  "/backup/${BACKUP_NAME}"

# Restart application
docker start serelo-api serelo-celery-worker serelo-celery-beat

echo "✅ MongoDB restore completed from: ${BACKUP_NAME}"
```

### Verification

**Automated Checks:**
1. Backup file size must be > 10MB
2. S3 upload must succeed with valid ETag
3. Weekly restore tests to staging environment

**Manual Quarterly Validation:**
- Full restore to isolated environment
- Data integrity checks (record counts, sample queries)
- Application smoke tests against restored database

---

## 📦 MinIO/S3 Storage Backups

### Backup Strategy

**Method:** Cross-region replication + versioning

**Configuration:**
- **Versioning:** Enabled on `serelo-sources` bucket
- **Replication:** Real-time to secondary region
- **Lifecycle:** Delete old versions after 90 days

**Retention:**
- Current versions: Indefinite (user content)
- Previous versions: 90 days
- Deleted markers: 30 days

### Backup Procedure

```bash
#!/bin/bash
# Location: /opt/serelo/scripts/backup-minio.sh

set -e

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_BUCKET="serelo-sources"
BACKUP_TARGET="s3://serelo-backups-dr/minio/${TIMESTAMP}/"

# Sync bucket to disaster recovery location
aws s3 sync \
  "s3://${BACKUP_BUCKET}/" \
  "${BACKUP_TARGET}" \
  --storage-class GLACIER

# Generate inventory report
aws s3api list-objects-v2 \
  --bucket ${BACKUP_BUCKET} \
  --output json > "/backups/minio/inventory_${TIMESTAMP}.json"

echo "✅ MinIO backup completed to: ${BACKUP_TARGET}"
```

### Restore Procedure

```bash
#!/bin/bash
# Location: /opt/serelo/scripts/restore-minio.sh

set -e

BACKUP_TIMESTAMP=$1

if [ -z "$BACKUP_TIMESTAMP" ]; then
  echo "Usage: $0 <backup_timestamp>"
  echo "Example: $0 20251108_020000"
  exit 1
fi

SOURCE="s3://serelo-backups-dr/minio/${BACKUP_TIMESTAMP}/"
TARGET="s3://serelo-sources/"

# Request Glacier restore (if needed)
aws s3api restore-object \
  --bucket serelo-backups-dr \
  --key "minio/${BACKUP_TIMESTAMP}/" \
  --restore-request Days=1,GlacierJobParameters={Tier=Expedited}

# Wait for restore completion (check every 5 minutes)
echo "⏳ Waiting for Glacier restore..."
# ... (polling logic)

# Sync back to production bucket
aws s3 sync \
  "${SOURCE}" \
  "${TARGET}"

echo "✅ MinIO restore completed from: ${BACKUP_TIMESTAMP}"
```

---

## 🔴 Redis Cache Backups

### Backup Strategy

**Method:** RDB snapshots + AOF persistence

**Configuration:**
```redis
# redis.conf
save 900 1       # Save after 900 sec if at least 1 key changed
save 300 10      # Save after 300 sec if at least 10 keys changed
save 60 10000    # Save after 60 sec if at least 10000 keys changed

appendonly yes
appendfilename "appendonly.aof"
```

**Note:** Redis contains ephemeral data (sessions, rate limits, job queues). Loss is acceptable but snapshots prevent complete data loss.

### Backup Procedure

```bash
#!/bin/bash
# Location: /opt/serelo/scripts/backup-redis.sh

set -e

BACKUP_DIR="/backups/redis"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "${BACKUP_DIR}"

# Trigger Redis save
docker exec serelo-redis redis-cli BGSAVE

# Wait for save to complete
until docker exec serelo-redis redis-cli LASTSAVE | grep -q "$(date +%s)"; do
  sleep 5
done

# Copy RDB and AOF files
docker cp serelo-redis:/data/dump.rdb "${BACKUP_DIR}/dump_${TIMESTAMP}.rdb"
docker cp serelo-redis:/data/appendonly.aof "${BACKUP_DIR}/appendonly_${TIMESTAMP}.aof"

# Compress and upload
tar czf "${BACKUP_DIR}/redis_${TIMESTAMP}.tar.gz" \
  "${BACKUP_DIR}/dump_${TIMESTAMP}.rdb" \
  "${BACKUP_DIR}/appendonly_${TIMESTAMP}.aof"

aws s3 cp \
  "${BACKUP_DIR}/redis_${TIMESTAMP}.tar.gz" \
  "s3://serelo-backups/redis/redis_${TIMESTAMP}.tar.gz"

# Clean up local files (keep last 3 days)
find "${BACKUP_DIR}" -name "redis_*.tar.gz" -mtime +3 -delete

echo "✅ Redis backup completed"
```

---

## 🚨 Disaster Recovery Procedures

### Scenario 1: Complete Server Failure

**Detection:** Monitoring alerts + health check failures

**Recovery Steps:**

1. **Assess Damage** (5 minutes)
   ```bash
   # Check server accessibility
   ssh prod-server "docker ps"

   # Check service health
   curl https://api.serelo.com/health
   ```

2. **Provision New Server** (30 minutes)
   - Launch identical EC2/VPS instance
   - Configure security groups and networking
   - Install Docker and dependencies

3. **Restore Services** (60 minutes)
   ```bash
   # Pull latest images
   docker pull ghcr.io/poolchaos/serelo-api:latest
   docker pull ghcr.io/poolchaos/serelo-web:latest

   # Restore MongoDB (latest backup)
   /opt/serelo/scripts/restore-mongodb.sh serelo_db_$(date +%Y%m%d)_020000

   # Start services
   docker-compose -f docker-compose.prod.yml up -d

   # Verify health
   curl https://api.serelo.com/health
   ```

4. **Verify Data Integrity** (15 minutes)
   - Check user count matches pre-failure
   - Verify recent posts are accessible
   - Test generation flow end-to-end

5. **Update DNS** (5 minutes if needed)
   ```bash
   # Point DNS to new server IP
   aws route53 change-resource-record-sets --hosted-zone-id Z123 ...
   ```

**Total RTO:** ~2 hours
**RPO:** 15 minutes (last MongoDB backup)

---

### Scenario 2: Database Corruption

**Detection:** Application errors, data inconsistencies

**Recovery Steps:**

1. **Isolate Problem** (10 minutes)
   ```bash
   # Stop writes
   docker stop serelo-api serelo-celery-worker

   # Check database integrity
   docker exec serelo-mongodb mongo --eval "db.runCommand({validate:'users'})"
   ```

2. **Restore from Backup** (45 minutes)
   ```bash
   # Find latest valid backup
   aws s3 ls s3://serelo-backups/mongodb/ | grep serelo_db | tail -5

   # Restore
   /opt/serelo/scripts/restore-mongodb.sh serelo_db_YYYYMMDD_HHMMSS
   ```

3. **Verify Restoration** (15 minutes)
   - Run data integrity checks
   - Compare record counts
   - Test critical queries

4. **Resume Operations** (5 minutes)
   ```bash
   docker start serelo-api serelo-celery-worker
   ```

---

### Scenario 3: Accidental Data Deletion

**Detection:** User report or audit log alert

**Recovery Steps:**

1. **Assess Scope** (5 minutes)
   ```bash
   # Check MongoDB oplog for deletion events
   docker exec serelo-mongodb mongo serelo_db --eval \
     "db.oplog.rs.find({op:'d', ns:'serelo_db.posts'}).limit(10)"
   ```

2. **Point-in-Time Recovery** (30 minutes)
   ```bash
   # Restore to specific timestamp before deletion
   mongorestore --oplogReplay \
     --oplogLimit="1699459200:1" \
     --uri="mongodb://..." \
     /backup/serelo_db_YYYYMMDD_HHMMSS
   ```

3. **Selective Restore** (if PITR not available)
   - Restore to staging environment
   - Export specific documents
   - Import to production

---

## ⚙️ Automation Setup

### Cron Jobs (Production Server)

```cron
# /etc/cron.d/serelo-backups

# MongoDB full backup (daily at 02:00 UTC)
0 2 * * * root /opt/serelo/scripts/backup-mongodb.sh >> /var/log/serelo-backup.log 2>&1

# MongoDB incremental backups (every 6 hours)
0 8,14,20 * * * root /opt/serelo/scripts/backup-mongodb.sh --incremental >> /var/log/serelo-backup.log 2>&1

# MinIO backup (every 4 hours)
0 */4 * * * root /opt/serelo/scripts/backup-minio.sh >> /var/log/serelo-backup.log 2>&1

# Redis backup (every 2 hours)
0 */2 * * * root /opt/serelo/scripts/backup-redis.sh >> /var/log/serelo-backup.log 2>&1

# Backup verification (Sundays at 03:00 UTC)
0 3 * * 0 root /opt/serelo/scripts/verify-backups.sh >> /var/log/serelo-backup-verify.log 2>&1
```

### Monitoring Alerts

Configure alerts for:
- ❌ Backup job failure
- ❌ Backup size anomaly (too small)
- ❌ S3 upload failure
- ❌ Backup age > 24 hours
- ❌ Verification test failure

---

## ✅ Testing Schedule

| Test Type | Frequency | Last Performed | Next Due |
|-----------|-----------|----------------|----------|
| MongoDB Restore to Staging | Weekly | - | - |
| Full DR Simulation | Quarterly | - | - |
| Backup Integrity Check | Weekly | - | - |
| RTO/RPO Validation | Quarterly | - | - |

### Quarterly DR Drill Procedure

1. **Schedule maintenance window** (2 hours, low-traffic period)
2. **Take final pre-drill backup**
3. **Simulate failure:**
   - Stop all services
   - Corrupt test database
   - Delete Redis data
4. **Execute recovery procedures** (document actual time)
5. **Validate restored system:**
   - Run automated test suite
   - Manual verification of critical functions
   - Performance baseline comparison
6. **Document findings:**
   - Actual vs target RTO/RPO
   - Issues encountered
   - Process improvements

---

## 📞 Emergency Contacts

| Role | Name | Contact | Backup Contact |
|------|------|---------|----------------|
| Operations Lead | TBD | - | - |
| Database Admin | TBD | - | - |
| On-Call Engineer | TBD | - | - |
| AWS Support | - | Enterprise Support Portal | - |

---

## 📚 Related Documentation

- [Production Deployment Guide](./PRODUCTION_DEPLOYMENT.md)
- [Secret Rotation Procedures](./SECRET_ROTATION.md)
- [Incident Response Runbook](./INCIDENT_RESPONSE.md)
- [Monitoring and Alerting](./MONITORING.md)

---

## 🔄 Document Maintenance

**Review Frequency:** Quarterly or after any DR incident

**Update Triggers:**
- Infrastructure changes
- New backup technologies
- RTO/RPO requirement changes
- DR drill findings

**Approval Required:** Operations Lead + Senior Architect
