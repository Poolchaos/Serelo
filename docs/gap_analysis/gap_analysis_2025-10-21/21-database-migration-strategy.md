# Implementation Plan: Database Migration Strategy

**Gap ID:** GAP-O05
**Priority:** HIGH (Operational Readiness)
**Category:** Operations & Infrastructure
**Estimated Effort:** 3 days
**Dependencies:** None

---

## Overview

**Problem:** MongoDB is schema-less, but application code assumes specific schema structures. As code evolves, schema changes are needed (add fields, rename, change types, add indexes). Currently no systematic way to:
- Version database schema
- Apply schema changes safely
- Rollback failed migrations
- Track which migrations have been applied
- Test migrations before production

**Risk Level:** HIGH
- **Data Corruption Risk:** Manual schema changes without validation
- **Deployment Failures:** New code expects schema changes that haven't been applied
- **Downtime Risk:** No rollback procedure for bad migrations
- **Inconsistent State:** No tracking of which migrations applied to which environments

**Current State:**
```python
# Schema changes done manually in MongoDB shell
db.users.updateMany({}, { $set: { timezone: "UTC" } })

# Or in Python with no tracking
await db.users.update_many({}, {"$set": {"timezone": "UTC"}})
```

**Issues:**
- No version control for schema
- No way to know which migrations applied
- Can't rollback failed migrations
- Can't test migrations in dev/staging first
- Risk of forgetting to apply changes in production

---

## Migration Strategy Requirements

### MongoDB-Specific Considerations

**Unlike SQL databases:**
- No `ALTER TABLE` commands (schema-less)
- Schema enforced in application code, not database
- Can have mixed schemas in same collection during migration
- Must handle existing documents without new fields gracefully

**Migration Types:**
1. **Additive:** Add new fields (safe, backward compatible)
2. **Transformative:** Change field types, rename fields (requires careful handling)
3. **Destructive:** Remove fields (requires backward compatibility period)
4. **Index:** Create/drop indexes (can be slow on large collections)

---

## Implementation Plan

### Phase 1: Create Migration Framework (Day 1, 6 hours)

**Step 1.1: Define Migration Base Class**

Create: `backend/app/db/migrations/base.py`

```python
"""
Base class for database migrations.
"""
from abc import ABC, abstractmethod
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

logger = logging.getLogger(__name__)


class Migration(ABC):
    """
    Base class for database migrations.

    Each migration must implement:
    - version: Unique version number (e.g., "001", "002")
    - description: Human-readable description
    - up(): Apply migration
    - down(): Rollback migration
    """

    @property
    @abstractmethod
    def version(self) -> str:
        """Unique version identifier (e.g., '001', '002')."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of the migration."""
        pass

    @abstractmethod
    async def up(self, db: AsyncIOMotorDatabase) -> None:
        """
        Apply the migration.

        Should be idempotent (safe to run multiple times).
        """
        pass

    @abstractmethod
    async def down(self, db: AsyncIOMotorDatabase) -> None:
        """
        Rollback the migration.

        Should restore database to state before up() was called.
        """
        pass

    async def validate(self, db: AsyncIOMotorDatabase) -> bool:
        """
        Validate that migration can be applied safely.

        Override to add custom validation logic.
        Returns True if safe to proceed, False otherwise.
        """
        return True

    def __str__(self) -> str:
        return f"Migration {self.version}: {self.description}"


class MigrationRecord:
    """Represents a migration record in the migrations collection."""

    def __init__(
        self,
        version: str,
        description: str,
        applied_at: str,
        status: str = "completed",
        error: Optional[str] = None
    ):
        self.version = version
        self.description = description
        self.applied_at = applied_at
        self.status = status
        self.error = error

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "description": self.description,
            "applied_at": self.applied_at,
            "status": self.status,
            "error": self.error
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MigrationRecord":
        return cls(
            version=data["version"],
            description=data["description"],
            applied_at=data["applied_at"],
            status=data.get("status", "completed"),
            error=data.get("error")
        )
```

**Step 1.2: Create Migration Manager**

Create: `backend/app/db/migrations/manager.py`

```python
"""
Migration manager for applying and tracking database migrations.
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime
from typing import List, Optional
import logging

from app.db.migrations.base import Migration, MigrationRecord

logger = logging.getLogger(__name__)


class MigrationManager:
    """
    Manages database migrations.

    Responsibilities:
    - Track which migrations have been applied
    - Apply pending migrations
    - Rollback migrations
    - Validate migrations before applying
    """

    MIGRATIONS_COLLECTION = "migrations"

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.migrations_collection = db[self.MIGRATIONS_COLLECTION]

    async def initialize(self):
        """Initialize migrations collection with indexes."""
        await self.migrations_collection.create_index("version", unique=True)
        logger.info("Migration system initialized")

    async def get_applied_migrations(self) -> List[MigrationRecord]:
        """Get list of migrations that have been applied."""
        cursor = self.migrations_collection.find().sort("applied_at", 1)
        records = await cursor.to_list(length=None)
        return [MigrationRecord.from_dict(r) for r in records]

    async def is_migration_applied(self, version: str) -> bool:
        """Check if a migration has already been applied."""
        record = await self.migrations_collection.find_one({"version": version})
        return record is not None

    async def record_migration(
        self,
        migration: Migration,
        status: str = "completed",
        error: Optional[str] = None
    ):
        """Record that a migration has been applied."""
        record = MigrationRecord(
            version=migration.version,
            description=migration.description,
            applied_at=datetime.utcnow().isoformat() + "Z",
            status=status,
            error=error
        )

        await self.migrations_collection.update_one(
            {"version": migration.version},
            {"$set": record.to_dict()},
            upsert=True
        )

    async def remove_migration_record(self, version: str):
        """Remove a migration record (used during rollback)."""
        await self.migrations_collection.delete_one({"version": version})

    async def apply_migration(self, migration: Migration) -> bool:
        """
        Apply a single migration.

        Returns True if successful, False if failed.
        """
        version = migration.version

        # Check if already applied
        if await self.is_migration_applied(version):
            logger.info(f"Migration {version} already applied, skipping")
            return True

        logger.info("=" * 60)
        logger.info(f"Applying migration: {migration}")
        logger.info("=" * 60)

        try:
            # Validate migration
            logger.info(f"Validating migration {version}...")
            is_valid = await migration.validate(self.db)

            if not is_valid:
                logger.error(f"Migration {version} validation failed")
                await self.record_migration(migration, status="failed", error="Validation failed")
                return False

            # Apply migration
            logger.info(f"Executing migration {version}...")
            await migration.up(self.db)

            # Record success
            await self.record_migration(migration, status="completed")

            logger.info(f"✅ Migration {version} completed successfully")
            return True

        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Migration {version} failed: {error_msg}", exc_info=True)

            # Record failure
            await self.record_migration(migration, status="failed", error=error_msg)

            return False

    async def rollback_migration(self, migration: Migration) -> bool:
        """
        Rollback a migration.

        Returns True if successful, False if failed.
        """
        version = migration.version

        # Check if applied
        if not await self.is_migration_applied(version):
            logger.warning(f"Migration {version} not applied, nothing to rollback")
            return True

        logger.info("=" * 60)
        logger.info(f"Rolling back migration: {migration}")
        logger.info("=" * 60)

        try:
            # Rollback migration
            logger.info(f"Executing rollback for {version}...")
            await migration.down(self.db)

            # Remove record
            await self.remove_migration_record(version)

            logger.info(f"✅ Migration {version} rolled back successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Rollback of {version} failed: {e}", exc_info=True)
            return False

    async def apply_all(self, migrations: List[Migration]) -> bool:
        """
        Apply all pending migrations.

        Returns True if all successful, False if any failed.
        """
        # Sort by version
        migrations.sort(key=lambda m: m.version)

        pending = [m for m in migrations if not await self.is_migration_applied(m.version)]

        if not pending:
            logger.info("No pending migrations")
            return True

        logger.info(f"Found {len(pending)} pending migrations")

        for migration in pending:
            success = await self.apply_migration(migration)

            if not success:
                logger.error(f"Migration {migration.version} failed, stopping")
                return False

        logger.info(f"✅ All {len(pending)} migrations applied successfully")
        return True
```

---

### Phase 2: Create Example Migrations (Day 1, 2 hours)

**Step 2.1: Migration 001 - Add User Timezone Field**

Create: `backend/app/db/migrations/versions/001_add_user_timezone.py`

```python
"""
Migration 001: Add timezone field to users.

This is an example of an additive migration (backward compatible).
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.db.migrations.base import Migration
import logging

logger = logging.getLogger(__name__)


class AddUserTimezoneMigration(Migration):
    """Add timezone field to all users."""

    @property
    def version(self) -> str:
        return "001"

    @property
    def description(self) -> str:
        return "Add timezone field to users (default: UTC)"

    async def up(self, db: AsyncIOMotorDatabase) -> None:
        """Add timezone field to users without it."""
        users_collection = db.users

        # Count users without timezone
        count = await users_collection.count_documents({"timezone": {"$exists": False}})
        logger.info(f"Adding timezone to {count} users")

        # Update users without timezone field
        result = await users_collection.update_many(
            {"timezone": {"$exists": False}},
            {"$set": {"timezone": "UTC"}}
        )

        logger.info(f"Updated {result.modified_count} users")

    async def down(self, db: AsyncIOMotorDatabase) -> None:
        """Remove timezone field from all users."""
        users_collection = db.users

        result = await users_collection.update_many(
            {},
            {"$unset": {"timezone": ""}}
        )

        logger.info(f"Removed timezone from {result.modified_count} users")

    async def validate(self, db: AsyncIOMotorDatabase) -> bool:
        """Validate that users collection exists."""
        collections = await db.list_collection_names()

        if "users" not in collections:
            logger.error("Users collection does not exist")
            return False

        return True


# Export migration instance
migration = AddUserTimezoneMigration()
```

**Step 2.2: Migration 002 - Create Post Indexes**

Create: `backend/app/db/migrations/versions/002_create_post_indexes.py`

```python
"""
Migration 002: Create indexes for posts collection.

This improves query performance for common queries.
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.db.migrations.base import Migration
import logging

logger = logging.getLogger(__name__)


class CreatePostIndexesMigration(Migration):
    """Create indexes on posts collection."""

    @property
    def version(self) -> str:
        return "002"

    @property
    def description(self) -> str:
        return "Create indexes on posts (user_id, status, created_at)"

    async def up(self, db: AsyncIOMotorDatabase) -> None:
        """Create indexes."""
        posts_collection = db.posts

        # Index 1: user_id + created_at (for user's posts sorted by date)
        logger.info("Creating index: user_id_created_at")
        await posts_collection.create_index(
            [("user_id", 1), ("created_at", -1)],
            name="user_id_created_at"
        )

        # Index 2: status + scheduled_for (for scheduled post queries)
        logger.info("Creating index: status_scheduled_for")
        await posts_collection.create_index(
            [("status", 1), ("scheduled_for", 1)],
            name="status_scheduled_for"
        )

        # Index 3: user_id + status (for filtering user's posts by status)
        logger.info("Creating index: user_id_status")
        await posts_collection.create_index(
            [("user_id", 1), ("status", 1)],
            name="user_id_status"
        )

        logger.info("All indexes created")

    async def down(self, db: AsyncIOMotorDatabase) -> None:
        """Drop indexes."""
        posts_collection = db.posts

        logger.info("Dropping indexes")
        await posts_collection.drop_index("user_id_created_at")
        await posts_collection.drop_index("status_scheduled_for")
        await posts_collection.drop_index("user_id_status")

        logger.info("Indexes dropped")

    async def validate(self, db: AsyncIOMotorDatabase) -> bool:
        """Validate that posts collection exists."""
        collections = await db.list_collection_names()

        if "posts" not in collections:
            logger.error("Posts collection does not exist")
            return False

        return True


migration = CreatePostIndexesMigration()
```

**Step 2.3: Migration 003 - Rename Field (Complex)**

Create: `backend/app/db/migrations/versions/003_rename_post_content_field.py`

```python
"""
Migration 003: Rename post.content to post.text.

This is a transformative migration that requires careful handling.

Strategy:
1. Add new field (text) while keeping old (content)
2. Deploy code that reads from both fields
3. Copy data from old to new field
4. Deploy code that only uses new field
5. Remove old field (in separate migration 004)
"""
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.db.migrations.base import Migration
import logging

logger = logging.getLogger(__name__)


class RenamePostContentFieldMigration(Migration):
    """Rename post.content to post.text."""

    @property
    def version(self) -> str:
        return "003"

    @property
    def description(self) -> str:
        return "Copy post.content to post.text (rename preparation)"

    async def up(self, db: AsyncIOMotorDatabase) -> None:
        """Copy content to text field."""
        posts_collection = db.posts

        # Count posts needing migration
        count = await posts_collection.count_documents({
            "content": {"$exists": True},
            "text": {"$exists": False}
        })
        logger.info(f"Copying content to text for {count} posts")

        # Copy content to text
        result = await posts_collection.update_many(
            {
                "content": {"$exists": True},
                "text": {"$exists": False}
            },
            [{"$set": {"text": "$content"}}]  # Aggregation pipeline syntax
        )

        logger.info(f"Updated {result.modified_count} posts")

    async def down(self, db: AsyncIOMotorDatabase) -> None:
        """Remove text field (restore to content only)."""
        posts_collection = db.posts

        result = await posts_collection.update_many(
            {"text": {"$exists": True}},
            {"$unset": {"text": ""}}
        )

        logger.info(f"Removed text field from {result.modified_count} posts")


migration = RenamePostContentFieldMigration()
```

---

### Phase 3: Create Migration CLI (Day 2, 4 hours)

**Step 3.1: Create Migration Command**

Create: `backend/app/cli/migrate.py`

```python
"""
CLI commands for database migrations.
"""
import asyncio
import click
from motor.motor_asyncio import AsyncIOMotorClient
import importlib
import os
from pathlib import Path

from app.core.config import settings
from app.db.migrations.manager import MigrationManager
from app.db.migrations.base import Migration


@click.group()
def migrate():
    """Database migration commands."""
    pass


async def get_database():
    """Get database connection."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]
    return db, client


def load_migrations() -> list[Migration]:
    """
    Load all migration modules from versions directory.

    Returns list of Migration instances.
    """
    migrations = []
    versions_dir = Path(__file__).parent.parent / "db" / "migrations" / "versions"

    if not versions_dir.exists():
        return migrations

    # Load all Python files
    for file_path in sorted(versions_dir.glob("*.py")):
        if file_path.stem.startswith("_"):
            continue

        # Import module
        module_name = f"app.db.migrations.versions.{file_path.stem}"
        module = importlib.import_module(module_name)

        # Get migration instance
        if hasattr(module, "migration"):
            migrations.append(module.migration)

    return migrations


@migrate.command()
def status():
    """Show migration status."""
    async def _status():
        db, client = await get_database()

        try:
            manager = MigrationManager(db)
            await manager.initialize()

            # Load all migrations
            all_migrations = load_migrations()
            applied_records = await manager.get_applied_migrations()
            applied_versions = {r.version for r in applied_records}

            click.echo("\n📊 Migration Status")
            click.echo("=" * 60)

            for migration in sorted(all_migrations, key=lambda m: m.version):
                status = "✅ Applied" if migration.version in applied_versions else "⏳ Pending"
                click.echo(f"{migration.version}: {migration.description}")
                click.echo(f"   Status: {status}\n")

            click.echo("=" * 60)
            click.echo(f"Total: {len(all_migrations)} migrations")
            click.echo(f"Applied: {len(applied_versions)}")
            click.echo(f"Pending: {len(all_migrations) - len(applied_versions)}")

        finally:
            client.close()

    asyncio.run(_status())


@migrate.command()
@click.option("--version", help="Specific version to apply")
def up(version):
    """Apply pending migrations."""
    async def _up():
        db, client = await get_database()

        try:
            manager = MigrationManager(db)
            await manager.initialize()

            # Load migrations
            all_migrations = load_migrations()

            if version:
                # Apply specific migration
                migration = next((m for m in all_migrations if m.version == version), None)
                if not migration:
                    click.echo(f"❌ Migration {version} not found", err=True)
                    return

                success = await manager.apply_migration(migration)
                if not success:
                    raise click.ClickException("Migration failed")
            else:
                # Apply all pending
                success = await manager.apply_all(all_migrations)
                if not success:
                    raise click.ClickException("Migration failed")

            click.echo("✅ Migrations applied successfully")

        finally:
            client.close()

    asyncio.run(_up())


@migrate.command()
@click.argument("version")
def down(version):
    """Rollback a specific migration."""
    async def _down():
        db, client = await get_database()

        try:
            manager = MigrationManager(db)
            await manager.initialize()

            # Load migrations
            all_migrations = load_migrations()
            migration = next((m for m in all_migrations if m.version == version), None)

            if not migration:
                click.echo(f"❌ Migration {version} not found", err=True)
                return

            # Confirm rollback
            if not click.confirm(f"Rollback migration {version}?"):
                click.echo("Cancelled")
                return

            success = await manager.rollback_migration(migration)
            if not success:
                raise click.ClickException("Rollback failed")

            click.echo("✅ Migration rolled back successfully")

        finally:
            client.close()

    asyncio.run(_down())


if __name__ == "__main__":
    migrate()
```

**Step 3.2: Register CLI Command**

Update: `backend/app/main.py` or create `backend/cli.py`:

```python
"""
CLI entry point for Serelo.
"""
import click
from app.cli.migrate import migrate


@click.group()
def cli():
    """Serelo CLI."""
    pass


cli.add_command(migrate)


if __name__ == "__main__":
    cli()
```

---

### Phase 4: Integration & Documentation (Day 3, 8 hours)

**Step 4.1: Add Migration Step to Deployment**

Update: `backend/startup.sh`

```bash
#!/bin/bash
set -e

echo "🚀 Starting Serelo API"

# Run database migrations
echo "📊 Running database migrations..."
python -m app.cli.migrate up

if [ $? -ne 0 ]; then
    echo "❌ Database migrations failed"
    exit 1
fi

echo "✅ Database migrations complete"

# Start API server
echo "🌐 Starting Uvicorn server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Step 4.2: Add Pre-Deployment Migration Check**

Create: `scripts/check_migrations.py`

```python
"""
Check for pending migrations before deployment.

Returns exit code 1 if migrations pending (blocks deployment).
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.db.migrations.manager import MigrationManager
from app.cli.migrate import load_migrations


async def check():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]

    try:
        manager = MigrationManager(db)
        await manager.initialize()

        all_migrations = load_migrations()
        applied_records = await manager.get_applied_migrations()
        applied_versions = {r.version for r in applied_records}

        pending = [m for m in all_migrations if m.version not in applied_versions]

        if pending:
            print(f"❌ {len(pending)} pending migrations:")
            for m in pending:
                print(f"   - {m.version}: {m.description}")
            return 1
        else:
            print("✅ All migrations applied")
            return 0

    finally:
        client.close()


if __name__ == "__main__":
    exit_code = asyncio.run(check())
    exit(exit_code)
```

**Step 4.3: Create Migration Guide**

Create: `docs/DATABASE_MIGRATIONS.md`

```markdown
# Database Migrations Guide

## Creating a Migration

1. Create new file in `backend/app/db/migrations/versions/`:
   ```
   NNN_description.py
   ```
   Where NNN is next version number (e.g., 004)

2. Implement Migration class:
   ```python
   from app.db.migrations.base import Migration

   class MyMigration(Migration):
       @property
       def version(self) -> str:
           return "004"

       @property
       def description(self) -> str:
           return "Add email_verified field to users"

       async def up(self, db):
           # Apply changes
           pass

       async def down(self, db):
           # Rollback changes
           pass

   migration = MyMigration()
   ```

## Running Migrations

### Development
```powershell
# Check status
python -m app.cli.migrate status

# Apply all pending
python -m app.cli.migrate up

# Apply specific version
python -m app.cli.migrate up --version 004

# Rollback
python -m app.cli.migrate down 004
```

### Production

Migrations run automatically during deployment in `startup.sh`.

To run manually:
```bash
docker exec serelo-api python -m app.cli.migrate up
```

## Best Practices

### 1. Make Migrations Idempotent
```python
# ✅ Good: Idempotent (safe to run twice)
await db.users.update_many(
    {"timezone": {"$exists": False}},
    {"$set": {"timezone": "UTC"}}
)

# ❌ Bad: Not idempotent (adds duplicate if run twice)
await db.users.update_many({}, {"$set": {"timezone": "UTC"}})
```

### 2. Test Migrations in Dev First
```powershell
# Apply to dev
python -m app.cli.migrate up

# Test application
# ...

# If broken, rollback
python -m app.cli.migrate down 004
```

### 3. Handle Large Collections
```python
# For collections with >1M documents, use batching
cursor = db.users.find({"timezone": {"$exists": False}})
batch_size = 1000

async for user in cursor:
    # Process in batches to avoid memory issues
```

### 4. Create Indexes with `background=True`
```python
# Large collections: Create index in background
await db.posts.create_index(
    [("user_id", 1)],
    background=True  # Don't block writes
)
```

## Migration Types

### Additive (Safe)
Add new fields with defaults:
```python
await db.users.update_many(
    {"timezone": {"$exists": False}},
    {"$set": {"timezone": "UTC"}}
)
```

### Transformative (Requires Strategy)
Rename fields using multi-step process:

1. **Migration 1:** Add new field
2. **Deploy code:** Read from both old and new
3. **Migration 2:** Copy data
4. **Deploy code:** Only use new field
5. **Migration 3:** Remove old field

### Destructive (Requires Backup)
Remove fields:
```python
await db.users.update_many({}, {"$unset": {"old_field": ""}})
```

⚠️ **Always backup before destructive migrations!**
```

---

## Testing

```powershell
# Test migration system
cd backend

# Check status (should show 3 migrations)
python -m app.cli.migrate status

# Output:
# 📊 Migration Status
# ============================================================
# 001: Add timezone field to users (default: UTC)
#    Status: ⏳ Pending
#
# 002: Create indexes on posts (user_id, status, created_at)
#    Status: ⏳ Pending
# ...

# Apply migrations
python -m app.cli.migrate up

# Output:
# ============================================================
# Applying migration: Migration 001: Add timezone field to users
# ============================================================
# Validating migration 001...
# Executing migration 001...
# Updated 42 users
# ✅ Migration 001 completed successfully
# ...

# Check status again (should show all applied)
python -m app.cli.migrate status

# Test rollback
python -m app.cli.migrate down 001

# Test idempotency (run twice, should skip second time)
python -m app.cli.migrate up
python -m app.cli.migrate up  # Should say "already applied"
```

---

## Verification Checklist

- [ ] Migration base class created
- [ ] Migration manager implemented
- [ ] Migration tracking collection created (with indexes)
- [ ] Example migrations created (001, 002, 003)
- [ ] CLI commands implemented (status, up, down)
- [ ] Migrations run in `startup.sh`
- [ ] Pre-deployment check script created
- [ ] Documentation created
- [ ] Tested applying migrations
- [ ] Tested rolling back migrations
- [ ] Tested idempotency
- [ ] Tested with large collections (>10K documents)
- [ ] Integration with CI/CD pipeline

---

## Success Criteria

1. ✅ Migration framework implemented
2. ✅ Migrations tracked in database
3. ✅ CLI commands for status, apply, rollback
4. ✅ Migrations run automatically on deployment
5. ✅ Idempotent migrations (safe to run multiple times)
6. ✅ Rollback capability for failed migrations
7. ✅ Validation before applying
8. ✅ Clear logging of migration progress
9. ✅ Documentation complete
10. ✅ Tested with example migrations

**Estimated Total Time:** 3 days (1 backend engineer)

---

## Related Gaps

- **GAP-D02:** Backup & DR (backup before migrations)
- **GAP-O03:** Health checks (validate migrations during deployment)
- **GAP-D04:** Deployment guide (migration process documented)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
