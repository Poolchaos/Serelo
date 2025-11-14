#!/usr/bin/env python3
# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Migration script: Encrypt existing WordPress application passwords.

This script encrypts all plaintext WordPress application passwords in the database.
Run once after deploying the encryption feature.

Usage:
    python migrate_encrypt_wordpress_passwords.py [--dry-run]

Options:
    --dry-run    Show what would be encrypted without making changes
"""
import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.core.encryption import get_encryption_service


async def migrate_wordpress_passwords(dry_run: bool = False):
    """Encrypt all plaintext WordPress passwords."""

    # Validate encryption key is configured
    if not settings.ENCRYPTION_KEY:
        print("❌ ERROR: ENCRYPTION_KEY not configured in .env file")
        print("Generate with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"")
        return False

    # Initialize encryption service
    try:
        encryption_service = get_encryption_service(settings.ENCRYPTION_KEY)
    except Exception as e:
        print(f"❌ ERROR: Invalid encryption key: {e}")
        return False

    # Connect to MongoDB
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]
    connections_collection = db.wordpress_connections

    # Find all WordPress connections
    connections = []
    async for conn in connections_collection.find({}):
        connections.append(conn)

    if not connections:
        print("✅ No WordPress connections found. Nothing to migrate.")
        return True

    print(f"📊 Found {len(connections)} WordPress connection(s)")
    print()

    encrypted_count = 0
    already_encrypted_count = 0
    error_count = 0

    for conn in connections:
        conn_id = conn["_id"]
        site_url = conn.get("site_url", "Unknown")
        current_password = conn.get("application_password", "")

        # Check if already encrypted (Fernet tokens start with 'gAAAAA')
        if current_password.startswith("gAAAAA"):
            print(f"⏭️  Connection {conn_id} ({site_url}): Already encrypted")
            already_encrypted_count += 1
            continue

        # Encrypt the password
        try:
            encrypted_password = encryption_service.encrypt(current_password)

            if dry_run:
                print(f"🔍 DRY RUN: Would encrypt password for {conn_id} ({site_url})")
                encrypted_count += 1
            else:
                # Update in database
                result = await connections_collection.update_one(
                    {"_id": conn_id},
                    {"$set": {"application_password": encrypted_password}}
                )

                if result.modified_count > 0:
                    print(f"✅ Encrypted password for {conn_id} ({site_url})")
                    encrypted_count += 1
                else:
                    print(f"⚠️  Failed to update {conn_id} ({site_url})")
                    error_count += 1

        except Exception as e:
            print(f"❌ ERROR encrypting {conn_id} ({site_url}): {e}")
            error_count += 1

    # Summary
    print()
    print("=" * 60)
    print("📋 MIGRATION SUMMARY")
    print("=" * 60)
    if dry_run:
        print("🔍 DRY RUN MODE - No changes made")
    print(f"✅ Encrypted: {encrypted_count}")
    print(f"⏭️  Already encrypted: {already_encrypted_count}")
    if error_count > 0:
        print(f"❌ Errors: {error_count}")
    print("=" * 60)

    # Close connection
    client.close()

    return error_count == 0


def main():
    """Main entry point."""
    dry_run = "--dry-run" in sys.argv

    if dry_run:
        print("🔍 DRY RUN MODE - No changes will be made")
        print()

    print("🔐 WordPress Password Encryption Migration")
    print("=" * 60)
    print()

    success = asyncio.run(migrate_wordpress_passwords(dry_run=dry_run))

    if success:
        print()
        print("✅ Migration completed successfully!")
        if dry_run:
            print("Run without --dry-run to apply changes.")
        sys.exit(0)
    else:
        print()
        print("❌ Migration failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
