# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
MongoDB Backup Script with Compression and Retention Management
Automated backup solution for Serelo production data
"""
import os
import sys
import subprocess
import gzip
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import logging
import json

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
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
        Create a full MongoDB backup using mongodump.

        Returns:
            dict: Backup metadata including path, size, duration
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        backup_name = f"mongodb_backup_{timestamp}"
        backup_path = self.backup_dir / backup_name

        logger.info(f"Starting MongoDB backup: {backup_name}")
        start_time = datetime.utcnow()

        try:
            # Run mongodump
            cmd = [
                "mongodump",
                f"--uri={self.mongodb_uri}",
                f"--out={backup_path}",
                "--gzip" if self.compress else "",
            ]
            cmd = [c for c in cmd if c]  # Remove empty strings

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            duration = (datetime.utcnow() - start_time).total_seconds()
            backup_size = self._get_directory_size(backup_path)

            # Create metadata file
            metadata = {
                "backup_name": backup_name,
                "timestamp": timestamp,
                "datetime": datetime.utcnow().isoformat(),
                "duration_seconds": duration,
                "size_bytes": backup_size,
                "size_mb": round(backup_size / (1024 * 1024), 2),
                "compressed": self.compress,
                "mongodb_uri": self.mongodb_uri.split("@")[-1] if "@" in self.mongodb_uri else "localhost",  # Hide credentials
                "status": "success"
            }

            metadata_path = backup_path / "backup_metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)

            logger.info(
                f"✅ Backup completed successfully: {backup_name} "
                f"({metadata['size_mb']} MB in {duration:.1f}s)"
            )

            return metadata

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Backup failed: {e.stderr}")
            raise
        except Exception as e:
            logger.error(f"❌ Backup failed: {str(e)}")
            raise

    def restore_backup(self, backup_name: str, drop_existing: bool = False) -> bool:
        """
        Restore from a specific backup.

        Args:
            backup_name: Name of backup to restore
            drop_existing: Whether to drop existing collections before restore

        Returns:
            bool: Success status
        """
        backup_path = self.backup_dir / backup_name

        if not backup_path.exists():
            logger.error(f"❌ Backup not found: {backup_name}")
            return False

        logger.info(f"Starting restore from backup: {backup_name}")

        try:
            cmd = [
                "mongorestore",
                f"--uri={self.mongodb_uri}",
                "--gzip" if self.compress else "",
                "--drop" if drop_existing else "",
                str(backup_path)
            ]
            cmd = [c for c in cmd if c]  # Remove empty strings

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            logger.info(f"✅ Restore completed successfully from: {backup_name}")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Restore failed: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"❌ Restore failed: {str(e)}")
            return False

    def cleanup_old_backups(self) -> list:
        """
        Remove backups older than retention period.

        Returns:
            list: Names of deleted backups
        """
        cutoff_date = datetime.utcnow() - timedelta(days=self.retention_days)
        deleted = []

        logger.info(f"Cleaning up backups older than {self.retention_days} days")

        for backup_dir in self.backup_dir.iterdir():
            if not backup_dir.is_dir() or not backup_dir.name.startswith("mongodb_backup_"):
                continue

            # Check metadata file for timestamp
            metadata_path = backup_dir / "backup_metadata.json"
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                backup_date = datetime.fromisoformat(metadata['datetime'])
            else:
                # Fallback: parse from directory name
                timestamp_str = backup_dir.name.replace("mongodb_backup_", "")
                try:
                    backup_date = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                except ValueError:
                    continue

            if backup_date < cutoff_date:
                logger.info(f"Deleting old backup: {backup_dir.name}")
                shutil.rmtree(backup_dir)
                deleted.append(backup_dir.name)

        logger.info(f"✅ Cleaned up {len(deleted)} old backup(s)")
        return deleted

    def list_backups(self) -> list:
        """
        List all available backups with metadata.

        Returns:
            list: List of backup metadata dictionaries
        """
        backups = []

        for backup_dir in sorted(self.backup_dir.iterdir(), reverse=True):
            if not backup_dir.is_dir() or not backup_dir.name.startswith("mongodb_backup_"):
                continue

            metadata_path = backup_dir / "backup_metadata.json"
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                backups.append(metadata)
            else:
                # Basic info if no metadata
                backups.append({
                    "backup_name": backup_dir.name,
                    "size_mb": round(self._get_directory_size(backup_dir) / (1024 * 1024), 2),
                })

        return backups

    def _get_directory_size(self, path: Path) -> int:
        """Calculate total size of directory in bytes."""
        total = 0
        for entry in path.rglob('*'):
            if entry.is_file():
                total += entry.stat().st_size
        return total

    def verify_backup(self, backup_name: str) -> bool:
        """
        Verify backup integrity by checking structure.

        Args:
            backup_name: Name of backup to verify

        Returns:
            bool: Whether backup appears valid
        """
        backup_path = self.backup_dir / backup_name

        if not backup_path.exists():
            logger.error(f"❌ Backup not found: {backup_name}")
            return False

        # Check for metadata
        metadata_path = backup_path / "backup_metadata.json"
        if not metadata_path.exists():
            logger.warning(f"⚠️  No metadata file found for: {backup_name}")
            return False

        # Check for database directories
        db_dirs = [d for d in backup_path.iterdir() if d.is_dir()]
        if not db_dirs:
            logger.error(f"❌ No database directories found in: {backup_name}")
            return False

        logger.info(f"✅ Backup verified: {backup_name} ({len(db_dirs)} database(s))")
        return True


def main():
    """CLI for backup operations."""
    import argparse

    parser = argparse.ArgumentParser(description="MongoDB Backup Manager")
    parser.add_argument(
        "action",
        choices=["backup", "restore", "list", "cleanup", "verify"],
        help="Action to perform"
    )
    parser.add_argument(
        "--uri",
        default=os.getenv("MONGODB_URL", "mongodb://mongodb:27017/serelo_db"),
        help="MongoDB connection URI"
    )
    parser.add_argument(
        "--backup-dir",
        default="/backups/mongodb",
        help="Backup directory path"
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=30,
        help="Number of days to retain backups"
    )
    parser.add_argument(
        "--backup-name",
        help="Specific backup name (for restore/verify)"
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop existing collections before restore"
    )

    args = parser.parse_args()

    backup_manager = MongoDBBackup(
        mongodb_uri=args.uri,
        backup_dir=args.backup_dir,
        retention_days=args.retention_days
    )

    try:
        if args.action == "backup":
            metadata = backup_manager.create_backup()
            print(f"\n✅ Backup created: {metadata['backup_name']}")
            print(f"   Size: {metadata['size_mb']} MB")
            print(f"   Duration: {metadata['duration_seconds']:.1f}s")

        elif args.action == "restore":
            if not args.backup_name:
                print("❌ --backup-name required for restore")
                sys.exit(1)
            success = backup_manager.restore_backup(args.backup_name, args.drop)
            sys.exit(0 if success else 1)

        elif args.action == "list":
            backups = backup_manager.list_backups()
            print(f"\n📋 Available backups ({len(backups)}):\n")
            for backup in backups:
                print(f"  • {backup['backup_name']}")
                print(f"    Size: {backup['size_mb']} MB")
                if 'datetime' in backup:
                    print(f"    Date: {backup['datetime']}")
                print()

        elif args.action == "cleanup":
            deleted = backup_manager.cleanup_old_backups()
            print(f"\n✅ Deleted {len(deleted)} old backup(s)")

        elif args.action == "verify":
            if not args.backup_name:
                print("❌ --backup-name required for verify")
                sys.exit(1)
            valid = backup_manager.verify_backup(args.backup_name)
            sys.exit(0 if valid else 1)

    except Exception as e:
        logger.error(f"❌ Operation failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
