import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import apiClient from '../services/apiClient';
import { useAuth } from '../hooks/useAuth';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'OrganizationContext' });

interface Organization {
  id: string;
  name: string;
  slug: string;
  plan: string;
  defaultRole: 'owner' | 'editor' | 'writer';
  createdBy: string;
  createdAt: string;
  updatedAt: string;
}

interface OrganizationMember {
  id: string;
  organizationId: string;
  userId: string;
  role: 'owner' | 'editor' | 'writer';
  assignedProjectIds: string[];
  joinedAt: string;
}

interface OrganizationContextType {
  currentOrganization: Organization | null;
  organizations: Organization[];
  currentMembership: OrganizationMember | null;
  isLoading: boolean;
  error: string | null;
  switchOrganization: (orgId: string) => void;
  refreshOrganizations: () => Promise<void>;
}

const OrganizationContext = createContext<OrganizationContextType | undefined>(undefined);

export const OrganizationProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [currentOrganization, setCurrentOrganization] = useState<Organization | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [currentMembership, setCurrentMembership] = useState<OrganizationMember | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOrganizations = async (selectOrgId?: string) => {
    try {
      log.debug('Fetching organizations...');
      setIsLoading(true);
      setError(null);

      const response = await apiClient.get('/organizations');
      log.debug('API response', { data: response.data });
      const orgs = Array.isArray(response.data) ? response.data : (response.data.organizations || []);
      log.debug('Organizations loaded', { count: orgs.length });
      setOrganizations(orgs);

      // Get stored organization ID or use first one, or use provided ID
      const storedOrgId = localStorage.getItem('currentOrganizationId');
      const selectedOrg = selectOrgId
        ? orgs.find((org: Organization) => org.id === selectOrgId) || orgs[0]
        : storedOrgId
        ? orgs.find((org: Organization) => org.id === storedOrgId) || orgs[0]
        : orgs[0];

      if (selectedOrg) {
        setCurrentOrganization(selectedOrg);
        localStorage.setItem('currentOrganizationId', selectedOrg.id);

        // Fetch current user's membership for this org (non-blocking)
        try {
          const membershipResponse = await apiClient.get(
            `/organizations/${selectedOrg.id}/members/me`
          );
          setCurrentMembership(membershipResponse.data);
        } catch (membershipErr) {
          console.error('[OrganizationContext] Failed to fetch membership:', membershipErr);
          // Don't fail the entire organization load if membership fetch fails
        }
      }
    } catch (err) {
      console.error('[OrganizationContext] Failed to fetch organizations:', err);
      const error = err as any;
      setError(error.response?.data?.detail?.message || 'Failed to load organizations');
    } finally {
      setIsLoading(false);
    }
  };

  const switchOrganization = async (orgId: string) => {
    const org = organizations.find(o => o.id === orgId);
    if (org) {
      setCurrentOrganization(org);
      localStorage.setItem('currentOrganizationId', orgId);

      // Fetch membership for new org
      try {
        const membershipResponse = await apiClient.get(
          `/organizations/${orgId}/members/me`
        );
        setCurrentMembership(membershipResponse.data);
      } catch (err) {
        console.error('Failed to fetch membership:', err);
      }
    }
  };

  useEffect(() => {
    // Only fetch organizations when authentication is complete and user is authenticated
    if (!authLoading && isAuthenticated) {
      log.info('Authentication complete, fetching organizations');
      fetchOrganizations();
    } else if (!authLoading && !isAuthenticated) {
      // Auth complete but not authenticated - reset state
      log.debug('Not authenticated, resetting state');
      setOrganizations([]);
      setCurrentOrganization(null);
      setCurrentMembership(null);
      setIsLoading(false);
    }
  }, [authLoading, isAuthenticated]);

  return (
    <OrganizationContext.Provider
      value={{
        currentOrganization,
        organizations,
        currentMembership,
        isLoading,
        error,
        switchOrganization,
        refreshOrganizations: fetchOrganizations,
      }}
    >
      {children}
    </OrganizationContext.Provider>
  );
};

export const useOrganization = () => {
  const context = useContext(OrganizationContext);
  if (!context) {
    throw new Error('useOrganization must be used within an OrganizationProvider');
  }
  return context;
};
