import React, { useState, useEffect } from 'react';
import { useOrganization } from '../../contexts/OrganizationContext';
import apiClient from '../../services/apiClient';
import { Users, Settings, Clock, CreditCard } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';

interface TabProps {
  label: string;
  icon: React.ReactNode;
  path: string;
  isActive: boolean;
}

const Tab: React.FC<TabProps> = ({ label, icon, path, isActive }) => (
  <Link
    to={path}
    className={`flex items-center gap-2 px-4 py-2 font-medium transition-colors ${
      isActive
        ? 'text-blue-600 dark:text-blue-500 border-b-2 border-blue-600 dark:border-blue-500'
        : 'text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-neutral-200'
    }`}
  >
    {icon}
    <span>{label}</span>
  </Link>
);

const OrganizationSettingsPage: React.FC = () => {
  const { currentOrganization, refreshOrganizations } = useOrganization();
  const location = useLocation();
  const [name, setName] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState(false);

  useEffect(() => {
    if (currentOrganization) {
      setName(currentOrganization.name);
    }
  }, [currentOrganization]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentOrganization) return;

    setIsSaving(true);
    setSaveError(null);
    setSaveSuccess(false);

    try {
      await apiClient.patch(`/api/v1/organizations/${currentOrganization.id}`, {
        name: name.trim(),
      });

      setSaveSuccess(true);
      await refreshOrganizations();

      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err) {
      const error = err as any;
      setSaveError(error.response?.data?.detail?.message || 'Failed to update organization');
    } finally {
      setIsSaving(false);
    }
  };

  if (!currentOrganization) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-neutral-600 dark:text-neutral-400">Loading organization...</div>
      </div>
    );
  }

  const currentPath = location.pathname;
  const isGeneralTab = currentPath === '/organizations/settings' || currentPath === '/organizations/settings/general';
  const isMembersTab = currentPath === '/organizations/settings/members';
  const isActivityTab = currentPath === '/organizations/settings/activity';

  return (
    <div className="max-w-5xl mx-auto px-4 py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-neutral-900 dark:text-white mb-2">Organization Settings</h1>
        <p className="text-neutral-600 dark:text-neutral-400">Manage your organization settings and team members</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-4 border-b border-neutral-200 dark:border-neutral-700 mb-6">
        <Tab
          label="General"
          icon={<Settings className="h-4 w-4" />}
          path="/organizations/settings/general"
          isActive={isGeneralTab}
        />
        <Tab
          label="Members"
          icon={<Users className="h-4 w-4" />}
          path="/organizations/settings/members"
          isActive={isMembersTab}
        />
        <Tab
          label="Billing"
          icon={<CreditCard className="h-4 w-4" />}
          path={`/organizations/${currentOrganization.id}/billing`}
          isActive={false}
        />
        <Tab
          label="Activity"
          icon={<Clock className="h-4 w-4" />}
          path="/organizations/settings/activity"
          isActive={isActivityTab}
        />
      </div>

      {/* General Settings */}
      {isGeneralTab && (
        <div className="bg-white dark:bg-neutral-800 rounded-lg p-6 border border-neutral-200 dark:border-neutral-700">
          <h2 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4">General Settings</h2>

          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label htmlFor="orgName" className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                Organization Name
              </label>
              <input
                type="text"
                id="orgName"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-4 py-2 bg-white dark:bg-neutral-900 border border-neutral-300 dark:border-neutral-700 rounded-lg text-neutral-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Enter organization name"
                required
                minLength={1}
                maxLength={100}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                Organization Slug
              </label>
              <div className="px-4 py-2 bg-neutral-50 dark:bg-neutral-900 border border-neutral-300 dark:border-neutral-700 rounded-lg text-neutral-600 dark:text-neutral-400">
                {currentOrganization.slug}
              </div>
              <p className="text-sm text-neutral-500 dark:text-neutral-500 mt-1">Slug cannot be changed</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                Plan
              </label>
              <div className="px-4 py-2 bg-neutral-50 dark:bg-neutral-900 border border-neutral-300 dark:border-neutral-700 rounded-lg text-neutral-600 dark:text-neutral-400 capitalize">
                {currentOrganization.plan}
              </div>
            </div>

            {saveError && (
              <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-500/50 rounded-lg text-red-600 dark:text-red-400 text-sm">
                {saveError}
              </div>
            )}

            {saveSuccess && (
              <div className="p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-500/50 rounded-lg text-green-600 dark:text-green-400 text-sm">
                Organization updated successfully
              </div>
            )}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={isSaving || name.trim() === currentOrganization.name}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-neutral-300 dark:disabled:bg-neutral-700 disabled:text-neutral-500 dark:disabled:text-neutral-400 text-white rounded-lg font-medium transition-colors"
              >
                {isSaving ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};

export default OrganizationSettingsPage;
