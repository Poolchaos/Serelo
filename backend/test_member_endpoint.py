#!/usr/bin/env python
"""Quick test for organization member endpoints."""
import asyncio
from bson import ObjectId
from app.db.mongodb import get_database


async def test_member_endpoint():
    """Test data for member endpoint."""
    db = get_database()

    # Find a sample organization
    org = await db.organizations.find_one()
    if org:
        print(f"Found organization: {org['_id']} - {org['name']}")

        # Find a member
        member = await db.organization_members.find_one({"organizationId": org["_id"]})
        if member:
            print(f"Found member: {member['_id']} - User: {member['userId']}")
            print(f"Organization ID: {org['_id']}")
            print(f"Test URL: http://localhost:8000/api/v1/organizations/{org['_id']}/members/me")
        else:
            print("No members found")
    else:
        print("No organizations found")


if __name__ == "__main__":
    asyncio.run(test_member_endpoint())
