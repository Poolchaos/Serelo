import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import apiClient from '../services/apiClient';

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
  const [currentOrganization, setCurrentOrganization] = useState<Organization | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [currentMembership, setCurrentMembership] = useState<OrganizationMember | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOrganizations = async () => {
    try {
      setIsLoading(true);
      setError(null);

      const response = await apiClient.get('/api/v1/organizations');
      const orgs = response.data.organizations || [];
      setOrganizations(orgs);

      // Get stored organization ID or use first one
      const storedOrgId = localStorage.getItem('currentOrganizationId');
      const selectedOrg = storedOrgId
        ? orgs.find((org: Organization) => org.id === storedOrgId)
        : orgs[0];

      if (selectedOrg) {
        setCurrentOrganization(selectedOrg);
        localStorage.setItem('currentOrganizationId', selectedOrg.id);

        // Fetch current user's membership for this org
        const membershipResponse = await apiClient.get(
          `/api/v1/organizations/${selectedOrg.id}/members/me`
        );
        setCurrentMembership(membershipResponse.data);
      }
    } catch (err) {
      console.error('Failed to fetch organizations:', err);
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
          `/api/v1/organizations/${orgId}/members/me`
        );
        setCurrentMembership(membershipResponse.data);
      } catch (err) {
        console.error('Failed to fetch membership:', err);
      }
    }
  };

  useEffect(() => {
    fetchOrganizations();
  }, []);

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
