/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * User Profile Settings Page
 * Manages user account information and preferences
 */
import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { userService, UserProfile } from '../services/userService';
import { accountService, DeletionStatus } from '../services/AccountService';
import toast from 'react-hot-toast';
import { User, Lock, Bell, Copy, Trash2, AlertTriangle, Check } from 'lucide-react';
import { SkeletonStatCard, SkeletonInput, SkeletonButton } from '../components/common/Skeleton';
import { ConnectedAccounts } from '../components/ConnectedAccounts';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'ProfilePage' });

export function ProfilePage() {
  const [activeTab, setActiveTab] = useState('profile');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  // Profile data
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [email, setEmail] = useState('');

  // Password data
  const [passwordData, setPasswordData] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });

  // Account deletion data
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deleteConfirmText, setDeleteConfirmText] = useState('');
  const [deletionReason, setDeletionReason] = useState<string>('');
  const [deleting, setDeleting] = useState(false);
  const [deletionStatus, setDeletionStatus] = useState<DeletionStatus | null>(null);

  useEffect(() => {
    document.title = 'Profile Settings - Serelo';
    loadProfile();
  }, []);

  // Fetch deletion status when account tab is selected
  useEffect(() => {
    if (activeTab === 'account') {
      loadDeletionStatus();
    }
  }, [activeTab]);

  const loadDeletionStatus = async () => {
    try {
      const status = await accountService.getDeletionStatus();
      setDeletionStatus(status);
    } catch (error) {
      log.error('Error loading deletion status', { error });
    }
  };

  const loadProfile = async () => {
    try {
      setLoading(true);
      const profileData = await userService.getProfile();
      setProfile(profileData);
      setEmail(profileData.email);
    } catch (error) {
      log.error('Error loading profile', { error });
      toast.error('Failed to load profile');
    } finally {
      setLoading(false);
    }
  };

  const handleProfileSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Check if email changed
    if (email === profile?.email) {
      toast.error('No changes to save');
      return;
    }

    setSaving(true);
    try {
      const updatedProfile = await userService.updateProfile({ email });
      setProfile(updatedProfile);

      // If email changed, show verification message
      if (email !== profile?.email) {
        toast.success(
          'Email updated! Please check your new email inbox to verify your new address.',
          { duration: 6000 }
        );
        // Reload profile to show unverified status
        await loadProfile();
      } else {
        toast.success('Profile updated successfully!');
      }
    } catch (error) {
      log.error('Error updating profile', { error });
      const message = error instanceof Error && 'response' in error
        ? (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Failed to update profile'
        : 'Failed to update profile';
      toast.error(message);
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validation
    if (passwordData.new_password !== passwordData.confirm_password) {
      toast.error('New passwords do not match');
      return;
    }

    if (passwordData.new_password.length < 8) {
      toast.error('Password must be at least 8 characters long');
      return;
    }

    setSaving(true);
    try {
      await userService.changePassword({
        current_password: passwordData.current_password,
        new_password: passwordData.new_password,
      });

      setPasswordData({
        current_password: '',
        new_password: '',
        confirm_password: '',
      });

      toast.success('Password changed successfully!');
    } catch (error) {
      log.error('Error changing password', { error });
      const message = error instanceof Error && 'response' in error
        ? (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Failed to change password'
        : 'Failed to change password';
      toast.error(message);
    } finally {
      setSaving(false);
    }
  };

  const handleRequestDeletion = async () => {
    setDeleting(true);
    try {
      const result = await accountService.requestDeletion({ reason: deletionReason || undefined });
      toast.success(result.message);
      setShowDeleteModal(false);
      setDeleteConfirmText('');
      setDeletionReason('');
      // Reload profile and deletion status to show deletion status
      await loadProfile();
      await loadDeletionStatus();
    } catch (error) {
      log.error('Error requesting deletion', { error });
      const message = error instanceof Error && 'response' in error
        ? (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Failed to request account deletion'
        : 'Failed to request account deletion';
      toast.error(message);
    } finally {
      setDeleting(false);
    }
  };

  const handleCancelDeletion = async () => {
    setDeleting(true);
    try {
      const result = await accountService.cancelDeletion();
      toast.success(result.message);
      // Reload profile and deletion status to update
      await loadProfile();
      await loadDeletionStatus();
    } catch (error) {
      log.error('Error canceling deletion', { error });
      const message = error instanceof Error && 'response' in error
        ? (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Failed to cancel account deletion'
        : 'Failed to cancel account deletion';
      toast.error(message);
    } finally {
      setDeleting(false);
    }
  };

  const tabs = [
    { id: 'profile', label: 'Profile Information', icon: User },
    { id: 'security', label: 'Security', icon: Lock },
    { id: 'notifications', label: 'Notifications', icon: Bell },
    { id: 'account', label: 'Account', icon: Trash2 },
  ];

  if (loading) {
    return (
      <Layout>
        <div className="max-w-4xl mx-auto space-y-8">
          {/* Header Skeleton */}
          <div>
            <div className="h-9 w-64 bg-gray-200 rounded animate-pulse mb-2"></div>
            <div className="h-5 w-96 bg-gray-200 rounded animate-pulse"></div>
          </div>

          {/* Stats Cards Skeleton */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <SkeletonStatCard key={i} />
            ))}
          </div>

          {/* Tabs Skeleton */}
          <div className="border-b border-gray-200">
            <div className="flex space-x-8">
              {Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="h-10 w-32 bg-gray-200 rounded animate-pulse"></div>
              ))}
            </div>
          </div>

          {/* Content Skeleton */}
          <div className="card">
            <div className="h-6 w-48 bg-gray-200 rounded animate-pulse mb-6"></div>
            <div className="space-y-6">
              {Array.from({ length: 3 }).map((_, i) => (
                <SkeletonInput key={i} />
              ))}
              <SkeletonButton />
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-4xl mx-auto space-y-8">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Profile Settings</h1>
          <p className="text-gray-600 mt-2">
            Manage your account information and preferences
          </p>
        </div>

        {/* Account Stats Card */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-gradient-to-br from-primary-50 to-primary-100 dark:from-primary-900/20 dark:to-primary-800/20 rounded-lg p-4 border border-primary-200 dark:border-primary-700">
            <p className="text-sm text-primary-700 dark:text-primary-300 font-medium">Plan</p>
            <p className="text-2xl font-bold text-primary-900 dark:text-primary-100 capitalize">{profile?.plan}</p>
          </div>
          <div className="bg-gradient-to-br from-success-50 to-success-100 dark:from-success-900/20 dark:to-success-800/20 rounded-lg p-4 border border-success-200 dark:border-success-700">
            <p className="text-sm text-success-700 dark:text-success-300 font-medium">Projects</p>
            <p className="text-2xl font-bold text-success-900 dark:text-success-100">{profile?.totalProjects ?? 0}</p>
          </div>
          <div className="bg-gradient-to-br from-info-50 to-info-100 dark:from-info-900/20 dark:to-info-800/20 rounded-lg p-4 border border-info-200 dark:border-info-700">
            <p className="text-sm text-info-700 dark:text-info-300 font-medium">Posts</p>
            <p className="text-2xl font-bold text-info-900 dark:text-info-100">{profile?.totalPosts ?? 0}</p>
          </div>
          <div className="bg-gradient-to-br from-warning-50 to-warning-100 dark:from-warning-900/20 dark:to-warning-800/20 rounded-lg p-4 border border-warning-200 dark:border-warning-700">
            <p className="text-sm text-warning-700 dark:text-warning-300 font-medium">Storage</p>
            <p className="text-2xl font-bold text-warning-900 dark:text-warning-100">{(profile?.storageUsedMb ?? 0).toFixed(1)} MB</p>
          </div>
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`py-3 px-1 border-b-2 font-medium text-sm inline-flex items-center gap-2 ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Profile Information Tab */}
        {activeTab === 'profile' && (
          <div className="card">
            <h2 className="text-lg font-semibold text-gray-900 mb-6">Account Information</h2>

            <form onSubmit={handleProfileSubmit} className="space-y-6">
              <div>
                <label htmlFor="email" className="block text-sm font-medium text-gray-700 mb-2">
                  Email Address
                </label>
                <input
                  type="email"
                  id="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  required
                />
                <p className="mt-1 text-sm text-gray-500">
                  This email is used for login and notifications
                </p>
              </div>

              <div className="pt-4 border-t border-gray-200">
                <h3 className="text-sm font-medium text-gray-900 mb-3">Account Details</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between items-center gap-4">
                    <span className="text-gray-600">Account ID:</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-gray-900 text-xs">{profile?.id}</span>
                      <button
                        onClick={() => {
                          if (profile?.id) {
                            navigator.clipboard.writeText(profile.id);
                            toast.success('Account ID copied to clipboard');
                          }
                        }}
                        className="text-gray-400 hover:text-blue-600 transition-colors"
                        title="Copy account ID"
                      >
                        <Copy size={14} />
                      </button>
                    </div>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600 dark:text-gray-400">Email Status:</span>
                    <div className="flex items-center gap-2">
                      {(profile?.isVerified || profile?.is_verified) ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-success-100 dark:bg-success-900/20 text-success-800 dark:text-success-300">
                          <Check className="h-3 w-3" />
                          Verified
                        </span>
                      ) : (
                        <div className="flex items-center gap-2">
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-warning-100 dark:bg-warning-900/20 text-warning-800 dark:text-warning-300">
                            <AlertTriangle className="h-3 w-3" />
                            Not Verified
                          </span>
                          <button
                            onClick={async () => {
                              try {
                                const response = await fetch('/api/v1/auth/resend-verification', {
                                  method: 'POST',
                                  headers: {
                                    'Content-Type': 'application/json',
                                    'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
                                  },
                                  body: JSON.stringify({ email: profile?.email }),
                                });

                                if (response.ok) {
                                  toast.success('Verification email sent! Please check your inbox.');
                                } else {
                                  // Parse error response
                                  const errorData = await response.json();
                                  const errorMessage = errorData?.detail || 'Failed to send verification email.';

                                  // If already verified, reload profile to sync state
                                  if (errorMessage.toLowerCase().includes('already verified')) {
                                    toast.success('Your email is already verified!');
                                    await loadProfile(); // Refresh to sync state
                                  } else {
                                    toast.error(errorMessage);
                                  }
                                }
                              } catch (error) {
                                log.error('Error resending verification', { error });
                                toast.error('Failed to send verification email. Please try again later.');
                              }
                            }}
                            className="text-xs text-blue-600 hover:text-blue-700 font-medium"
                          >
                            Resend Email
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Member since:</span>
                    <span className="text-gray-900">
                      {profile?.created_at
                        ? new Date(profile.created_at).toLocaleDateString('en-US', {
                            year: 'numeric',
                            month: 'long',
                            day: 'numeric',
                          })
                        : 'N/A'
                      }
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Last updated:</span>
                    <span className="text-gray-900">
                      {profile?.updated_at
                        ? new Date(profile.updated_at).toLocaleDateString('en-US', {
                            year: 'numeric',
                            month: 'long',
                            day: 'numeric',
                          })
                        : 'N/A'
                      }
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <button
                  type="button"
                  onClick={() => setEmail(profile?.email || '')}
                  className="btn btn-secondary"
                  disabled={saving}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving || email === profile?.email}
                  className="btn btn-primary"
                >
                  {saving ? 'Saving...' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Security Tab */}
        {activeTab === 'security' && (
          <div className="card">
            <h2 className="text-lg font-semibold text-gray-900 mb-6">Change Password</h2>

            <form onSubmit={handlePasswordSubmit} className="space-y-6">
              <div>
                <label htmlFor="current_password" className="block text-sm font-medium text-gray-700 mb-2">
                  Current Password
                </label>
                <input
                  type="password"
                  id="current_password"
                  value={passwordData.current_password}
                  onChange={(e) => setPasswordData({ ...passwordData, current_password: e.target.value })}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  required
                />
              </div>

              <div>
                <label htmlFor="new_password" className="block text-sm font-medium text-gray-700 mb-2">
                  New Password
                </label>
                <input
                  type="password"
                  id="new_password"
                  value={passwordData.new_password}
                  onChange={(e) => setPasswordData({ ...passwordData, new_password: e.target.value })}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  required
                  minLength={8}
                />
                <p className="mt-1 text-sm text-gray-500">
                  Must be at least 8 characters long
                </p>
              </div>

              <div>
                <label htmlFor="confirm_password" className="block text-sm font-medium text-gray-700 mb-2">
                  Confirm New Password
                </label>
                <input
                  type="password"
                  id="confirm_password"
                  value={passwordData.confirm_password}
                  onChange={(e) => setPasswordData({ ...passwordData, confirm_password: e.target.value })}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  required
                  minLength={8}
                />
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <button
                  type="button"
                  onClick={() => setPasswordData({ current_password: '', new_password: '', confirm_password: '' })}
                  className="btn btn-secondary"
                  disabled={saving}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="btn btn-primary"
                >
                  {saving ? 'Changing...' : 'Change Password'}
                </button>
              </div>
            </form>

            {/* Connected Accounts Section */}
            <div className="mt-8 pt-8 border-t border-gray-200">
              <ConnectedAccounts />
            </div>
          </div>
        )}

        {/* Preferences Tab */}
                {/* Notifications Tab */}
        {activeTab === 'notifications' && (
          <div className="card">
            <h2 className="text-lg font-semibold text-gray-900 mb-6">Notification Preferences</h2>

            <div className="space-y-4">
              <div className="flex items-start">
                <div className="flex items-center h-5">
                  <input
                    id="email_notifications"
                    type="checkbox"
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    defaultChecked
                  />
                </div>
                <div className="ml-3">
                  <label htmlFor="email_notifications" className="font-medium text-gray-700">
                    Email Notifications
                  </label>
                  <p className="text-sm text-gray-500">
                    Receive email updates about post generation and account activity
                  </p>
                </div>
              </div>

              <div className="flex items-start">
                <div className="flex items-center h-5">
                  <input
                    id="generation_complete"
                    type="checkbox"
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    defaultChecked
                  />
                </div>
                <div className="ml-3">
                  <label htmlFor="generation_complete" className="font-medium text-gray-700">
                    Generation Complete
                  </label>
                  <p className="text-sm text-gray-500">
                    Get notified when post generation is complete
                  </p>
                </div>
              </div>

              <div className="flex items-start">
                <div className="flex items-center h-5">
                  <input
                    id="usage_warnings"
                    type="checkbox"
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    defaultChecked
                  />
                </div>
                <div className="ml-3">
                  <label htmlFor="usage_warnings" className="font-medium text-gray-700">
                    Usage Warnings
                  </label>
                  <p className="text-sm text-gray-500">
                    Receive alerts when approaching usage limits
                  </p>
                </div>
              </div>

              <div className="flex items-start">
                <div className="flex items-center h-5">
                  <input
                    id="marketing"
                    type="checkbox"
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                  />
                </div>
                <div className="ml-3">
                  <label htmlFor="marketing" className="font-medium text-gray-700">
                    Marketing Emails
                  </label>
                  <p className="text-sm text-gray-500">
                    Receive updates about new features and special offers
                  </p>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-6 border-t border-gray-200">
                <button type="button" className="btn btn-secondary">
                  Cancel
                </button>
                <button type="button" className="btn btn-primary">
                  Save Preferences
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Account Tab */}
        {activeTab === 'account' && (
          <div className="card">
            <h2 className="text-xl font-semibold mb-6">Account Management</h2>

            {/* Deletion Status Banner */}
            {deletionStatus?.is_deletion_pending && deletionStatus.deletion_scheduled_at && (
              <div className="mb-6 p-4 bg-warning-50 dark:bg-warning-900/20 border border-warning-200 dark:border-warning-700 rounded-lg">
                <div className="flex items-start">
                  <AlertTriangle className="h-5 w-5 text-warning-600 dark:text-warning-400 mr-3 mt-0.5 flex-shrink-0" />
                  <div className="flex-1">
                    <h3 className="font-semibold text-warning-800 dark:text-warning-200 mb-1">
                      Account Deletion Scheduled
                    </h3>
                    <p className="text-sm text-warning-700 dark:text-warning-300 mb-3">
                      Your account is scheduled for permanent deletion on{' '}
                      <strong>
                        {new Date(deletionStatus.deletion_scheduled_at).toLocaleDateString('en-US', {
                          year: 'numeric',
                          month: 'long',
                          day: 'numeric',
                        })}
                      </strong>
                      . You can cancel this request at any time before that date.
                    </p>
                    {deletionStatus.deletion_reason && (
                      <p className="text-sm text-warning-700 dark:text-warning-300 mb-3">
                        Reason: <em>{deletionStatus.deletion_reason}</em>
                      </p>
                    )}
                    <button
                      onClick={handleCancelDeletion}
                      disabled={deleting}
                      className="btn btn-secondary text-sm"
                    >
                      {deleting ? 'Canceling...' : 'Cancel Deletion Request'}
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Delete Account Section */}
            {(!deletionStatus || !deletionStatus.is_deletion_pending) && (
              <div className="space-y-6">
                <div className="p-6 bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-700 rounded-lg">
                  <div className="flex items-start">
                    <AlertTriangle className="h-6 w-6 text-error-600 dark:text-error-400 mr-3 mt-0.5 flex-shrink-0" />
                    <div className="flex-1">
                      <h3 className="text-lg font-semibold text-error-900 dark:text-error-100 mb-2">
                        Delete Your Account
                      </h3>
                      <p className="text-sm text-error-800 dark:text-error-200 mb-4">
                        Once you delete your account, there is no going back. Please be certain.
                      </p>

                      <div className="space-y-4">
                        <div>
                          <h4 className="font-medium text-error-900 dark:text-error-100 mb-2">
                            What happens when you delete your account:
                          </h4>
                          <ul className="list-disc list-inside text-sm text-error-800 dark:text-error-200 space-y-1 ml-2">
                            <li>All your projects and generated content will be permanently deleted</li>
                            <li>Your uploaded sources and files will be removed</li>
                            <li>Social media connections will be disconnected</li>
                            <li>You will have 30 days to cancel this request</li>
                            <li>After 30 days, deletion is permanent and cannot be undone</li>
                          </ul>
                        </div>

                        <div>
                          <label htmlFor="deletion-reason" className="block text-sm font-medium text-error-900 dark:text-error-100 mb-2">
                            Reason for leaving (optional)
                          </label>
                          <select
                            id="deletion-reason"
                            value={deletionReason}
                            onChange={(e) => setDeletionReason(e.target.value)}
                            className="input w-full max-w-md"
                          >
                            <option value="">Select a reason...</option>
                            <option value="no_longer_needed">No longer needed</option>
                            <option value="privacy_concerns">Privacy concerns</option>
                            <option value="switching_provider">Switching to another provider</option>
                            <option value="too_expensive">Too expensive</option>
                            <option value="missing_features">Missing features</option>
                            <option value="other">Other</option>
                          </select>
                        </div>

                        <div className="pt-4">
                          <button
                            onClick={() => setShowDeleteModal(true)}
                            className="btn bg-error-600 hover:bg-error-700 dark:bg-error-700 dark:hover:bg-error-600 text-white"
                            data-testid="delete-account-button"
                          >
                            <Trash2 className="h-4 w-4 mr-2" />
                            Delete Account
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Delete Confirmation Modal */}
        {showDeleteModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white dark:bg-gray-800 rounded-lg max-w-md w-full p-6 shadow-xl">
              <div className="flex items-start mb-4">
                <AlertTriangle className="h-6 w-6 text-error-600 dark:text-error-400 mr-3 mt-0.5 flex-shrink-0" />
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                    Confirm Account Deletion
                  </h3>
                  <p className="text-sm text-gray-700 dark:text-gray-300 mb-4">
                    This action will schedule your account for permanent deletion in 30 days.
                    You can cancel this request at any time during the grace period.
                  </p>
                </div>
              </div>

              <div className="mb-4">
                <label htmlFor="delete-confirm" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Type <strong className="text-error-600 dark:text-error-400">DELETE</strong> to confirm
                </label>
                <input
                  id="delete-confirm"
                  type="text"
                  value={deleteConfirmText}
                  onChange={(e) => setDeleteConfirmText(e.target.value)}
                  className="input w-full"
                  placeholder="DELETE"
                  autoComplete="off"
                />
              </div>

              <div className="flex justify-end gap-3">
                <button
                  onClick={() => {
                    setShowDeleteModal(false);
                    setDeleteConfirmText('');
                  }}
                  className="btn btn-secondary"
                  disabled={deleting}
                >
                  Cancel
                </button>
                <button
                  onClick={handleRequestDeletion}
                  disabled={deleteConfirmText !== 'DELETE' || deleting}
                  className="btn bg-error-600 hover:bg-error-700 dark:bg-error-700 dark:hover:bg-error-600 text-white disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {deleting ? 'Processing...' : 'Delete My Account'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
}