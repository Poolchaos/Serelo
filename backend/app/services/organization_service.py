# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Organization service for team collaboration management."""
import secrets
from datetime import datetime, timedelta
from typing import Optional, List
from bson import ObjectId

from app.db.mongodb import get_database
from app.models.organization import (
    Organization,
    OrganizationMember,
    OrganizationInvitation,
    AuditLog,
    OrganizationMemberRole,
    InvitationStatus,
    OrgAuditAction as AuditAction,
)
from app.models.user import User


class OrganizationService:
    """Service for managing organizations and memberships."""

    def __init__(self, db=None):
        self.db = db if db is not None else get_database()

    # ========== Organization CRUD ==========

    async def create_organization(
        self,
        name: str,
        slug: str,
        created_by: ObjectId,
        plan: str = "free"
    ) -> Organization:
        """Create a new organization and add creator as owner.

        Args:
            name: Organization display name
            slug: URL-friendly identifier (must be unique)
            created_by: User ID of creator
            plan: Subscription plan ("free", "starter", "pro")

        Returns:
            Created Organization

        Raises:
            ValueError: If slug already exists
        """
        # Check if slug is unique
        existing = await self.db.organizations.find_one({"slug": slug})
        if existing:
            raise ValueError(f"Organization slug '{slug}' already exists")

        # Create organization
        org = Organization(
            name=name,
            slug=slug,
            plan=plan,
            created_by=created_by,
        )

        result = await self.db.organizations.insert_one(org.model_dump(by_alias=True, exclude={"id"}))
        org.id = result.inserted_id

        # Add creator as OWNER
        member = OrganizationMember(
            organization_id=org.id,
            user_id=created_by,
            role=OrganizationMemberRole.OWNER,
            joined_at=datetime.utcnow(),
        )
        await self.db.organization_members.insert_one(member.model_dump(by_alias=True, exclude={"id"}))

        # Log creation
        await self.log_action(
            organization_id=org.id,
            user_id=created_by,
            action=AuditAction.ORG_CREATED,
            resource_type="organization",
            resource_id=str(org.id),
            resource_name=org.name,
        )

        return org

    async def get_organization(self, org_id: ObjectId) -> Optional[Organization]:
        """Get organization by ID.

        Args:
            org_id: Organization ID

        Returns:
            Organization if found, None otherwise
        """
        doc = await self.db.organizations.find_one({"_id": org_id})
        return Organization(**doc) if doc else None

    async def get_organization_by_slug(self, slug: str) -> Optional[Organization]:
        """Get organization by slug.

        Args:
            slug: Organization slug

        Returns:
            Organization if found, None otherwise
        """
        doc = await self.db.organizations.find_one({"slug": slug})
        return Organization(**doc) if doc else None

    async def list_user_organizations(self, user_id: ObjectId) -> List[Organization]:
        """List all organizations a user belongs to.

        Args:
            user_id: User ID

        Returns:
            List of organizations
        """
        # Get all memberships
        memberships = await self.db.organization_members.find({"userId": user_id}).to_list(length=100)
        org_ids = [m["organizationId"] for m in memberships]

        # Fetch organizations
        orgs = await self.db.organizations.find({"_id": {"$in": org_ids}}).to_list(length=100)
        return [Organization(**org) for org in orgs]

    async def get_user_personal_organization(self, user_id: ObjectId) -> Optional[Organization]:
        """Get user's personal organization (where is_personal=True).

        Args:
            user_id: User ID

        Returns:
            Personal organization if found, None otherwise
        """
        # Get all memberships for this user
        memberships = await self.db.organization_members.find({"userId": user_id}).to_list(length=100)
        org_ids = [m["organizationId"] for m in memberships]

        # Find personal organization
        doc = await self.db.organizations.find_one({
            "_id": {"$in": org_ids},
            "isPersonal": True
        })
        return Organization(**doc) if doc else None

    async def update_organization(
        self,
        org_id: ObjectId,
        user_id: ObjectId,
        **updates
    ) -> Optional[Organization]:
        """Update organization settings.

        Args:
            org_id: Organization ID
            user_id: User performing update (for audit log)
            **updates: Fields to update (name, default_role, etc.)

        Returns:
            Updated Organization if found, None otherwise
        """
        # Convert enum values to strings and snake_case to camelCase
        if "default_role" in updates:
            updates["defaultRole"] = updates.pop("default_role").value if hasattr(updates.get("default_role"), "value") else updates.get("default_role")

        # Update timestamp
        updates["updatedAt"] = datetime.utcnow()

        result = await self.db.organizations.update_one(
            {"_id": org_id},
            {"$set": updates}
        )

        if result.matched_count:
            org = await self.get_organization(org_id)

            # Log update
            await self.log_action(
                organization_id=org_id,
                user_id=user_id,
                action=AuditAction.ORG_UPDATED,
                resource_type="organization",
                resource_id=str(org_id),
                resource_name=org.name if org else None,
                metadata=updates,
            )

            return org

        return None

    async def delete_organization(self, org_id: ObjectId, user_id: ObjectId) -> bool:
        """Delete organization and all related data.

        Args:
            org_id: Organization ID
            user_id: User performing deletion (for audit log)

        Returns:
            True if deleted, False if not found
        """
        org = await self.get_organization(org_id)
        if not org:
            return False

        # Delete organization and cascade
        await self.db.organizations.delete_one({"_id": org_id})
        await self.db.organization_members.delete_many({"organizationId": org_id})
        await self.db.organization_invitations.delete_many({"organizationId": org_id})

        # Note: Projects, posts, etc. should be deleted separately if needed
        # or reassigned to personal organizations

        # Log deletion (before cascade deletes audit logs)
        await self.log_action(
            organization_id=org_id,
            user_id=user_id,
            action=AuditAction.ORG_DELETED,
            resource_type="organization",
            resource_id=str(org_id),
            resource_name=org.name,
        )

        # Delete audit logs last
        await self.db.audit_logs.delete_many({"organizationId": org_id})

        return True

    # ========== Membership Management ==========

    async def get_member(
        self,
        org_id: ObjectId,
        user_id: ObjectId
    ) -> Optional[OrganizationMember]:
        """Get organization membership for a user.

        Args:
            org_id: Organization ID
            user_id: User ID

        Returns:
            OrganizationMember if found, None otherwise
        """
        doc = await self.db.organization_members.find_one({
            "organizationId": org_id,
            "userId": user_id
        })
        return OrganizationMember(**doc) if doc else None

    async def list_members(self, org_id: ObjectId) -> List[OrganizationMember]:
        """List all members of an organization.

        Args:
            org_id: Organization ID

        Returns:
            List of organization members
        """
        docs = await self.db.organization_members.find({
            "organizationId": org_id
        }).to_list(length=1000)

        return [OrganizationMember(**doc) for doc in docs]

    async def enrich_member_with_user_details(self, member: OrganizationMember) -> dict:
        """Enrich member data with user email and name for API responses.

        Args:
            member: OrganizationMember to enrich

        Returns:
            Dict with member data plus user_email and user_name fields
        """
        # Fetch user details
        user = await self.db.users.find_one({"_id": member.user_id})

        user_email = "unknown"
        user_name = "Unknown User"

        if user:
            user_email = user.get("email", "unknown")
            first_name = user.get("first_name", "")
            last_name = user.get("last_name", "")
            user_name = f"{first_name} {last_name}".strip() or user_email

        # Convert member to dict and add user details
        member_dict = {
            "id": str(member.id),
            "organization_id": str(member.organization_id),
            "user_id": str(member.user_id),
            "user_email": user_email,
            "user_name": user_name,
            "role": member.role,
            "assigned_project_ids": [str(pid) for pid in member.assigned_project_ids],
            "joined_at": member.joined_at.isoformat() if isinstance(member.joined_at, datetime) else member.joined_at,
        }

        return member_dict

    async def update_member_role(
        self,
        org_id: ObjectId,
        user_id: ObjectId,
        new_role: OrganizationMemberRole,
        updated_by: ObjectId
    ) -> Optional[OrganizationMember]:
        """Update a member's role in an organization.

        Args:
            org_id: Organization ID
            user_id: User ID to update
            new_role: New role to assign
            updated_by: User performing the update

        Returns:
            Updated OrganizationMember if found, None otherwise
        """
        result = await self.db.organization_members.update_one(
            {"organizationId": org_id, "userId": user_id},
            {"$set": {"role": new_role, "updated_at": datetime.utcnow()}}
        )

        if result.matched_count:
            member = await self.get_member(org_id, user_id)

            # Log role change
            await self.log_action(
                organization_id=org_id,
                user_id=updated_by,
                action=AuditAction.MEMBER_ROLE_CHANGED,
                resource_type="member",
                resource_id=str(user_id),
                metadata={"new_role": new_role},
            )

            return member

        return None

    async def remove_member(
        self,
        org_id: ObjectId,
        user_id: ObjectId,
        removed_by: ObjectId
    ) -> bool:
        """Remove a member from an organization.

        Args:
            org_id: Organization ID
            user_id: User ID to remove
            removed_by: User performing the removal

        Returns:
            True if removed, False if not found
        """
        result = await self.db.organization_members.delete_one({
            "organizationId": org_id,
            "userId": user_id
        })

        if result.deleted_count:
            # Log removal
            await self.log_action(
                organization_id=org_id,
                user_id=removed_by,
                action=AuditAction.MEMBER_REMOVED,
                resource_type="member",
                resource_id=str(user_id),
            )

            return True

        return False

    async def assign_projects_to_member(
        self,
        org_id: ObjectId,
        user_id: ObjectId,
        project_ids: List[ObjectId],
        assigned_by: ObjectId
    ) -> Optional[OrganizationMember]:
        """Assign projects to a member (for WRITER role).

        Args:
            org_id: Organization ID
            user_id: User ID
            project_ids: List of project IDs to assign
            assigned_by: User performing the assignment

        Returns:
            Updated OrganizationMember if found, None otherwise
        """
        result = await self.db.organization_members.update_one(
            {"organizationId": org_id, "userId": user_id},
            {"$set": {"assignedProjectIds": project_ids, "updated_at": datetime.utcnow()}}
        )

        if result.matched_count:
            member = await self.get_member(org_id, user_id)

            # Log assignment
            for project_id in project_ids:
                await self.log_action(
                    organization_id=org_id,
                    user_id=assigned_by,
                    action=AuditAction.PROJECT_MEMBER_ASSIGNED,
                    resource_type="project",
                    resource_id=str(project_id),
                    metadata={"member_user_id": str(user_id)},
                )

            return member

        return None

    # ========== Invitation System ==========

    async def create_invitation(
        self,
        org_id: ObjectId,
        email: str,
        role: OrganizationMemberRole,
        invited_by: ObjectId
    ) -> OrganizationInvitation:
        """Create a new invitation to join an organization.

        Args:
            org_id: Organization ID
            email: Email address to invite
            role: Role to assign upon acceptance
            invited_by: User ID sending the invitation

        Returns:
            Created OrganizationInvitation

        Raises:
            ValueError: If user already a member or has pending invitation
        """
        # Check if user already a member (by email lookup)
        user = await self.db.users.find_one({"email": email})
        if user:
            existing_member = await self.get_member(org_id, user["_id"])
            if existing_member:
                raise ValueError(f"User {email} is already a member")

        # Check for existing pending invitation
        existing_inv = await self.db.organization_invitations.find_one({
            "organizationId": org_id,
            "email": email,
            "status": InvitationStatus.PENDING
        })
        if existing_inv:
            raise ValueError(f"Pending invitation already exists for {email}")

        # Create invitation with secure token
        invitation = OrganizationInvitation(
            organization_id=org_id,
            email=email,
            role=role,
            token=secrets.token_urlsafe(32),
            invited_by=invited_by,
        )

        result = await self.db.organization_invitations.insert_one(
            invitation.model_dump(by_alias=True, exclude={"id"})
        )
        invitation.id = result.inserted_id

        # Log invitation
        await self.log_action(
            organization_id=org_id,
            user_id=invited_by,
            action=AuditAction.MEMBER_INVITED,
            resource_type="invitation",
            resource_id=str(invitation.id),
            metadata={"email": email, "role": role},
        )

        return invitation

    async def get_invitation_by_token(self, token: str) -> Optional[OrganizationInvitation]:
        """Get invitation by token.

        Args:
            token: Invitation token

        Returns:
            OrganizationInvitation if found, None otherwise
        """
        doc = await self.db.organization_invitations.find_one({"token": token})
        return OrganizationInvitation(**doc) if doc else None

    async def list_invitations(
        self,
        org_id: ObjectId,
        status: Optional[InvitationStatus] = None
    ) -> List[OrganizationInvitation]:
        """List invitations for an organization.

        Args:
            org_id: Organization ID
            status: Filter by status (optional)

        Returns:
            List of invitations
        """
        query = {"organizationId": org_id}
        if status:
            query["status"] = status

        docs = await self.db.organization_invitations.find(query).to_list(length=1000)
        return [OrganizationInvitation(**doc) for doc in docs]

    async def accept_invitation(
        self,
        token: str,
        user_id: ObjectId
    ) -> Optional[OrganizationMember]:
        """Accept an invitation and join organization.

        Args:
            token: Invitation token
            user_id: User ID accepting invitation

        Returns:
            Created OrganizationMember if successful, None if invitation invalid
        """
        invitation = await self.get_invitation_by_token(token)

        if not invitation:
            return None

        # Validate invitation
        if invitation.status != InvitationStatus.PENDING:
            return None

        if invitation.expires_at < datetime.utcnow():
            # Mark as expired
            await self.db.organization_invitations.update_one(
                {"_id": invitation.id},
                {"$set": {"status": InvitationStatus.EXPIRED.value}}
            )
            return None

        # Create membership
        member = OrganizationMember(
            organization_id=invitation.organization_id,
            user_id=user_id,
            role=invitation.role,
            invited_by=invitation.invited_by,
            invited_at=invitation.invited_at,
            joined_at=datetime.utcnow(),
        )

        await self.db.organization_members.insert_one(
            member.model_dump(by_alias=True, exclude={"id"})
        )

        # Mark invitation as accepted
        await self.db.organization_invitations.update_one(
            {"_id": invitation.id},
            {"$set": {
                "status": InvitationStatus.ACCEPTED.value,
                "acceptedAt": datetime.utcnow()
            }}
        )

        # Log join
        await self.log_action(
            organization_id=invitation.organization_id,
            user_id=user_id,
            action=AuditAction.MEMBER_JOINED,
            resource_type="member",
            resource_id=str(user_id),
            metadata={"role": invitation.role},
        )

        return member

    async def revoke_invitation(
        self,
        invitation_id: ObjectId,
        revoked_by: ObjectId
    ) -> bool:
        """Revoke a pending invitation.

        Args:
            invitation_id: Invitation ID
            revoked_by: User ID revoking the invitation

        Returns:
            True if revoked, False if not found
        """
        result = await self.db.organization_invitations.update_one(
            {"_id": invitation_id, "status": InvitationStatus.PENDING.value},
            {"$set": {
                "status": InvitationStatus.REVOKED.value,
                "revokedAt": datetime.utcnow()
            }}
        )

        return result.modified_count > 0

    # ========== Audit Logging ==========

    async def log_action(
        self,
        organization_id: ObjectId,
        user_id: ObjectId,
        action: AuditAction,
        resource_type: str,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        metadata: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        """Log an action to the audit trail.

        Args:
            organization_id: Organization ID
            user_id: User performing action
            action: Type of action
            resource_type: Type of resource affected
            resource_id: ID of resource (optional)
            resource_name: Name of resource (optional)
            metadata: Additional context (optional)
            ip_address: IP address (optional)
            user_agent: User agent string (optional)

        Returns:
            Created AuditLog entry
        """
        # Fetch user email for snapshot
        user = await self.db.users.find_one({"_id": user_id})
        user_email = user["email"] if user else "unknown"

        log = AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            user_email=user_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=resource_name,
            metadata=metadata or {},
            ip_address=ip_address,
            user_agent=user_agent,
        )

        result = await self.db.audit_logs.insert_one(
            log.model_dump(by_alias=True, exclude={"id"})
        )
        log.id = result.inserted_id

        return log

    async def get_audit_logs(
        self,
        org_id: ObjectId,
        limit: int = 100,
        offset: int = 0,
        action: Optional[AuditAction] = None,
        user_id: Optional[ObjectId] = None
    ) -> List[AuditLog]:
        """Get audit logs for an organization.

        Args:
            org_id: Organization ID
            limit: Maximum number of logs to return
            offset: Number of logs to skip
            action: Filter by action type (optional)
            user_id: Filter by user (optional)

        Returns:
            List of audit logs (newest first)
        """
        query = {"organizationId": org_id}

        if action:
            query["action"] = action

        if user_id:
            query["userId"] = user_id

        docs = await self.db.audit_logs.find(query)\
            .sort("created_at", -1)\
            .skip(offset)\
            .limit(limit)\
            .to_list(length=limit)

        return [AuditLog(**doc) for doc in docs]

    # ========== Permission Checks ==========

    async def check_permission(
        self,
        org_id: ObjectId,
        user_id: ObjectId,
        required_role: OrganizationMemberRole
    ) -> bool:
        """Check if user has required role or higher in organization.

        Role hierarchy: OWNER > EDITOR > WRITER

        Args:
            org_id: Organization ID
            user_id: User ID
            required_role: Minimum required role

        Returns:
            True if user has permission, False otherwise
        """
        member = await self.get_member(org_id, user_id)

        if not member:
            return False

        # Role hierarchy check
        role_levels = {
            OrganizationMemberRole.WRITER: 1,
            OrganizationMemberRole.EDITOR: 2,
            OrganizationMemberRole.OWNER: 3,
        }

        user_level = role_levels.get(member.role, 0)
        required_level = role_levels.get(required_role, 0)

        return user_level >= required_level

    async def can_access_project(
        self,
        org_id: ObjectId,
        user_id: ObjectId,
        project_id: ObjectId
    ) -> bool:
        """Check if user can access a project in organization.

        OWNER and EDITOR can access all projects.
        WRITER can only access assigned projects.

        Args:
            org_id: Organization ID
            user_id: User ID
            project_id: Project ID

        Returns:
            True if user can access project, False otherwise
        """
        member = await self.get_member(org_id, user_id)

        if not member:
            return False

        # OWNER and EDITOR have access to all projects
        if member.role in [OrganizationMemberRole.OWNER, OrganizationMemberRole.EDITOR]:
            return True

        # WRITER only has access to assigned projects
        return project_id in member.assigned_project_ids
