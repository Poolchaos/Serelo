# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Migration script to assign existing projects to organizations.

This script:
1. Finds all projects without an organization_id
2. For each project, finds the user's personal organization
3. If no personal organization exists, creates one
4. Assigns the project to the personal organization
"""
import asyncio
from bson import ObjectId
from app.db.mongodb import get_database, connect_to_mongo, close_mongo_connection
from app.services.organization_service import OrganizationService


async def migrate_projects_to_organizations():
    """Migrate existing projects to organizations."""
    # Initialize database connection
    await connect_to_mongo()

    db = get_database()
    org_service = OrganizationService()

    # Find all projects without organization_id
    projects_cursor = db.projects.find({
        "$or": [
            {"organizationId": {"$exists": False}},
            {"organizationId": None}
        ]
    })

    projects_without_org = await projects_cursor.to_list(length=None)
    print(f"Found {len(projects_without_org)} projects without organization")

    # Group projects by user
    user_projects = {}
    for project in projects_without_org:
        user_id = project["userId"]
        if user_id not in user_projects:
            user_projects[user_id] = []
        user_projects[user_id].append(project)

    print(f"Processing projects for {len(user_projects)} users")

    # Process each user's projects
    for user_id, projects in user_projects.items():
        print(f"\nProcessing {len(projects)} projects for user {user_id}")

        # Get user's organizations (use first one, or create one if none exist)
        user_orgs = await org_service.list_user_organizations(user_id)

        if not user_orgs:
            print(f"  No organizations found for user {user_id}, creating one")

            # Get user info
            user_doc = await db.users.find_one({"_id": user_id})
            if not user_doc:
                print(f"  ERROR: User {user_id} not found, skipping")
                continue

            user_name = user_doc.get("firstName", "User")
            org_name = f"{user_name}'s Organization"

            # Generate unique slug
            base_slug = user_name.lower().replace(" ", "-")
            slug = base_slug
            counter = 1
            while await db.organizations.find_one({"slug": slug}):
                slug = f"{base_slug}-{counter}"
                counter += 1

            # Create organization
            default_org = await org_service.create_organization(
                name=org_name,
                slug=slug,
                created_by=user_id,
                plan="free"
            )
            print(f"  Created organization: {default_org.name} ({default_org.id})")
        else:
            # Use first organization
            default_org = user_orgs[0]
            print(f"  Using existing organization: {default_org.name} ({default_org.id})")

        # Assign all projects to this organization
        project_ids = [p["_id"] for p in projects]
        result = await db.projects.update_many(
            {"_id": {"$in": project_ids}},
            {"$set": {"organizationId": default_org.id}}
        )

        print(f"  Updated {result.modified_count} projects")

    # Verify migration
    remaining = await db.projects.count_documents({
        "$or": [
            {"organizationId": {"$exists": False}},
            {"organizationId": None}
        ]
    })

    print(f"\n{'='*60}")
    print(f"Migration complete!")
    print(f"Projects without organization: {remaining}")
    print(f"{'='*60}")

    # Close database connection
    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(migrate_projects_to_organizations())
