# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for organization and team collaboration features.

Tests organization models, membership management, RBAC permissions,
invitation system, audit logging, and project access control.
"""
import pytest
from datetime import datetime, timedelta
from bson import ObjectId
from unittest.mock import AsyncMock, MagicMock, patch

from app.models.organization import (
    Organization,
    OrganizationMember,
    OrganizationInvitation,
    AuditLog,
    OrganizationMemberRole,
    InvitationStatus,
    AuditAction,
)
from app.services.organization_service import OrganizationService


# Mark all tests as requiring database
pytestmark = pytest.mark.asyncio


@pytest.fixture
async def org_service(db):
    """Create OrganizationService instance with test database."""
    service = OrganizationService()
    return service


@pytest.fixture
def owner_id():
    """Create owner user ID."""
    return ObjectId()


@pytest.fixture
def editor_id():
    """Create editor user ID."""
    return ObjectId()


@pytest.fixture
def writer_id():
    """Create writer user ID."""
    return ObjectId()


@pytest.fixture
def project_id():
    """Create project ID."""
    return ObjectId()


@pytest.fixture
async def test_org(db, org_service, owner_id):
    """Create a test organization."""
    org = await org_service.create_organization(
        name="Test Organization",
        slug="test-org",
        created_by=owner_id,
        plan="pro"
    )
    return org


@pytest.fixture
async def org_with_members(db, org_service, test_org, owner_id, editor_id, writer_id, project_id):
    """Create organization with multiple members."""
    # Add editor
    editor_member = OrganizationMember(
        organization_id=test_org.id,
        user_id=editor_id,
        role=OrganizationMemberRole.EDITOR,
        joined_at=datetime.utcnow(),
    )
    await db.organization_members.insert_one(editor_member.model_dump(by_alias=True, exclude={"id"}))
    
    # Add writer with project assignment
    writer_member = OrganizationMember(
        organization_id=test_org.id,
        user_id=writer_id,
        role=OrganizationMemberRole.WRITER,
        assigned_project_ids=[project_id],
        joined_at=datetime.utcnow(),
    )
    await db.organization_members.insert_one(writer_member.model_dump(by_alias=True, exclude={"id"}))
    
    return test_org


class TestOrganizationModels:
    """Test organization data models."""
    
    def test_organization_model_creation(self, owner_id):
        """Test Organization model creation with valid data."""
        org = Organization(
            name="Acme Corp",
            slug="acme-corp",
            plan="pro",
            created_by=owner_id,
        )
        
        assert org.name == "Acme Corp"
        assert org.slug == "acme-corp"
        assert org.plan == "pro"
        assert org.created_by == owner_id
        assert org.default_role == OrganizationMemberRole.WRITER
        assert org.stripe_customer_id is None
    
    def test_organization_member_model_creation(self, owner_id):
        """Test OrganizationMember model creation."""
        org_id = ObjectId()
        member = OrganizationMember(
            organization_id=org_id,
            user_id=owner_id,
            role=OrganizationMemberRole.OWNER,
        )
        
        assert member.organization_id == org_id
        assert member.user_id == owner_id
        assert member.role == OrganizationMemberRole.OWNER
        assert member.assigned_project_ids == []
        assert member.invited_by is None
    
    def test_organization_invitation_model(self, owner_id):
        """Test OrganizationInvitation model creation."""
        org_id = ObjectId()
        invitation = OrganizationInvitation(
            organization_id=org_id,
            email="newuser@example.com",
            role=OrganizationMemberRole.EDITOR,
            token="test-token-123",
            invited_by=owner_id,
        )
        
        assert invitation.email == "newuser@example.com"
        assert invitation.role == OrganizationMemberRole.EDITOR
        assert invitation.status == InvitationStatus.PENDING
        assert invitation.token == "test-token-123"
        # Check expiry is ~7 days from now
        expected_expiry = datetime.utcnow() + timedelta(days=7)
        assert abs((invitation.expires_at - expected_expiry).total_seconds()) < 5
    
    def test_audit_log_model(self, owner_id):
        """Test AuditLog model creation."""
        org_id = ObjectId()
        log = AuditLog(
            organization_id=org_id,
            user_id=owner_id,
            user_email="admin@example.com",
            action=AuditAction.PROJECT_CREATED,
            resource_type="project",
            resource_id="project123",
            resource_name="New Project",
            metadata={"description": "Test project"},
        )
        
        assert log.action == AuditAction.PROJECT_CREATED
        assert log.resource_type == "project"
        assert log.metadata == {"description": "Test project"}


class TestOrganizationService:
    """Test OrganizationService CRUD operations."""
    
    async def test_create_organization(self, db, org_service, owner_id):
        """Test creating a new organization."""
        org = await org_service.create_organization(
            name="New Company",
            slug="new-company",
            created_by=owner_id,
            plan="starter"
        )
        
        assert org.id is not None
        assert org.name == "New Company"
        assert org.slug == "new-company"
        assert org.plan == "starter"
        assert org.created_by == owner_id
        
        # Verify owner membership was created
        member = await org_service.get_member(org.id, owner_id)
        assert member is not None
        assert member.role == OrganizationMemberRole.OWNER
        
        # Verify audit log entry
        logs = await org_service.get_audit_logs(org.id, limit=1)
        assert len(logs) == 1
        assert logs[0].action == AuditAction.ORG_CREATED
    
    async def test_create_organization_duplicate_slug(self, db, org_service, owner_id, test_org):
        """Test creating organization with duplicate slug fails."""
        with pytest.raises(ValueError, match="slug 'test-org' already exists"):
            await org_service.create_organization(
                name="Duplicate",
                slug="test-org",  # Same as test_org
                created_by=owner_id,
            )
    
    async def test_get_organization(self, db, org_service, test_org):
        """Test getting organization by ID."""
        org = await org_service.get_organization(test_org.id)
        
        assert org is not None
        assert org.id == test_org.id
        assert org.name == "Test Organization"
    
    async def test_get_organization_by_slug(self, db, org_service, test_org):
        """Test getting organization by slug."""
        org = await org_service.get_organization_by_slug("test-org")
        
        assert org is not None
        assert org.slug == "test-org"
        assert org.name == "Test Organization"
    
    async def test_list_user_organizations(self, db, org_service, owner_id, test_org):
        """Test listing all organizations for a user."""
        # Create another organization
        org2 = await org_service.create_organization(
            name="Second Org",
            slug="second-org",
            created_by=owner_id,
        )
        
        orgs = await org_service.list_user_organizations(owner_id)
        
        assert len(orgs) == 2
        org_ids = [org.id for org in orgs]
        assert test_org.id in org_ids
        assert org2.id in org_ids
    
    async def test_update_organization(self, db, org_service, test_org, owner_id):
        """Test updating organization settings."""
        updated_org = await org_service.update_organization(
            test_org.id,
            owner_id,
            name="Updated Name",
            default_role=OrganizationMemberRole.EDITOR
        )
        
        assert updated_org is not None
        assert updated_org.name == "Updated Name"
        assert updated_org.default_role == OrganizationMemberRole.EDITOR
        
        # Verify audit log
        logs = await org_service.get_audit_logs(test_org.id, limit=10)
        update_logs = [log for log in logs if log.action == AuditAction.ORG_UPDATED]
        assert len(update_logs) == 1
    
    async def test_delete_organization(self, db, org_service, test_org, owner_id):
        """Test deleting organization cascades properly."""
        # Add some data to cascade
        member = OrganizationMember(
            organization_id=test_org.id,
            user_id=ObjectId(),
            role=OrganizationMemberRole.EDITOR,
        )
        await db.organization_members.insert_one(member.model_dump(by_alias=True, exclude={"id"}))
        
        # Delete organization
        success = await org_service.delete_organization(test_org.id, owner_id)
        assert success is True
        
        # Verify organization deleted
        org = await org_service.get_organization(test_org.id)
        assert org is None
        
        # Verify members deleted
        members = await org_service.list_members(test_org.id)
        assert len(members) == 0


class TestMembershipManagement:
    """Test organization membership operations."""
    
    async def test_get_member(self, db, org_service, org_with_members, owner_id):
        """Test getting member by org and user ID."""
        member = await org_service.get_member(org_with_members.id, owner_id)
        
        assert member is not None
        assert member.user_id == owner_id
        assert member.role == OrganizationMemberRole.OWNER
    
    async def test_list_members(self, db, org_service, org_with_members, owner_id, editor_id, writer_id):
        """Test listing all members of organization."""
        members = await org_service.list_members(org_with_members.id)
        
        assert len(members) == 3  # owner, editor, writer
        
        member_ids = [m.user_id for m in members]
        assert owner_id in member_ids
        assert editor_id in member_ids
        assert writer_id in member_ids
    
    async def test_update_member_role(self, db, org_service, org_with_members, editor_id, owner_id):
        """Test updating member role."""
        updated_member = await org_service.update_member_role(
            org_with_members.id,
            editor_id,
            OrganizationMemberRole.OWNER,
            owner_id
        )
        
        assert updated_member is not None
        assert updated_member.role == OrganizationMemberRole.OWNER
        
        # Verify audit log
        logs = await org_service.get_audit_logs(org_with_members.id, limit=10)
        role_change_logs = [log for log in logs if log.action == AuditAction.MEMBER_ROLE_CHANGED]
        assert len(role_change_logs) == 1
        assert role_change_logs[0].metadata["new_role"] == OrganizationMemberRole.OWNER
    
    async def test_remove_member(self, db, org_service, org_with_members, writer_id, owner_id):
        """Test removing member from organization."""
        success = await org_service.remove_member(
            org_with_members.id,
            writer_id,
            owner_id
        )
        
        assert success is True
        
        # Verify member removed
        member = await org_service.get_member(org_with_members.id, writer_id)
        assert member is None
        
        # Verify audit log
        logs = await org_service.get_audit_logs(org_with_members.id, limit=10)
        removal_logs = [log for log in logs if log.action == AuditAction.MEMBER_REMOVED]
        assert len(removal_logs) == 1
    
    async def test_assign_projects_to_member(self, db, org_service, org_with_members, writer_id, owner_id):
        """Test assigning projects to member."""
        new_project_ids = [ObjectId(), ObjectId()]
        
        updated_member = await org_service.assign_projects_to_member(
            org_with_members.id,
            writer_id,
            new_project_ids,
            owner_id
        )
        
        assert updated_member is not None
        assert len(updated_member.assigned_project_ids) == 2
        assert updated_member.assigned_project_ids == new_project_ids
        
        # Verify audit logs for each assignment
        logs = await org_service.get_audit_logs(org_with_members.id, limit=10)
        assignment_logs = [log for log in logs if log.action == AuditAction.PROJECT_MEMBER_ASSIGNED]
        assert len(assignment_logs) == 2


class TestInvitationSystem:
    """Test invitation creation and acceptance."""
    
    async def test_create_invitation(self, db, org_service, test_org, owner_id):
        """Test creating invitation."""
        invitation = await org_service.create_invitation(
            test_org.id,
            "newuser@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        
        assert invitation.id is not None
        assert invitation.email == "newuser@example.com"
        assert invitation.role == OrganizationMemberRole.EDITOR
        assert invitation.status == InvitationStatus.PENDING
        assert len(invitation.token) > 20  # Secure token
        
        # Verify audit log
        logs = await org_service.get_audit_logs(test_org.id, limit=10)
        invite_logs = [log for log in logs if log.action == AuditAction.MEMBER_INVITED]
        assert len(invite_logs) == 1
    
    async def test_create_invitation_duplicate_member(self, db, org_service, test_org, owner_id):
        """Test creating invitation for existing member fails."""
        # Create user with same email as owner
        await db.users.insert_one({
            "_id": owner_id,
            "email": "owner@example.com",
        })
        
        with pytest.raises(ValueError, match="already a member"):
            await org_service.create_invitation(
                test_org.id,
                "owner@example.com",
                OrganizationMemberRole.EDITOR,
                owner_id
            )
    
    async def test_create_invitation_duplicate_pending(self, db, org_service, test_org, owner_id):
        """Test creating duplicate pending invitation fails."""
        # Create first invitation
        await org_service.create_invitation(
            test_org.id,
            "test@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        
        # Try to create duplicate
        with pytest.raises(ValueError, match="Pending invitation already exists"):
            await org_service.create_invitation(
                test_org.id,
                "test@example.com",
                OrganizationMemberRole.WRITER,
                owner_id
            )
    
    async def test_get_invitation_by_token(self, db, org_service, test_org, owner_id):
        """Test getting invitation by token."""
        invitation = await org_service.create_invitation(
            test_org.id,
            "test@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        
        found = await org_service.get_invitation_by_token(invitation.token)
        
        assert found is not None
        assert found.id == invitation.id
        assert found.email == invitation.email
    
    async def test_list_invitations(self, db, org_service, test_org, owner_id):
        """Test listing invitations."""
        # Create multiple invitations
        await org_service.create_invitation(
            test_org.id,
            "user1@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        await org_service.create_invitation(
            test_org.id,
            "user2@example.com",
            OrganizationMemberRole.WRITER,
            owner_id
        )
        
        invitations = await org_service.list_invitations(test_org.id)
        
        assert len(invitations) == 2
        emails = [inv.email for inv in invitations]
        assert "user1@example.com" in emails
        assert "user2@example.com" in emails
    
    async def test_accept_invitation(self, db, org_service, test_org, owner_id):
        """Test accepting invitation."""
        invitation = await org_service.create_invitation(
            test_org.id,
            "newmember@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        
        new_user_id = ObjectId()
        member = await org_service.accept_invitation(invitation.token, new_user_id)
        
        assert member is not None
        assert member.user_id == new_user_id
        assert member.role == OrganizationMemberRole.EDITOR
        assert member.organization_id == test_org.id
        
        # Verify invitation marked as accepted
        updated_inv = await org_service.get_invitation_by_token(invitation.token)
        assert updated_inv.status == InvitationStatus.ACCEPTED
        assert updated_inv.accepted_at is not None
        
        # Verify audit log
        logs = await org_service.get_audit_logs(test_org.id, limit=10)
        join_logs = [log for log in logs if log.action == AuditAction.MEMBER_JOINED]
        assert len(join_logs) == 1
    
    async def test_accept_invitation_expired(self, db, org_service, test_org, owner_id):
        """Test accepting expired invitation fails."""
        invitation = await org_service.create_invitation(
            test_org.id,
            "test@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        
        # Manually expire invitation
        await db.organization_invitations.update_one(
            {"_id": invitation.id},
            {"$set": {"expires_at": datetime.utcnow() - timedelta(days=1)}}
        )
        
        new_user_id = ObjectId()
        member = await org_service.accept_invitation(invitation.token, new_user_id)
        
        assert member is None
        
        # Verify invitation marked as expired
        updated_inv = await org_service.get_invitation_by_token(invitation.token)
        assert updated_inv.status == InvitationStatus.EXPIRED
    
    async def test_revoke_invitation(self, db, org_service, test_org, owner_id):
        """Test revoking invitation."""
        invitation = await org_service.create_invitation(
            test_org.id,
            "test@example.com",
            OrganizationMemberRole.EDITOR,
            owner_id
        )
        
        success = await org_service.revoke_invitation(invitation.id, owner_id)
        
        assert success is True
        
        # Verify invitation status
        updated_inv = await org_service.get_invitation_by_token(invitation.token)
        assert updated_inv.status == InvitationStatus.REVOKED
        assert updated_inv.revoked_at is not None


class TestAuditLogging:
    """Test audit logging functionality."""
    
    async def test_log_action(self, db, org_service, test_org, owner_id):
        """Test logging an action."""
        # Create user for email lookup
        await db.users.insert_one({
            "_id": owner_id,
            "email": "admin@example.com",
        })
        
        log = await org_service.log_action(
            organization_id=test_org.id,
            user_id=owner_id,
            action=AuditAction.PROJECT_CREATED,
            resource_type="project",
            resource_id="proj123",
            resource_name="Test Project",
            metadata={"description": "Test"},
            ip_address="192.168.1.1",
        )
        
        assert log.id is not None
        assert log.user_email == "admin@example.com"
        assert log.action == AuditAction.PROJECT_CREATED
        assert log.resource_type == "project"
        assert log.ip_address == "192.168.1.1"
    
    async def test_get_audit_logs(self, db, org_service, test_org, owner_id):
        """Test retrieving audit logs."""
        # Create user
        await db.users.insert_one({
            "_id": owner_id,
            "email": "admin@example.com",
        })
        
        # Create multiple log entries
        for i in range(5):
            await org_service.log_action(
                organization_id=test_org.id,
                user_id=owner_id,
                action=AuditAction.PROJECT_CREATED,
                resource_type="project",
                resource_id=f"proj{i}",
            )
        
        logs = await org_service.get_audit_logs(test_org.id, limit=10)
        
        # Should include creation log + 5 project logs
        assert len(logs) >= 5
        
        # Verify sorted by newest first
        for i in range(len(logs) - 1):
            assert logs[i].created_at >= logs[i + 1].created_at
    
    async def test_get_audit_logs_filtered(self, db, org_service, test_org, owner_id, editor_id):
        """Test filtering audit logs."""
        # Create users
        await db.users.insert_one({"_id": owner_id, "email": "owner@example.com"})
        await db.users.insert_one({"_id": editor_id, "email": "editor@example.com"})
        
        # Create logs from different users
        await org_service.log_action(
            organization_id=test_org.id,
            user_id=owner_id,
            action=AuditAction.PROJECT_CREATED,
            resource_type="project",
        )
        await org_service.log_action(
            organization_id=test_org.id,
            user_id=editor_id,
            action=AuditAction.POST_CREATED,
            resource_type="post",
        )
        
        # Filter by user
        owner_logs = await org_service.get_audit_logs(test_org.id, user_id=owner_id)
        assert all(log.user_id == owner_id for log in owner_logs)
        
        # Filter by action
        project_logs = await org_service.get_audit_logs(
            test_org.id,
            action=AuditAction.PROJECT_CREATED
        )
        assert all(log.action == AuditAction.PROJECT_CREATED for log in project_logs)


class TestPermissionChecks:
    """Test RBAC permission checking logic."""
    
    async def test_check_permission_owner(self, db, org_service, org_with_members, owner_id):
        """Test owner has all permissions."""
        # Owner should have OWNER permission
        assert await org_service.check_permission(
            org_with_members.id,
            owner_id,
            OrganizationMemberRole.OWNER
        ) is True
        
        # Owner should have EDITOR permission (higher role)
        assert await org_service.check_permission(
            org_with_members.id,
            owner_id,
            OrganizationMemberRole.EDITOR
        ) is True
        
        # Owner should have WRITER permission (higher role)
        assert await org_service.check_permission(
            org_with_members.id,
            owner_id,
            OrganizationMemberRole.WRITER
        ) is True
    
    async def test_check_permission_editor(self, db, org_service, org_with_members, editor_id):
        """Test editor permissions."""
        # Editor should NOT have OWNER permission
        assert await org_service.check_permission(
            org_with_members.id,
            editor_id,
            OrganizationMemberRole.OWNER
        ) is False
        
        # Editor should have EDITOR permission
        assert await org_service.check_permission(
            org_with_members.id,
            editor_id,
            OrganizationMemberRole.EDITOR
        ) is True
        
        # Editor should have WRITER permission (higher role)
        assert await org_service.check_permission(
            org_with_members.id,
            editor_id,
            OrganizationMemberRole.WRITER
        ) is True
    
    async def test_check_permission_writer(self, db, org_service, org_with_members, writer_id):
        """Test writer permissions."""
        # Writer should NOT have OWNER permission
        assert await org_service.check_permission(
            org_with_members.id,
            writer_id,
            OrganizationMemberRole.OWNER
        ) is False
        
        # Writer should NOT have EDITOR permission
        assert await org_service.check_permission(
            org_with_members.id,
            writer_id,
            OrganizationMemberRole.EDITOR
        ) is False
        
        # Writer should have WRITER permission
        assert await org_service.check_permission(
            org_with_members.id,
            writer_id,
            OrganizationMemberRole.WRITER
        ) is True
    
    async def test_check_permission_non_member(self, db, org_service, org_with_members):
        """Test non-member has no permissions."""
        non_member_id = ObjectId()
        
        assert await org_service.check_permission(
            org_with_members.id,
            non_member_id,
            OrganizationMemberRole.WRITER
        ) is False
    
    async def test_can_access_project_owner(self, db, org_service, org_with_members, owner_id, project_id):
        """Test owner can access all projects."""
        can_access = await org_service.can_access_project(
            org_with_members.id,
            owner_id,
            project_id
        )
        
        assert can_access is True
        
        # Owner can access unassigned projects too
        other_project = ObjectId()
        can_access_other = await org_service.can_access_project(
            org_with_members.id,
            owner_id,
            other_project
        )
        
        assert can_access_other is True
    
    async def test_can_access_project_editor(self, db, org_service, org_with_members, editor_id, project_id):
        """Test editor can access all projects."""
        can_access = await org_service.can_access_project(
            org_with_members.id,
            editor_id,
            project_id
        )
        
        assert can_access is True
        
        # Editor can access any project
        other_project = ObjectId()
        can_access_other = await org_service.can_access_project(
            org_with_members.id,
            editor_id,
            other_project
        )
        
        assert can_access_other is True
    
    async def test_can_access_project_writer_assigned(self, db, org_service, org_with_members, writer_id, project_id):
        """Test writer can access assigned projects."""
        can_access = await org_service.can_access_project(
            org_with_members.id,
            writer_id,
            project_id
        )
        
        assert can_access is True
    
    async def test_can_access_project_writer_not_assigned(self, db, org_service, org_with_members, writer_id):
        """Test writer cannot access non-assigned projects."""
        other_project = ObjectId()
        can_access = await org_service.can_access_project(
            org_with_members.id,
            writer_id,
            other_project
        )
        
        assert can_access is False
    
    async def test_can_access_project_non_member(self, db, org_service, org_with_members, project_id):
        """Test non-member cannot access projects."""
        non_member_id = ObjectId()
        can_access = await org_service.can_access_project(
            org_with_members.id,
            non_member_id,
            project_id
        )
        
        assert can_access is False
