/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useState, useEffect } from 'react';
import { Plus, Edit2, Trash2, Users, CheckCircle } from 'lucide-react';
import toast from 'react-hot-toast';
import { Skeleton } from '../components/common/Skeleton';
import {
  listPublishingProfiles,
  createPublishingProfile,
  updatePublishingProfile,
  deletePublishingProfile,
  PublishingProfile,
  PublishingProfileCreate,
} from '../services/publishingProfileService';
import { listConnectedAccounts, ConnectedAccount } from '../services/socialMediaService';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'PublishingProfilesPage' });

const PublishingProfilesPage: React.FC = () => {
  const [profiles, setProfiles] = useState<PublishingProfile[]>([]);
  const [availableAccounts, setAvailableAccounts] = useState<ConnectedAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingProfile, setEditingProfile] = useState<PublishingProfile | null>(null);

  // Form state
  const [formName, setFormName] = useState('');
  const [formDescription, setFormDescription] = useState('');
  const [selectedAccountIds, setSelectedAccountIds] = useState<string[]>([]);
  const [formIsDefault, setFormIsDefault] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [profilesData, accountsData] = await Promise.all([
        listPublishingProfiles(),
        listConnectedAccounts(),
      ]);

      setProfiles(profilesData);
      setAvailableAccounts(accountsData.accounts);
    } catch (error) {
      log.error('Error loading data', { error });
      toast.error('Failed to load publishing profiles');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProfile = () => {
    resetForm();
    setShowCreateModal(true);
  };

  const handleEditProfile = (profile: PublishingProfile) => {
    setFormName(profile.name);
    setFormDescription(profile.description || '');
    setSelectedAccountIds(profile.accountIds);
    setFormIsDefault(profile.isDefault);
    setEditingProfile(profile);
    setShowCreateModal(true);
  };

  const handleDeleteProfile = async (profileId: string) => {
    if (!confirm('Are you sure you want to delete this profile?')) {
      return;
    }

    try {
      await deletePublishingProfile(profileId);
      toast.success('Profile deleted successfully');
      loadData();
    } catch (error) {
      log.error('Error deleting profile', { error, profileId });
      toast.error('Failed to delete profile');
    }
  };

  const handleSaveProfile = async () => {
    if (!formName.trim()) {
      toast.error('Profile name is required');
      return;
    }

    if (selectedAccountIds.length === 0) {
      toast.error('Please select at least one account');
      return;
    }

    try {
      const profileData: PublishingProfileCreate = {
        name: formName.trim(),
        description: formDescription.trim() || undefined,
        accountIds: selectedAccountIds,
        isDefault: formIsDefault,
      };

      if (editingProfile) {
        await updatePublishingProfile(editingProfile.id, profileData);
        toast.success('Profile updated successfully');
      } else {
        await createPublishingProfile(profileData);
        toast.success('Profile created successfully');
      }

      setShowCreateModal(false);
      loadData();
      resetForm();
    } catch (error) {
      log.error('Error saving profile', { error });
      toast.error('Failed to save profile');
    }
  };

  const resetForm = () => {
    setFormName('');
    setFormDescription('');
    setSelectedAccountIds([]);
    setFormIsDefault(false);
    setEditingProfile(null);
  };

  const toggleAccountSelection = (accountId: string) => {
    setSelectedAccountIds((prev) =>
      prev.includes(accountId)
        ? prev.filter((id) => id !== accountId)
        : [...prev, accountId]
    );
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header Skeleton */}
        <div className="flex justify-between items-center mb-8">
          <div className="flex-1">
            <Skeleton className="h-9 w-64 mb-2" />
            <Skeleton className="h-5 w-96" />
          </div>
          <Skeleton className="h-10 w-40" />
        </div>

        {/* Profiles List Skeleton */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="bg-white rounded-lg border border-gray-200 p-6">
              <div className="space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <Skeleton className="h-6 w-3/4 mb-2" />
                    <Skeleton className="h-4 w-full" />
                  </div>
                  <Skeleton className="h-8 w-8 rounded" />
                </div>
                <div className="border-t border-gray-100 pt-4 space-y-2">
                  <Skeleton className="h-10 w-full" />
                  <Skeleton className="h-10 w-full" />
                </div>
                <div className="flex gap-2 pt-4 border-t border-gray-100">
                  <Skeleton className="h-9 flex-1" />
                  <Skeleton className="h-9 flex-1" />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Publishing Profiles</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-2">
            Group your social accounts for easy batch publishing
          </p>
        </div>
        <button
          onClick={handleCreateProfile}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 text-white rounded-lg transition-colors"
        >
          <Plus className="w-5 h-5" />
          Create Profile
        </button>
      </div>

      {/* Profiles List */}
      {profiles.length === 0 ? (
        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-12 text-center">
          <Users className="w-16 h-16 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">No publishing profiles yet</h3>
          <p className="text-gray-600 dark:text-gray-400 mb-6">
            Create your first profile to group social accounts for batch publishing
          </p>
          <button
            onClick={handleCreateProfile}
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 text-white rounded-lg transition-colors"
          >
            <Plus className="w-5 h-5" />
            Create Your First Profile
          </button>
        </div>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {profiles.map((profile) => (
            <div
              key={profile.id}
              className="bg-white rounded-lg border border-gray-200 p-6 hover:shadow-lg transition-shadow"
            >
              <div className="flex justify-between items-start mb-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="text-lg font-semibold text-gray-900">{profile.name}</h3>
                    {profile.isDefault && (
                      <span title="Default profile">
                      <CheckCircle className="w-5 h-5 text-green-600" />
                    </span>
                    )}
                  </div>
                  {profile.description && (
                    <p className="text-sm text-gray-600">{profile.description}</p>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleEditProfile(profile)}
                    className="p-1 text-gray-500 hover:text-blue-600"
                    title="Edit profile"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDeleteProfile(profile.id)}
                    className="p-1 text-gray-500 hover:text-red-600"
                    title="Delete profile"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="space-y-2">
                <div className="text-sm text-gray-600">
                  <strong>{profile.accounts.length}</strong> account{profile.accounts.length !== 1 ? 's' : ''}
                </div>
                <div className="flex flex-wrap gap-2">
                  {profile.accounts.slice(0, 3).map((account) => (
                    <div
                      key={account.id}
                      className="flex items-center gap-2 px-3 py-1 bg-gray-100 rounded-full text-sm"
                    >
                      {account.profile_image_url && (
                        <img
                          src={account.profile_image_url}
                          alt={account.account_name}
                          className="w-5 h-5 rounded-full"
                        />
                      )}
                      <span className="text-gray-700">{account.account_name}</span>
                    </div>
                  ))}
                  {profile.accounts.length > 3 && (
                    <div className="px-3 py-1 bg-gray-100 rounded-full text-sm text-gray-600">
                      +{profile.accounts.length - 3} more
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create/Edit Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900">
                {editingProfile ? 'Edit Profile' : 'Create Profile'}
              </h2>
            </div>

            <div className="p-6 space-y-6">
              {/* Profile Name */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Profile Name *
                </label>
                <input
                  type="text"
                  value={formName}
                  onChange={(e) => setFormName(e.target.value)}
                  placeholder="e.g., All Social Media, LinkedIn Only"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  maxLength={100}
                />
              </div>

              {/* Description */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Description (optional)
                </label>
                <textarea
                  value={formDescription}
                  onChange={(e) => setFormDescription(e.target.value)}
                  placeholder="Brief description of this profile"
                  rows={3}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  maxLength={500}
                />
              </div>

              {/* Account Selection */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-3">
                  Select Accounts *
                </label>
                {availableAccounts.length === 0 ? (
                  <div className="text-center py-8 bg-gray-50 rounded-lg">
                    <p className="text-gray-600">No connected accounts available.</p>
                    <p className="text-sm text-gray-500 mt-1">
                      Connect accounts first from the Social Accounts page.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2 max-h-64 overflow-y-auto border border-gray-200 rounded-lg p-3">
                    {availableAccounts.map((account) => (
                      <label
                        key={account.id}
                        className="flex items-center gap-3 p-3 hover:bg-gray-50 rounded-lg cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          checked={selectedAccountIds.includes(account.id)}
                          onChange={() => toggleAccountSelection(account.id)}
                          className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
                        />
                        {account.profile_image_url && (
                          <img
                            src={account.profile_image_url}
                            alt={account.account_name}
                            className="w-8 h-8 rounded-full"
                          />
                        )}
                        <div className="flex-1">
                          <div className="font-medium text-gray-900">{account.account_name}</div>
                          <div className="text-sm text-gray-500 capitalize">
                            {account.platform} · {account.account_type}
                          </div>
                        </div>
                      </label>
                    ))}
                  </div>
                )}
              </div>

              {/* Default Profile */}
              <div>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formIsDefault}
                    onChange={(e) => setFormIsDefault(e.target.checked)}
                    className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">Set as default profile</span>
                </label>
                <p className="text-xs text-gray-500 mt-1 ml-6">
                  This profile will be automatically selected when publishing
                </p>
              </div>
            </div>

            <div className="p-6 border-t border-gray-200 flex justify-end gap-3">
              <button
                onClick={() => {
                  setShowCreateModal(false);
                  resetForm();
                }}
                className="px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveProfile}
                className="px-4 py-2 bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 text-white rounded-lg transition-colors"
              >
                {editingProfile ? 'Update Profile' : 'Create Profile'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default PublishingProfilesPage;
