/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Publisher Modal Component
 *
 * Modal for reviewing and scheduling social media posts.
 * Allows users to:
 * - Preview formatted content
 * - Select publishing profile or individual accounts
 * - Schedule for specific date/time or publish immediately
 * - View platform-specific previews
 */

import React, { useState, useEffect, useCallback } from 'react';
import { X, Calendar, Send, Users, ChevronDown, Layers, ExternalLink } from 'lucide-react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  listPublishingProfiles,
  PublishingProfile,
} from '../../services/publishingProfileService';
import {
  ConnectedAccount,
  socialMediaService
} from '../../services/socialMediaService';
import { Skeleton } from '../common/Skeleton';
import { stripMarkdownForSocial } from '../../utils/postExportUtils';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'PublisherModal' });

interface PublisherModalProps {
  isOpen: boolean;
  onClose: () => void;
  content: string;
  postTitle?: string;
  onPublish: (data: PublishData) => Promise<void>;
}

export interface PublishData {
  content: string;
  profileId?: string;
  accountIds: string[];
  scheduledFor?: string; // ISO string
  publishNow: boolean;
}

const PublisherModal: React.FC<PublisherModalProps> = ({
  isOpen,
  onClose,
  content,
  postTitle,
  onPublish,
}) => {
  // Strip markdown for social media platforms (LinkedIn, Facebook, etc. don't render markdown)
  const socialContent = React.useMemo(() => stripMarkdownForSocial(content), [content]);
  const [connectedAccounts, setConnectedAccounts] = useState<ConnectedAccount[]>([]);
  const [profiles, setProfiles] = useState<PublishingProfile[]>([]);
  const [viewMode, setViewMode] = useState<'accounts' | 'profiles'>('accounts');
  const [selectedProfileId, setSelectedProfileId] = useState<string>('');
  const [selectedAccountIds, setSelectedAccountIds] = useState<string[]>([]);
  const [publishNow, setPublishNow] = useState(true);
  const [scheduleDate, setScheduleDate] = useState('');
  const [scheduleTime, setScheduleTime] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingData, setLoadingData] = useState(true);

  const loadData = useCallback(async () => {
    try {
      setLoadingData(true);

      // Load connected accounts (primary source)
      const accountsResponse = await socialMediaService.listConnectedAccounts();
      setConnectedAccounts(accountsResponse.accounts);

      // Load profiles (optional shortcuts)
      try {
        const profilesData = await listPublishingProfiles();
        setProfiles(profilesData);

        // Auto-select default profile if exists and in profiles view
        const defaultProfile = profilesData.find((p: PublishingProfile) => p.isDefault);
        if (defaultProfile && viewMode === 'profiles') {
          setSelectedProfileId(defaultProfile.id);
          setSelectedAccountIds(defaultProfile.accountIds);
        }
      } catch (profileError) {
        // Profiles are optional - don't fail if they can't be loaded
        log.warn('Could not load publishing profiles', { error: profileError });
      }
    } catch (error) {
      log.error('Error loading accounts', { error });
      toast.error('Failed to load connected accounts');
    } finally {
      setLoadingData(false);
    }
  }, [viewMode]);

  useEffect(() => {
    if (isOpen) {
      loadData();
      resetForm();
    }
  }, [isOpen, loadData]);

  const resetForm = () => {
    setSelectedProfileId('');
    setSelectedAccountIds([]);
    setPublishNow(true);
    setScheduleDate('');
    setScheduleTime('');
  };

  const handleProfileChange = (profileId: string) => {
    setSelectedProfileId(profileId);
    const profile = profiles.find((p) => p.id === profileId);
    if (profile) {
      setSelectedAccountIds(profile.accountIds);
    } else {
      setSelectedAccountIds([]);
    }
  };

  const handleAccountToggle = (accountId: string) => {
    setSelectedAccountIds((prev) =>
      prev.includes(accountId)
        ? prev.filter((id) => id !== accountId)
        : [...prev, accountId]
    );
    // Clear profile selection when manually selecting accounts
    setSelectedProfileId('');
  };

  const getSelectedAccounts = (): ConnectedAccount[] => {
    // Build map from both connected accounts and profile accounts
    const accountsMap = new Map<string, ConnectedAccount>();

    // Add all connected accounts
    connectedAccounts.forEach((account: ConnectedAccount) => {
      accountsMap.set(account.id, account);
    });

    // Add accounts from profiles (if any)
    profiles.forEach((profile: PublishingProfile) => {
      profile.accounts.forEach((account: ConnectedAccount) => {
        accountsMap.set(account.id, account);
      });
    });

    return selectedAccountIds
      .map((id) => accountsMap.get(id))
      .filter((account): account is ConnectedAccount => account !== undefined);
  };

  const handlePublish = async () => {
    if (selectedAccountIds.length === 0) {
      toast.error('Please select at least one account');
      return;
    }

    if (!publishNow && (!scheduleDate || !scheduleTime)) {
      toast.error('Please select a date and time for scheduling');
      return;
    }

    // Validate schedule date is in the future
    if (!publishNow) {
      const scheduledDateTime = new Date(`${scheduleDate}T${scheduleTime}`);
      if (scheduledDateTime <= new Date()) {
        toast.error('Scheduled time must be in the future');
        return;
      }
    }

    try {
      setLoading(true);

      const publishData: PublishData = {
        content: socialContent,
        profileId: selectedProfileId || undefined,
        accountIds: selectedAccountIds,
        publishNow,
        scheduledFor: publishNow
          ? undefined
          : new Date(`${scheduleDate}T${scheduleTime}`).toISOString(),
      };

      await onPublish(publishData);

      toast.success(
        publishNow
          ? 'Publishing to selected accounts...'
          : 'Post scheduled successfully!'
      );

      onClose();
    } catch (error) {
      log.error('Error publishing', { error });
      toast.error('Failed to publish post');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  const selectedAccounts = getSelectedAccounts();

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="p-6 border-b border-gray-200 flex justify-between items-center">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Publish Post</h2>
            {postTitle && (
              <p className="text-sm text-gray-600 mt-1">{postTitle}</p>
            )}
          </div>
          <button
            onClick={onClose}
            className="p-2 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Content Preview */}
          <div>
            <h3 className="text-lg font-semibold text-gray-900 mb-3">Content Preview</h3>
            <p className="text-xs text-gray-500 mb-2 flex items-center gap-1">
              <span className="inline-block w-2 h-2 bg-green-500 rounded-full"></span>
              Formatted for social media — markdown has been removed
            </p>
            <div className="bg-gray-50 rounded-lg p-4 max-h-64 overflow-y-auto">
              <pre className="whitespace-pre-wrap text-sm text-gray-700 font-sans">
                {socialContent}
              </pre>
            </div>
            <p className="text-sm text-gray-500 mt-2">
              {socialContent.length} characters
            </p>
          </div>

          {/* Publishing Target */}
          <div>
            <h3 className="text-lg font-semibold text-gray-900 mb-3">Where to Publish</h3>

            {loadingData ? (
              <div className="space-y-4 py-4">
                {/* Publishing options skeleton */}
                <div className="space-y-3">
                  {/* Use Profile option */}
                  <div className="border border-gray-200 rounded-lg p-4">
                    <div className="flex items-center gap-3 mb-3">
                      <Skeleton className="h-5 w-5 rounded-full" />
                      <Skeleton className="h-5 w-40" />
                    </div>
                    <Skeleton className="h-10 w-full rounded-md" />
                  </div>

                  {/* Select Accounts option */}
                  <div className="border border-gray-200 rounded-lg p-4">
                    <div className="flex items-center gap-3 mb-3">
                      <Skeleton className="h-5 w-5 rounded-full" />
                      <Skeleton className="h-5 w-48" />
                    </div>

                    {/* Account list skeleton */}
                    <div className="space-y-2 ml-8">
                      {Array.from({ length: 3 }).map((_, i) => (
                        <div key={i} className="flex items-center gap-3 p-2">
                          <Skeleton className="h-4 w-4 rounded" />
                          <Skeleton className="h-10 w-10 rounded-full" />
                          <div className="flex-1 space-y-1">
                            <Skeleton className="h-4 w-32" />
                            <Skeleton className="h-3 w-24" />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ) : connectedAccounts.length === 0 ? (
              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                <p className="text-sm text-yellow-800 mb-3">
                  No connected accounts found. You need to connect your LinkedIn, Facebook, or other social media accounts before you can publish.
                </p>
                <Link
                  to="/social-accounts"
                  onClick={onClose}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 transition-colors text-sm font-medium"
                >
                  Connect Social Accounts
                  <ExternalLink className="w-4 h-4" />
                </Link>
              </div>
            ) : (
              <>
                {/* View Mode Tabs */}
                <div className="flex border-b border-gray-200 mb-4">
                  <button
                    onClick={() => setViewMode('accounts')}
                    className={`flex-1 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      viewMode === 'accounts'
                        ? 'border-primary-600 text-primary-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900 hover:border-gray-300'
                    }`}
                  >
                    <div className="flex items-center justify-center gap-2">
                      <Users className="w-4 h-4" />
                      Individual Accounts
                    </div>
                  </button>
                  {profiles.length > 0 && (
                    <button
                      onClick={() => setViewMode('profiles')}
                      className={`flex-1 px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                        viewMode === 'profiles'
                          ? 'border-primary-600 text-primary-600'
                          : 'border-transparent text-gray-600 hover:text-gray-900 hover:border-gray-300'
                      }`}
                    >
                      <div className="flex items-center justify-center gap-2">
                        <Layers className="w-4 h-4" />
                        Use Profile ({profiles.length})
                      </div>
                    </button>
                  )}
                </div>

                {/* Accounts View */}
                {viewMode === 'accounts' && (
                  <div className="space-y-2 max-h-64 overflow-y-auto border border-gray-200 rounded-lg p-3">
                    {connectedAccounts.map((account) => (
                      <label
                        key={account.id}
                        className="flex items-center gap-3 p-2 hover:bg-gray-50 rounded-lg cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          checked={selectedAccountIds.includes(account.id)}
                          onChange={() => handleAccountToggle(account.id)}
                          className="w-4 h-4 text-primary-600 rounded focus:ring-primary-500"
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
                          <div className="text-xs text-gray-500 capitalize">
                            {account.platform} · {account.account_type}
                          </div>
                        </div>
                      </label>
                    ))}
                  </div>
                )}

                {/* Profiles View */}
                {viewMode === 'profiles' && (
                  <div>
                    <div className="mb-4">
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Select a Publishing Profile
                      </label>
                      <div className="relative">
                        <select
                          value={selectedProfileId}
                          onChange={(e) => handleProfileChange(e.target.value)}
                          className="w-full px-4 py-2 pr-10 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent appearance-none"
                        >
                          <option value="">Choose a profile...</option>
                          {profiles.map((profile) => (
                            <option key={profile.id} value={profile.id}>
                              {profile.name} ({profile.accounts.length} account
                              {profile.accounts.length !== 1 ? 's' : ''})
                            </option>
                          ))}
                        </select>
                        <ChevronDown className="absolute right-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400 pointer-events-none" />
                      </div>
                    </div>
                  </div>
                )}

                {/* Selected Accounts Summary */}
                {selectedAccounts.length > 0 && (
                  <div className="mt-4 p-4 bg-primary-50 rounded-lg">
                    <div className="flex items-center gap-2 text-sm text-primary-800 mb-2">
                      <Users className="w-4 h-4" />
                      <span className="font-medium">
                        Publishing to {selectedAccounts.length} account
                        {selectedAccounts.length !== 1 ? 's' : ''}
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {selectedAccounts.map((account) => (
                        <div
                          key={account.id}
                          className="flex items-center gap-2 px-3 py-1 bg-white rounded-full text-sm"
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
                    </div>
                  </div>
                )}
              </>
            )}
          </div>

          {/* Schedule Options */}
          <div>
            <h3 className="text-lg font-semibold text-gray-900 mb-3">When to Publish</h3>

            <div className="space-y-3">
              {/* Publish Now */}
              <label className="flex items-start gap-3 p-4 border-2 border-gray-200 rounded-lg cursor-pointer hover:border-primary-300 transition-colors">
                <input
                  type="radio"
                  checked={publishNow}
                  onChange={() => setPublishNow(true)}
                  className="mt-1 w-4 h-4 text-primary-600 focus:ring-primary-500"
                />
                <div className="flex-1">
                  <div className="flex items-center gap-2 font-medium text-gray-900">
                    <Send className="w-5 h-5 text-primary-600" />
                    Publish Now
                  </div>
                  <p className="text-sm text-gray-600 mt-1">
                    Post will be published immediately to all selected accounts
                  </p>
                </div>
              </label>

              {/* Schedule for Later */}
              <label className="flex items-start gap-3 p-4 border-2 border-gray-200 rounded-lg cursor-pointer hover:border-primary-300 transition-colors">
                <input
                  type="radio"
                  checked={!publishNow}
                  onChange={() => setPublishNow(false)}
                  className="mt-1 w-4 h-4 text-primary-600 focus:ring-primary-500"
                />
                <div className="flex-1">
                  <div className="flex items-center gap-2 font-medium text-gray-900">
                    <Calendar className="w-5 h-5 text-purple-600" />
                    Schedule for Later
                  </div>
                  <p className="text-sm text-gray-600 mt-1 mb-3">
                    Choose a specific date and time for publication
                  </p>

                  {!publishNow && (
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Date
                        </label>
                        <input
                          type="date"
                          value={scheduleDate}
                          onChange={(e) => setScheduleDate(e.target.value)}
                          min={new Date().toISOString().split('T')[0]}
                          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Time
                        </label>
                        <input
                          type="time"
                          value={scheduleTime}
                          onChange={(e) => setScheduleTime(e.target.value)}
                          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                        />
                      </div>
                    </div>
                  )}
                </div>
              </label>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-6 border-t border-gray-200 flex justify-end gap-3">
          <button
            onClick={onClose}
            disabled={loading}
            className="px-6 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={handlePublish}
            disabled={loading || selectedAccountIds.length === 0}
            className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {loading ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                {publishNow ? 'Publishing...' : 'Scheduling...'}
              </>
            ) : (
              <>
                {publishNow ? <Send className="w-5 h-5" /> : <Calendar className="w-5 h-5" />}
                {publishNow ? 'Publish Now' : 'Schedule Post'}
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default PublisherModal;
