import React, { ReactNode } from 'react';
import { usePermission } from '../../hooks/usePermission';
import { Lock } from 'lucide-react';

type Role = 'owner' | 'editor' | 'writer';

interface PermissionGuardProps {
  children: ReactNode;
  minRole?: Role;
  allowedRoles?: Role[];
  requiresRole?: Role;
  fallback?: ReactNode;
  showLockIcon?: boolean;
}

export const PermissionGuard: React.FC<PermissionGuardProps> = ({
  children,
  minRole,
  allowedRoles,
  requiresRole,
  fallback,
  showLockIcon = false,
}) => {
  const { hasMinRole, hasAnyRole, hasRole } = usePermission();

  let hasPermission = false;

  if (requiresRole) {
    hasPermission = hasRole(requiresRole);
  } else if (minRole) {
    hasPermission = hasMinRole(minRole);
  } else if (allowedRoles) {
    hasPermission = hasAnyRole(allowedRoles);
  }

  if (!hasPermission) {
    if (fallback) {
      return <>{fallback}</>;
    }

    if (showLockIcon) {
      return (
        <div className="flex items-center gap-2 text-gray-400">
          <Lock className="h-4 w-4" />
          <span className="text-sm">Insufficient permissions</span>
        </div>
      );
    }

    return null;
  }

  return <>{children}</>;
};

export default PermissionGuard;
