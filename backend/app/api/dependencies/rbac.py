# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""RBAC (Role-Based Access Control) decorators and dependencies for FastAPI."""
from functools import wraps
from typing import Optional, Callable
from fastapi import Depends, HTTPException, status
from bson import ObjectId

from app.models.organization import OrganizationMemberRole
from app.services.organization_service import OrganizationService
from app.models.user import User


class PermissionChecker:
    """Dependency class for checking organization permissions in FastAPI routes."""
    
    def __init__(
        self,
        required_role: Optional[OrganizationMemberRole] = None,
        check_project_access: bool = False
    ):
        """Initialize permission checker.
        
        Args:
            required_role: Minimum required role (None = any member)
            check_project_access: Whether to check project-specific access
        """
        self.required_role = required_role
        self.check_project_access = check_project_access
    
    async def __call__(
        self,
        org_id: str,
        current_user: User = Depends(get_current_user),  # type: ignore
        project_id: Optional[str] = None
    ):
        """Check if user has required permissions.
        
        Args:
            org_id: Organization ID from path parameter
            current_user: Current authenticated user
            project_id: Project ID from path parameter (optional)
            
        Raises:
            HTTPException: If user doesn't have permission
            
        Returns:
            Tuple of (org_service, org_object_id, member)
        """
        org_service = OrganizationService()
        
        try:
            org_object_id = ObjectId(org_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid organization ID format"
            )
        
        # Check if user is member of organization
        member = await org_service.get_member(org_object_id, current_user.id)
        
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this organization"
            )
        
        # Check required role if specified
        if self.required_role:
            has_permission = await org_service.check_permission(
                org_object_id,
                current_user.id,
                self.required_role
            )
            
            if not has_permission:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"You must be a {self.required_role.value} or higher to perform this action"
                )
        
        # Check project access if required
        if self.check_project_access and project_id:
            try:
                project_object_id = ObjectId(project_id)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid project ID format"
                )
            
            can_access = await org_service.can_access_project(
                org_object_id,
                current_user.id,
                project_object_id
            )
            
            if not can_access:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You don't have access to this project"
                )
        
        return org_service, org_object_id, member


# Common permission dependency instances

# Any organization member
require_member = PermissionChecker()

# Organization editor or owner (can manage projects/posts)
require_editor = PermissionChecker(required_role=OrganizationMemberRole.EDITOR)

# Organization owner (full admin access)
require_owner = PermissionChecker(required_role=OrganizationMemberRole.OWNER)

# Project access check (respects role-based project assignments)
require_project_access = PermissionChecker(check_project_access=True)


def require_role(role: OrganizationMemberRole):
    """Decorator factory for requiring specific organization role.
    
    Usage:
        @require_role(OrganizationMemberRole.EDITOR)
        async def my_endpoint(org_id: str, current_user: User = Depends(get_current_user)):
            ...
    
    Args:
        role: Minimum required role
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract org_id and current_user from kwargs
            org_id = kwargs.get("org_id")
            current_user = kwargs.get("current_user")
            
            if not org_id or not current_user:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Missing org_id or current_user in route parameters"
                )
            
            # Check permission
            org_service = OrganizationService()
            
            try:
                org_object_id = ObjectId(org_id)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid organization ID format"
                )
            
            has_permission = await org_service.check_permission(
                org_object_id,
                current_user.id,
                role
            )
            
            if not has_permission:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"You must be a {role.value} or higher to perform this action"
                )
            
            # Call original function
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


async def get_user_organizations(current_user: User = Depends(get_current_user)):  # type: ignore
    """Dependency to get all organizations for current user.
    
    Usage:
        async def my_endpoint(
            orgs: list[Organization] = Depends(get_user_organizations)
        ):
            ...
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        List of organizations user belongs to
    """
    org_service = OrganizationService()
    return await org_service.list_user_organizations(current_user.id)


async def get_organization_member(
    org_id: str,
    current_user: User = Depends(get_current_user)  # type: ignore
):
    """Dependency to get current user's membership in an organization.
    
    Usage:
        async def my_endpoint(
            member: OrganizationMember = Depends(get_organization_member)
        ):
            ...
    
    Args:
        org_id: Organization ID from path parameter
        current_user: Current authenticated user
        
    Returns:
        OrganizationMember for current user
        
    Raises:
        HTTPException: If user is not a member
    """
    org_service = OrganizationService()
    
    try:
        org_object_id = ObjectId(org_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid organization ID format"
        )
    
    member = await org_service.get_member(org_object_id, current_user.id)
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization"
        )
    
    return member


# Import get_current_user from auth dependencies
from app.api.deps import get_current_user
