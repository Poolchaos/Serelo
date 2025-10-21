# Implementation Plan: Backup & Disaster Recovery

**Gap ID:** GAP-D02
**Priority:** CRITICAL (Operational blocker)
**Category:** Data & Storage
**Estimated Effort:** 1 week
**Dependencies:** None

---

## Overview

**Problem:** No backup strategy exists. Complete data loss risk in case of hardware failure, ransomware, or accidental deletion. This is a critical operational blocker for production deployment.

**Risk Level:** CRITICAL
- Total data loss risk (user accounts, posts, subscriptions)
- No recovery capability
- Ransomware vulnerability
- Regulatory non-compliance (data protection duty)
- Business continuity failure
- Reputational damage from data loss

**Current State:** No backups
- MongoDB: No backup strategy
- MinIO: No backup strategy
- Redis: Acceptable (cache only, no persistent data)
- PostgreSQL: Not used
- File uploads: Stored in MinIO only

---

## Backup Strategy

### Recovery Objectives

**RTO (Recovery Time Objective):** 4 hours
- Maximum acceptable downtime: 4 hours
- Critical services must be restored within 4 hours

**RPO (Recovery Point Objective):** 24 hours
- Maximum acceptable data loss: 24 hours
- Daily backups at minimum

### Data Classification

| Data Type | Criticality | RPO | RTO | Backup Frequency |
|-----------|-------------|-----|-----|------------------|
| User accounts | CRITICAL | 24h | 2h | Daily |
| Subscriptions | CRITICAL | 24h | 2h | Daily |
| Payment history | CRITICAL | 24h | 4h | Daily |
| Posts | HIGH | 24h | 4h | Daily |
| Projects | HIGH | 24h | 4h | Daily |
| Connected accounts | HIGH | 24h | 4h | Daily |
| Jobs | MEDIUM | 24h | 8h | Daily |
| Audit logs | MEDIUM | 7d | 8h | Weekly |
| Generated images | LOW | 7d | 24h | Weekly |

### Backup Locations

**3-2-1 Backup Strategy:**
- **3** copies of data
- **2** different storage media
- **1** copy offsite

**Implementation:**
1. **Primary:** Production MongoDB + MinIO
2. **Secondary (local):** Backup volume on same server
3. **Tertiary (offsite):** Cloud storage (AWS S3, Backblaze B2, or Azure Blob)

---

## Implementation Plan

### Phase 1: MongoDB Backup Automation (Day 1-2, 8 hours)

**Step 1.1: Create Backup Script**

Create: `backend/scripts/backup/mongodb_backup.py`

```python
"""
MongoDB Backup Script
Performs automated MongoDB dumps with compression and retention management.
"""
import os
import sys
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
import logging
import json

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MongoDBBackup:
    """MongoDB backup manager with compression and retention."""

    def __init__(
        self,
        mongodb_uri: str,
        backup_dir: str,
        retention_days: int = 30,
        compress: bool = True
    ):
        self.mongodb_uri = mongodb_uri
        self.backup_dir = Path(backup_dir)
        self.retention_days = retention_days
        self.compress = compress

        # Create backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def create_backup(self) -> dict:
        """
        Create MongoDB backup using mongodump.

        Returns:
            dict: Backup metadata (path, size, duration, etc.)
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        backup_name = f"mongodb_backup_{timestamp}"
        backup_path = self.backup_dir / backup_name

        logger.info(f"Starting MongoDB backup: {backup_name}")
        start_time = datetime.utcnow()

        try:
            # Build mongodump command
            cmd = [
                'mongodump',
                '--uri', self.mongodb_uri,
                '--out', str(backup_path)
            ]

            if self.compress:
                cmd.append('--gzip')

            # Execute mongodump
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            # Calculate backup size
            backup_size = self._get_directory_size(backup_path)

            # Create metadata file
            metadata = {
                'backup_name': backup_name,
                'timestamp': timestamp,
                'datetime': datetime.utcnow().isoformat(),
                'size_bytes': backup_size,
                'size_mb': round(backup_size / 1024 / 1024, 2),
                'compressed': self.compress,
                'duration_seconds': (datetime.utcnow() - start_time).total_seconds(),
                'collections': self._list_collections(backup_path)
            }

            metadata_path = backup_path / 'metadata.json'
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)

            logger.info(f"Backup completed: {metadata['size_mb']}MB in {metadata['duration_seconds']}s")

            return metadata

        except subprocess.CalledProcessError as e:
            logger.error(f"Backup failed: {e.stderr}")
            raise

    def restore_backup(self, backup_name: str, drop_existing: bool = False):
        """
        Restore MongoDB from backup.

        Args:
            backup_name: Name of backup to restore
            drop_existing: Whether to drop existing collections before restore
        """
        backup_path = self.backup_dir / backup_name

        if not backup_path.exists():
            raise FileNotFoundError(f"Backup not found: {backup_name}")

        logger.info(f"Restoring MongoDB from backup: {backup_name}")

        # Build mongorestore command
        cmd = [
            'mongorestore',
            '--uri', self.mongodb_uri,
            str(backup_path)
        ]

        if self.compress:
            cmd.append('--gzip')

        if drop_existing:
            cmd.append('--drop')
            logger.warning("Will drop existing collections before restore")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            logger.info("Restore completed successfully")

        except subprocess.CalledProcessError as e:
            logger.error(f"Restore failed: {e.stderr}")
            raise

    def cleanup_old_backups(self):
        """Remove backups older than retention period."""
        cutoff_date = datetime.utcnow() - timedelta(days=self.retention_days)
        deleted_count = 0
        freed_space = 0

        logger.info(f"Cleaning up backups older than {self.retention_days} days")

        for backup_dir in self.backup_dir.iterdir():
            if not backup_dir.is_dir():
                continue

            # Parse timestamp from directory name
            try:
                timestamp_str = backup_dir.name.split('_', 2)[-1]
                backup_date = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')

                if backup_date < cutoff_date:
                    # Calculate size before deletion
                    size = self._get_directory_size(backup_dir)

                    # Delete backup
                    import shutil
                    shutil.rmtree(backup_dir)

                    deleted_count += 1
                    freed_space += size
                    logger.info(f"Deleted old backup: {backup_dir.name}")

            except (ValueError, IndexError):
                logger.warning(f"Skipping invalid backup directory: {backup_dir.name}")

        logger.info(f"Cleanup complete: {deleted_count} backups deleted, {freed_space / 1024 / 1024:.2f}MB freed")

    def list_backups(self) -> list:
        """List all available backups with metadata."""
        backups = []

        for backup_dir in sorted(self.backup_dir.iterdir(), reverse=True):
            if not backup_dir.is_dir():
                continue

            metadata_path = backup_dir / 'metadata.json'
            if metadata_path.exists():
                with open(metadata_path) as f:
                    metadata = json.load(f)
                backups.append(metadata)
            else:
                # Create basic metadata for old backups
                backups.append({
                    'backup_name': backup_dir.name,
                    'size_mb': round(self._get_directory_size(backup_dir) / 1024 / 1024, 2)
                })

        return backups

    def _get_directory_size(self, path: Path) -> int:
        """Calculate total size of directory."""
        total = 0
        for entry in path.rglob('*'):
            if entry.is_file():
                total += entry.stat().st_size
        return total

    def _list_collections(self, backup_path: Path) -> list:
        """List collections in backup."""
        collections = []
        db_path = backup_path / 'serelo'  # Adjust database name

        if db_path.exists():
            for file in db_path.iterdir():
                if file.suffix in ['.bson', '.gz']:
                    collection_name = file.stem.replace('.bson', '')
                    collections.append(collection_name)

        return collections


def main():
    """Main backup execution."""
    # Load configuration from environment
    mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/serelo')
    backup_dir = os.getenv('BACKUP_DIR', '/backups/mongodb')
    retention_days = int(os.getenv('BACKUP_RETENTION_DAYS', '30'))

    # Create backup manager
    backup_manager = MongoDBBackup(
        mongodb_uri=mongodb_uri,
        backup_dir=backup_dir,
        retention_days=retention_days,
        compress=True
    )

    # Create backup
    try:
        metadata = backup_manager.create_backup()
        logger.info(f"Backup successful: {metadata['backup_name']}")

        # Cleanup old backups
        backup_manager.cleanup_old_backups()

        # List current backups
        backups = backup_manager.list_backups()
        logger.info(f"Total backups: {len(backups)}")

        return 0

    except Exception as e:
        logger.error(f"Backup failed: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
```

**Step 1.2: Create Docker Backup Container**

Create: `docker-compose.backup.yml`

```yaml
version: '3.8'

services:
  mongodb-backup:
    image: mongo:7.0
    container_name: serelo_mongodb_backup
    volumes:
      - ./backend/scripts/backup:/scripts
      - backup_mongodb:/backups/mongodb
      - /etc/localtime:/etc/localtime:ro
    environment:
      - MONGODB_URI=mongodb://root:${MONGODB_ROOT_PASSWORD}@mongodb:27017/serelo?authSource=admin
      - BACKUP_DIR=/backups/mongodb
      - BACKUP_RETENTION_DAYS=30
    command: >
      bash -c "
        apt-get update && apt-get install -y python3 python3-pip &&
        pip3 install --break-system-packages pymongo &&
        python3 /scripts/mongodb_backup.py
      "
    networks:
      - serelo_network
    depends_on:
      - mongodb

  minio-backup:
    image: minio/mc:latest
    container_name: serelo_minio_backup
    volumes:
      - backup_minio:/backups/minio
      - ./backend/scripts/backup:/scripts
    environment:
      - MINIO_ENDPOINT=http://minio:9000
      - MINIO_ACCESS_KEY=${MINIO_ROOT_USER}
      - MINIO_SECRET_KEY=${MINIO_ROOT_PASSWORD}
      - BACKUP_DIR=/backups/minio
    command: >
      sh -c "
        mc alias set source http://minio:9000 ${MINIO_ROOT_USER} ${MINIO_ROOT_PASSWORD} &&
        mc mirror source/serelo /backups/minio/$(date +%Y%m%d_%H%M%S) &&
        echo 'MinIO backup completed'
      "
    networks:
      - serelo_network
    depends_on:
      - minio

volumes:
  backup_mongodb:
  backup_minio:

networks:
  serelo_network:
    external: true
```

**Step 1.3: Create Backup Scheduler with Cron**

Create: `backend/scripts/backup/backup_cron.sh`

```bash
#!/bin/bash
# Cron job for automated backups

# MongoDB backup (daily at 2 AM)
0 2 * * * docker compose -f /path/to/docker-compose.backup.yml run --rm mongodb-backup >> /var/log/serelo_backup.log 2>&1

# MinIO backup (daily at 3 AM)
0 3 * * * docker compose -f /path/to/docker-compose.backup.yml run --rm minio-backup >> /var/log/serelo_backup.log 2>&1

# Weekly full backup verification (Sunday at 4 AM)
0 4 * * 0 /path/to/verify_backups.sh >> /var/log/serelo_backup.log 2>&1
```

**Step 1.4: Windows Task Scheduler Setup (PowerShell)**

Create: `backend/scripts/backup/setup_backup_schedule.ps1`

```powershell
# Setup Windows Task Scheduler for automated backups

$backupPath = "D:\Workspace\Artemis-Innovations\serelo"
$logPath = "D:\Workspace\Artemis-Innovations\serelo\logs\backup.log"

# Create MongoDB backup task (daily at 2 AM)
$actionMongo = New-ScheduledTaskAction `
    -Execute "docker" `
    -Argument "compose -f docker-compose.backup.yml run --rm mongodb-backup" `
    -WorkingDirectory $backupPath

$triggerMongo = New-ScheduledTaskTrigger -Daily -At 2am

Register-ScheduledTask `
    -TaskName "Serelo_MongoDB_Backup" `
    -Action $actionMongo `
    -Trigger $triggerMongo `
    -Description "Daily MongoDB backup for Serelo" `
    -User "SYSTEM" `
    -RunLevel Highest `
    -Force

# Create MinIO backup task (daily at 3 AM)
$actionMinio = New-ScheduledTaskAction `
    -Execute "docker" `
    -Argument "compose -f docker-compose.backup.yml run --rm minio-backup" `
    -WorkingDirectory $backupPath

$triggerMinio = New-ScheduledTaskTrigger -Daily -At 3am

Register-ScheduledTask `
    -TaskName "Serelo_MinIO_Backup" `
    -Action $actionMinio `
    -Trigger $triggerMinio `
    -Description "Daily MinIO backup for Serelo" `
    -User "SYSTEM" `
    -RunLevel Highest `
    -Force

Write-Host "Backup tasks created successfully"
Write-Host "MongoDB backup: Daily at 2:00 AM"
Write-Host "MinIO backup: Daily at 3:00 AM"
```

---

### Phase 2: Offsite Backup (Day 3-4, 8 hours)

**Step 2.1: Configure S3-Compatible Storage**

Options for offsite storage:
- **Backblaze B2:** $6/TB/month (cheapest)
- **AWS S3 Glacier:** $4/TB/month (slower retrieval)
- **Wasabi:** $6.99/TB/month (no egress fees)
- **Azure Blob Cool:** $10/TB/month

**Recommendation:** Backblaze B2 for cost-effectiveness

**Step 2.2: Create Offsite Sync Script**

Create: `backend/scripts/backup/offsite_sync.py`

```python
"""
Offsite Backup Sync
Syncs local backups to cloud storage (S3-compatible).
"""
import os
import boto3
from pathlib import Path
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OffsiteBackup:
    """Sync backups to S3-compatible storage."""

    def __init__(
        self,
        endpoint_url: str,
        access_key: str,
        secret_key: str,
        bucket_name: str,
        region: str = 'us-east-1'
    ):
        self.bucket_name = bucket_name

        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )

        # Ensure bucket exists
        self._ensure_bucket()

    def _ensure_bucket(self):
        """Create bucket if it doesn't exist."""
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket exists: {self.bucket_name}")
        except:
            logger.info(f"Creating bucket: {self.bucket_name}")
            self.s3_client.create_bucket(Bucket=self.bucket_name)

    def upload_backup(self, local_path: Path, remote_prefix: str = ''):
        """
        Upload backup directory to S3.

        Args:
            local_path: Local backup directory
            remote_prefix: Prefix for S3 keys (e.g., 'mongodb/')
        """
        logger.info(f"Uploading {local_path} to s3://{self.bucket_name}/{remote_prefix}")

        uploaded_files = 0
        total_size = 0

        for file_path in local_path.rglob('*'):
            if file_path.is_file():
                # Calculate S3 key
                relative_path = file_path.relative_to(local_path.parent)
                s3_key = f"{remote_prefix}{relative_path}".replace('\\', '/')

                # Upload file
                try:
                    self.s3_client.upload_file(
                        str(file_path),
                        self.bucket_name,
                        s3_key,
                        ExtraArgs={'StorageClass': 'STANDARD'}  # or 'GLACIER' for archival
                    )

                    file_size = file_path.stat().st_size
                    total_size += file_size
                    uploaded_files += 1

                    logger.debug(f"Uploaded: {s3_key} ({file_size} bytes)")

                except Exception as e:
                    logger.error(f"Failed to upload {file_path}: {e}")

        logger.info(f"Upload complete: {uploaded_files} files, {total_size / 1024 / 1024:.2f}MB")

    def list_backups(self, prefix: str = '') -> list:
        """List backups in S3."""
        paginator = self.s3_client.get_paginator('list_objects_v2')

        backups = []
        for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
            if 'Contents' in page:
                for obj in page['Contents']:
                    backups.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified']
                    })

        return backups

    def download_backup(self, s3_key: str, local_path: Path):
        """Download backup from S3."""
        logger.info(f"Downloading s3://{self.bucket_name}/{s3_key} to {local_path}")

        self.s3_client.download_file(
            self.bucket_name,
            s3_key,
            str(local_path)
        )

        logger.info("Download complete")


def main():
    """Sync local backups to offsite storage."""
    # Configuration
    endpoint_url = os.getenv('S3_ENDPOINT_URL')  # e.g., https://s3.us-west-002.backblazeb2.com
    access_key = os.getenv('S3_ACCESS_KEY')
    secret_key = os.getenv('S3_SECRET_KEY')
    bucket_name = os.getenv('S3_BACKUP_BUCKET', 'serelo-backups')

    local_backup_dir = Path(os.getenv('BACKUP_DIR', '/backups'))

    # Initialize offsite backup
    offsite = OffsiteBackup(
        endpoint_url=endpoint_url,
        access_key=access_key,
        secret_key=secret_key,
        bucket_name=bucket_name
    )

    # Upload MongoDB backups
    mongodb_dir = local_backup_dir / 'mongodb'
    if mongodb_dir.exists():
        for backup_dir in mongodb_dir.iterdir():
            if backup_dir.is_dir():
                offsite.upload_backup(backup_dir, remote_prefix='mongodb/')

    # Upload MinIO backups
    minio_dir = local_backup_dir / 'minio'
    if minio_dir.exists():
        for backup_dir in minio_dir.iterdir():
            if backup_dir.is_dir():
                offsite.upload_backup(backup_dir, remote_prefix='minio/')

    logger.info("Offsite sync complete")


if __name__ == '__main__':
    main()
```

**Step 2.3: Add Offsite Sync to Schedule**

```powershell
# Add to Task Scheduler (daily at 4 AM, after local backups)
$actionOffsite = New-ScheduledTaskAction `
    -Execute "python" `
    -Argument "backend/scripts/backup/offsite_sync.py" `
    -WorkingDirectory $backupPath

$triggerOffsite = New-ScheduledTaskTrigger -Daily -At 4am

Register-ScheduledTask `
    -TaskName "Serelo_Offsite_Backup" `
    -Action $actionOffsite `
    -Trigger $triggerOffsite `
    -Description "Upload backups to offsite storage" `
    -User "SYSTEM" `
    -RunLevel Highest `
    -Force
```

---

### Phase 3: Backup Verification (Day 5, 4 hours)

**Step 3.1: Create Verification Script**

Create: `backend/scripts/backup/verify_backups.py`

```python
"""
Backup Verification
Tests backup integrity and restoration capability.
"""
import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BackupVerifier:
    """Verify backup integrity and restoration."""

    def __init__(self, backup_dir: str):
        self.backup_dir = Path(backup_dir)

    def verify_mongodb_backup(self, backup_name: str) -> dict:
        """
        Verify MongoDB backup integrity.

        Returns:
            dict: Verification results
        """
        backup_path = self.backup_dir / 'mongodb' / backup_name

        if not backup_path.exists():
            return {'status': 'error', 'message': 'Backup not found'}

        logger.info(f"Verifying MongoDB backup: {backup_name}")

        results = {
            'backup_name': backup_name,
            'verified_at': datetime.utcnow().isoformat(),
            'checks': {}
        }

        # Check 1: Metadata exists
        metadata_path = backup_path / 'metadata.json'
        if metadata_path.exists():
            with open(metadata_path) as f:
                metadata = json.load(f)
            results['checks']['metadata'] = {'status': 'pass', 'data': metadata}
        else:
            results['checks']['metadata'] = {'status': 'fail', 'message': 'No metadata file'}

        # Check 2: Database directory exists
        db_path = backup_path / 'serelo'
        if db_path.exists():
            results['checks']['database_dir'] = {'status': 'pass'}
        else:
            results['checks']['database_dir'] = {'status': 'fail'}
            return results

        # Check 3: Verify critical collections
        critical_collections = ['users', 'subscriptions', 'posts', 'projects']
        missing_collections = []

        for collection in critical_collections:
            collection_file = db_path / f"{collection}.bson.gz"
            if not collection_file.exists():
                collection_file = db_path / f"{collection}.bson"

            if not collection_file.exists():
                missing_collections.append(collection)

        if missing_collections:
            results['checks']['collections'] = {
                'status': 'fail',
                'missing': missing_collections
            }
        else:
            results['checks']['collections'] = {'status': 'pass'}

        # Check 4: File integrity (check file sizes)
        total_size = 0
        for file in backup_path.rglob('*'):
            if file.is_file():
                size = file.stat().st_size
                if size == 0:
                    results['checks']['file_integrity'] = {
                        'status': 'fail',
                        'message': f'Empty file: {file.name}'
                    }
                    return results
                total_size += size

        results['checks']['file_integrity'] = {
            'status': 'pass',
            'total_size_mb': round(total_size / 1024 / 1024, 2)
        }

        # Overall status
        all_passed = all(
            check.get('status') == 'pass'
            for check in results['checks'].values()
        )
        results['status'] = 'pass' if all_passed else 'fail'

        return results

    def test_restore(self, backup_name: str, test_db_uri: str) -> dict:
        """
        Test restoration to temporary database.

        Args:
            backup_name: Backup to test
            test_db_uri: URI for test database

        Returns:
            dict: Test results
        """
        backup_path = self.backup_dir / 'mongodb' / backup_name

        logger.info(f"Testing restore of {backup_name}")

        try:
            # Restore to test database
            cmd = [
                'mongorestore',
                '--uri', test_db_uri,
                '--drop',
                '--gzip',
                str(backup_path)
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=300  # 5 minute timeout
            )

            return {
                'status': 'pass',
                'message': 'Restore test successful',
                'output': result.stdout
            }

        except subprocess.CalledProcessError as e:
            return {
                'status': 'fail',
                'message': 'Restore test failed',
                'error': e.stderr
            }
        except subprocess.TimeoutExpired:
            return {
                'status': 'fail',
                'message': 'Restore test timed out'
            }


def main():
    """Run backup verification."""
    backup_dir = os.getenv('BACKUP_DIR', '/backups')

    verifier = BackupVerifier(backup_dir)

    # Find latest backup
    mongodb_backups = sorted(
        (Path(backup_dir) / 'mongodb').iterdir(),
        reverse=True
    )

    if not mongodb_backups:
        logger.error("No backups found")
        return 1

    latest_backup = mongodb_backups[0].name

    # Verify latest backup
    results = verifier.verify_mongodb_backup(latest_backup)

    logger.info(f"Verification results: {json.dumps(results, indent=2)}")

    if results['status'] == 'pass':
        logger.info("✓ Backup verification passed")
        return 0
    else:
        logger.error("✗ Backup verification failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
```

**Step 3.2: Add Verification to Schedule**

```powershell
# Weekly verification (Sunday at 5 AM)
$actionVerify = New-ScheduledTaskAction `
    -Execute "python" `
    -Argument "backend/scripts/backup/verify_backups.py" `
    -WorkingDirectory $backupPath

$triggerVerify = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 5am

Register-ScheduledTask `
    -TaskName "Serelo_Backup_Verification" `
    -Action $actionVerify `
    -Trigger $triggerVerify `
    -Description "Weekly backup verification" `
    -User "SYSTEM" `
    -RunLevel Highest `
    -Force
```

---

### Phase 4: Disaster Recovery Runbook (Day 6-7, 8 hours)

**Step 4.1: Create Disaster Recovery Documentation**

Create: `docs/operations/DISASTER_RECOVERY.md`

```markdown
# Disaster Recovery Runbook

## Recovery Scenarios

### Scenario 1: Complete Data Loss (Server Failure)

**RTO:** 4 hours
**RPO:** 24 hours

**Recovery Steps:**

1. **Provision New Infrastructure (1 hour)**
   ```powershell
   # Setup new server
   # Install Docker, Docker Compose
   # Clone repository
   git clone https://github.com/Poolchaos/serelo.git
   cd serelo
   ```

2. **Restore Configuration (15 minutes)**
   ```powershell
   # Copy .env from secure backup location
   cp /secure/location/.env .env

   # Verify configuration
   cat .env
   ```

3. **Start Containers (15 minutes)**
   ```powershell
   docker compose up -d mongodb minio redis

   # Wait for services to be healthy
   docker compose ps
   ```

4. **Restore MongoDB (1.5 hours)**
   ```powershell
   # Download latest backup from offsite
   aws s3 cp s3://serelo-backups/mongodb/latest/ ./restore/ --recursive

   # Restore database
   docker compose run --rm mongodb-backup mongorestore \
     --uri="mongodb://root:${MONGODB_ROOT_PASSWORD}@mongodb:27017/serelo?authSource=admin" \
     --drop \
     --gzip \
     /backups/mongodb/latest
   ```

5. **Restore MinIO (1 hour)**
   ```powershell
   # Download MinIO backup
   aws s3 sync s3://serelo-backups/minio/latest/ /backups/minio/

   # Copy to MinIO volume
   docker compose run --rm minio-backup mc mirror \
     /backups/minio/ source/serelo
   ```

6. **Start Application (15 minutes)**
   ```powershell
   docker compose up -d api worker celery-beat

   # Verify services
   docker compose logs -f api
   ```

7. **Verification (15 minutes)**
   - Test user login
   - Verify data integrity (user count, post count)
   - Test post generation
   - Verify scheduled posts
   - Check payment integrations

**Total Recovery Time:** ~4 hours

---

### Scenario 2: Accidental Data Deletion

**Example:** User data accidentally deleted

**Recovery Steps:**

1. **Stop Application (Immediately)**
   ```powershell
   docker compose stop api worker
   ```

2. **Identify Affected Data**
   - Check audit logs for deletion timestamp
   - Identify backup containing data

3. **Selective Restore**
   ```powershell
   # Restore specific collection
   mongorestore \
     --uri="mongodb://localhost:27017/serelo" \
     --nsInclude="serelo.users" \
     --drop \
     /backups/mongodb/backup_before_deletion/serelo/users.bson.gz
   ```

4. **Verify Restoration**
   - Query restored data
   - Verify integrity

5. **Resume Application**
   ```powershell
   docker compose start api worker
   ```

---

### Scenario 3: Database Corruption

**Recovery Steps:**

1. **Assess Corruption**
   ```javascript
   // Connect to MongoDB
   db.runCommand({validate: "users", full: true})
   ```

2. **Backup Current State (Even if corrupted)**
   ```powershell
   mongodump --out=/backups/corrupted_$(date +%Y%m%d)
   ```

3. **Restore from Latest Clean Backup**
   - Follow Scenario 1 steps 4-7

---

### Scenario 4: Ransomware Attack

**RTO:** 6 hours
**RPO:** 24 hours

**Recovery Steps:**

1. **Isolate Systems (Immediately)**
   - Disconnect from network
   - Stop all containers
   - Preserve logs for forensics

2. **Assess Damage**
   - Identify encrypted files
   - Check backup integrity
   - Verify offsite backups not compromised

3. **Clean Recovery**
   - Provision new infrastructure
   - DO NOT reuse potentially infected servers
   - Follow Scenario 1 recovery steps

4. **Security Hardening**
   - Rotate all credentials
   - Update firewall rules
   - Apply security patches
   - Review access logs

5. **Post-Incident**
   - Follow Incident Response Plan (GAP-C04)
   - Notify authorities if required
   - Review security posture

---

## Recovery Testing

### Quarterly DR Test (Required)

**Schedule:** First Saturday of each quarter

**Test Procedure:**

1. **Preparation**
   - Schedule 4-hour maintenance window
   - Notify team
   - Prepare test environment

2. **Execute Test Recovery**
   - Simulate complete data loss
   - Restore from backup
   - Time each step
   - Document issues

3. **Validation**
   - Verify data integrity
   - Test all critical functions
   - Performance testing

4. **Report**
   - Document actual RTO
   - Identify improvements
   - Update runbook

---

## Backup Inventory

### Current Backups

**Location:** `/backups` (local) + S3 (offsite)

**MongoDB:**
- Frequency: Daily at 2:00 AM
- Retention: 30 days local, 90 days offsite
- Size: ~500MB-2GB compressed

**MinIO:**
- Frequency: Daily at 3:00 AM
- Retention: 30 days local, 90 days offsite
- Size: ~5GB-20GB

### Recovery Point Locations

1. **Today:** Local backup + S3 (< 24h old)
2. **Last Week:** Local backup + S3
3. **Last Month:** S3 only
4. **Last Quarter:** S3 archival

---

## Emergency Contacts

**Incident Commander:** [Name, Phone]
**Database Admin:** [Name, Phone]
**Infrastructure Lead:** [Name, Phone]
**Security Contact:** [Name, Phone]

**Cloud Provider Support:**
- Backblaze: support@backblaze.com
- AWS: (Emergency hotline)

---

## Post-Recovery Checklist

- [ ] All services operational
- [ ] Data integrity verified
- [ ] User authentication working
- [ ] Scheduled posts running
- [ ] Payment processing functional
- [ ] OAuth integrations working
- [ ] Monitoring restored
- [ ] Backups resumed
- [ ] Incident report completed
- [ ] Lessons learned documented
```

---

## Verification Checklist

- [ ] MongoDB backup script created and tested
- [ ] MinIO backup strategy implemented
- [ ] Backup automation scheduled (daily)
- [ ] Offsite sync configured (S3/B2)
- [ ] Backup verification script created
- [ ] Weekly verification scheduled
- [ ] Disaster recovery runbook complete
- [ ] Recovery tested successfully
- [ ] Team trained on DR procedures
- [ ] Backup monitoring added to dashboards
- [ ] Quarterly DR test scheduled

---

## Testing

### Test Backup Creation

```powershell
# Manual MongoDB backup
docker compose -f docker-compose.backup.yml run --rm mongodb-backup

# Verify backup created
ls D:\Workspace\Artemis-Innovations\serelo\backups\mongodb

# Check backup size
Get-ChildItem D:\Workspace\Artemis-Innovations\serelo\backups\mongodb -Recurse |
    Measure-Object -Property Length -Sum |
    Select-Object @{Name="Size(MB)";Expression={$_.Sum / 1MB}}
```

### Test Backup Restoration

```powershell
# Create test database
docker compose exec mongodb mongosh -u root -p $env:MONGODB_ROOT_PASSWORD --authenticationDatabase admin

# In MongoDB shell:
use serelo_test

# Exit and restore
$latestBackup = Get-ChildItem D:\Workspace\Artemis-Innovations\serelo\backups\mongodb |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

docker compose exec mongodb mongorestore `
    --uri="mongodb://root:${env:MONGODB_ROOT_PASSWORD}@localhost:27017/serelo_test?authSource=admin" `
    --gzip `
    "/backups/mongodb/$($latestBackup.Name)"

# Verify data restored
docker compose exec mongodb mongosh -u root -p $env:MONGODB_ROOT_PASSWORD --authenticationDatabase admin serelo_test --eval "db.users.countDocuments()"
```

---

## Success Criteria

This task is complete when:

1. ✅ Automated daily backups running
2. ✅ Offsite sync to cloud storage working
3. ✅ Backup verification automated (weekly)
4. ✅ Disaster recovery runbook complete
5. ✅ Full recovery tested successfully (< 4 hours)
6. ✅ Team trained on recovery procedures
7. ✅ Backup monitoring integrated
8. ✅ Quarterly DR tests scheduled
9. ✅ 30-day backup retention maintained
10. ✅ 3-2-1 backup strategy implemented

**Estimated Total Time:** 1 week (7 days, 1 engineer)

---

## Cost Analysis

**Storage Costs:**
- Local backups: $0 (using existing disk)
- Backblaze B2 (100GB): ~$0.60/month
- Backblaze B2 (1TB): ~$6/month

**Estimated Storage Needs:**
- Year 1: ~100GB (30 days × 3GB/day)
- Year 2: ~500GB (with growth)

**Total Cost:** $1-10/month depending on data volume

---

## Related Gaps

- **GAP-O01:** Monitoring (backup metrics)
- **GAP-C04:** Incident response (uses backups for recovery)
- **GAP-C02:** Data retention (backup cleanup aligns with retention)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
