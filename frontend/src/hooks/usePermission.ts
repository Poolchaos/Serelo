import { useOrganization } from '../contexts/OrganizationContext';

type Role = 'owner' | 'editor' | 'writer';

const roleHierarchy: Record<Role, number> = {
  owner: 3,
  editor: 2,
  writer: 1,
};

export const usePermission = () => {
  const { currentMembership } = useOrganization();

  const hasRole = (role: Role): boolean => {
    if (!currentMembership) return false;
    return currentMembership.role === role;
  };

  const hasMinRole = (minRole: Role): boolean => {
    if (!currentMembership) return false;
    const userRoleLevel = roleHierarchy[currentMembership.role];
    const requiredRoleLevel = roleHierarchy[minRole];
    return userRoleLevel >= requiredRoleLevel;
  };

  const hasAnyRole = (roles: Role[]): boolean => {
    if (!currentMembership) return false;
    return roles.includes(currentMembership.role);
  };

  const canManageMembers = (): boolean => {
    return hasRole('owner');
  };

  const canEditProjects = (): boolean => {
    return hasMinRole('editor');
  };

  const canAccessProject = (projectId: string): boolean => {
    if (!currentMembership) return false;

    // Owners and editors can access all projects
    if (hasMinRole('editor')) return true;

    // Writers can only access assigned projects
    return currentMembership.assignedProjectIds.includes(projectId);
  };

  const canManageOrganization = (): boolean => {
    return hasRole('owner');
  };

  return {
    role: currentMembership?.role,
    hasRole,
    hasMinRole,
    hasAnyRole,
    canManageMembers,
    canEditProjects,
    canAccessProject,
    canManageOrganization,
  };
};
