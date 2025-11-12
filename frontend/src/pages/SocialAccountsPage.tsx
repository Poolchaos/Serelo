/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Social Accounts Settings Page
 * Manage connected social media accounts (Facebook, LinkedIn)
 */

import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { Skeleton } from '../components/common/Skeleton';
import { DisconnectAccountModal } from '../components/DisconnectAccountModal';
import { DestinationChooserModal } from '../components/social/DestinationChooserModal';
import {
  socialMediaService,
  ConnectedAccount,
  QuotaStatus,
  SocialPlatform,
  type AvailableDestination
} from '../services/socialMediaService';
import toast from 'react-hot-toast';
import {
  Facebook,
  Linkedin,
  CheckCircle,
  XCircle,
  AlertCircle,
  Clock,
  Loader2,
  ExternalLink,
  Trash2,
  RefreshCw,
  Plus,
  Shield,
  TrendingUp
} from 'lucide-react';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'SocialAccountsPage' });

export function SocialAccountsPage() {
  const [loading, setLoading] = useState(true);
  const [accounts, setAccounts] = useState<ConnectedAccount[]>([]);
  const [quota, setQuota] = useState<QuotaStatus | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [isConnecting, setIsConnecting] = useState(false);
  const [disconnectModalOpen, setDisconnectModalOpen] = useState(false);
  const [accountToDisconnect, setAccountToDisconnect] = useState<ConnectedAccount | null>(null);

  // Destination chooser state
  const [destinationChooserOpen, setDestinationChooserOpen] = useState(false);
  const [availableDestinations, setAvailableDestinations] = useState<AvailableDestination[]>([]);
  const [currentPlatform, setCurrentPlatform] = useState<SocialPlatform | null>(null);
  const [oauthData, setOauthData] = useState<{access_token: string; expires_in: number} | null>(null);

  useEffect(() => {
    document.title = 'Social Accounts - Serelo';
    loadAccounts();
    loadQuota();

    // Check for OAuth redirect data (LinkedIn destination chooser)
    const oauthDestinations = sessionStorage.getItem('oauth_destinations');
    const oauthData = sessionStorage.getItem('oauth_data');
    const oauthPlatform = sessionStorage.getItem('oauth_platform');

    if (oauthDestinations && oauthData && oauthPlatform) {
      // Parse the data
      const destinations = JSON.parse(oauthDestinations);
      const data = JSON.parse(oauthData);

      // Open destination chooser modal
      setAvailableDestinations(destinations);
      setCurrentPlatform(oauthPlatform as SocialPlatform);
      setOauthData(data);
      setDestinationChooserOpen(true);

      // Clear sessionStorage
      sessionStorage.removeItem('oauth_destinations');
      sessionStorage.removeItem('oauth_data');
      sessionStorage.removeItem('oauth_platform');
    }
  }, []);

  const loadAccounts = async () => {
    try {
      setLoading(true);
      const response = await socialMediaService.listConnectedAccounts();
      setAccounts(response.accounts);
    } catch (error) {
      log.error('Error loading accounts', { error });
      toast.error('Failed to load connected accounts');
    } finally {
      setLoading(false);
    }
  };

  const loadQuota = async () => {
    try {
      const quotaData = await socialMediaService.getQuotaStatus();
      setQuota(quotaData);
    } catch (error) {
      log.error('Error loading quota', { error });
    }
  };

  const handleConnect = async (platform: SocialPlatform) => {
    // Check quota before connecting
    if (quota && !quota.within_limits.accounts) {
      const maxAccounts = quota.limits.max_connected_accounts;
      toast.error(
        `Account limit reached. Your ${quota.plan} plan allows ${maxAccounts} connected account${maxAccounts === 1 ? '' : 's'}.`
      );
      return;
    }

    try {
      setIsConnecting(true);

      // Get OAuth authorization URL from backend
      const { authorization_url } = await socialMediaService.initiateOAuth(platform);

      // Store current page state before redirecting
      sessionStorage.setItem('oauth_return_page', '/social-accounts');

      // Full page redirect to OAuth provider (mobile-friendly)
      window.location.href = authorization_url;
    } catch (error) {
      log.error('Error initiating OAuth', { error, platform });
      toast.error('Failed to start connection process');
      setIsConnecting(false);
    }
  };

  const handleVerify = async (accountId: string) => {
    try {
      setVerifyingId(accountId);
      await socialMediaService.verifyConnectedAccount(accountId);
      toast.success('Account verified successfully');
      await loadAccounts();
    } catch (error) {
      log.error('Error verifying account', { error, accountId });
      toast.error('Failed to verify account');
    } finally {
      setVerifyingId(null);
    }
  };

  const handleDisconnect = async (account: ConnectedAccount) => {
    setAccountToDisconnect(account);
    setDisconnectModalOpen(true);
  };

  const confirmDisconnect = async () => {
    if (!accountToDisconnect) return;

    try {
      setDeletingId(accountToDisconnect.id);
      await socialMediaService.disconnectAccount(accountToDisconnect.id);
      toast.success('Account disconnected successfully');
      await loadAccounts();
      await loadQuota();
    } catch (error) {
      log.error('Error disconnecting account', { error, accountId: accountToDisconnect.id });
      toast.error('Failed to disconnect account');
    } finally {
      setDeletingId(null);
      setDisconnectModalOpen(false);
      setAccountToDisconnect(null);
    }
  };

  const handleDestinationSelect = async (destinationId: string) => {
    if (!currentPlatform || !oauthData) return;

    try {
      await socialMediaService.chooseDestination(currentPlatform, destinationId, oauthData);
      toast.success('Destination connected successfully!');

      // Refresh accounts and quota
      await loadAccounts();
      await loadQuota();

      // Close modal
      setDestinationChooserOpen(false);
      setAvailableDestinations([]);
      setCurrentPlatform(null);
      setOauthData(null);
    } catch (error) {
      log.error('Error connecting destination', { error });
      toast.error('Failed to connect destination');
      throw error; // Re-throw so modal can handle it
    }
  };

  const getPlatformIcon = (platform: SocialPlatform) => {
    const icons = {
      facebook: Facebook,
      linkedin: Linkedin,
    };
    return icons[platform];
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
        return <CheckCircle className="w-5 h-5 text-success-500 dark:text-success-400" />;
      case 'expired':
        return <Clock className="w-5 h-5 text-warning-500 dark:text-warning-400" />;
      case 'error':
        return <XCircle className="w-5 h-5 text-error-500 dark:text-error-400" />;
      default:
        return <AlertCircle className="w-5 h-5 text-gray-500 dark:text-gray-400" />;
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  if (loading) {
    return (
      <Layout>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Header Skeleton */}
          <div className="mb-8">
            <Skeleton className="h-9 w-80 mb-2" />
            <Skeleton className="h-5 w-96" />
          </div>

          {/* Quota Card Skeleton */}
          <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg p-6 mb-8 border border-blue-100">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <Skeleton className="h-5 w-5 rounded" />
                  <Skeleton className="h-6 w-32" />
                </div>
                <Skeleton className="h-4 w-64 mb-4" />
                <div className="grid grid-cols-2 gap-4">
                  <Skeleton className="h-16 w-full" />
                  <Skeleton className="h-16 w-full" />
                </div>
              </div>
            </div>
          </div>

          {/* Accounts Grid Skeleton */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="bg-white rounded-lg border border-gray-200 p-6">
                <div className="space-y-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <Skeleton className="h-12 w-12 rounded-full" />
                      <div>
                        <Skeleton className="h-5 w-32 mb-2" />
                        <Skeleton className="h-4 w-24" />
                      </div>
                    </div>
                    <Skeleton className="h-8 w-8 rounded" />
                  </div>
                  <div className="flex items-center gap-2">
                    <Skeleton className="h-4 w-4 rounded-full" />
                    <Skeleton className="h-4 w-20" />
                  </div>
                  <Skeleton className="h-4 w-full" />
                  <div className="flex gap-2 pt-4 border-t border-gray-100">
                    <Skeleton className="h-9 flex-1" />
                    <Skeleton className="h-9 flex-1" />
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Add Account Button Skeleton */}
          <Skeleton className="h-12 w-full" />
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Social Media Accounts</h1>
          <p className="mt-2 text-gray-600">
            Connect your social media accounts to publish and schedule content directly from Serelo.
          </p>
        </div>

        {/* Quota Card */}
        {quota && (
          <div className="bg-gradient-to-r from-primary-50 to-info-50 dark:from-primary-900/20 dark:to-info-900/20 rounded-lg p-6 mb-8 border border-primary-100 dark:border-primary-800">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <Shield className="w-5 h-5 text-primary-600 dark:text-primary-400" />
                  <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
                    {quota.plan.charAt(0).toUpperCase() + quota.plan.slice(1)} Plan
                  </h2>
                </div>
                <div className="space-y-2">
                  <div className="flex items-center gap-4">
                    <span className="text-sm text-gray-600 dark:text-gray-300">Connected Accounts:</span>
                    <span className="font-semibold text-gray-900 dark:text-gray-100">
                      {quota.current_usage.connected_accounts} / {' '}
                      {quota.limits.max_connected_accounts === 'unlimited'
                        ? '∞'
                        : quota.limits.max_connected_accounts}
                    </span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-sm text-gray-600 dark:text-gray-300">Social Posts This Month:</span>
                    <span className="font-semibold text-gray-900 dark:text-gray-100">
                      {quota.current_usage.posts_published_this_month} / {' '}
                      {quota.limits.max_posts_per_month === 'unlimited'
                        ? '∞'
                        : quota.limits.max_posts_per_month}
                    </span>
                  </div>
                </div>
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-3 italic">
                  Note: This quota is for posts published to social media. Your content generation limit is separate.
                </p>
              </div>
              {!quota.within_limits.accounts && (
                <div className="text-right">
                  <p className="text-sm text-warning-700 dark:text-warning-300 font-medium mb-2">Limit Reached</p>
                  <a
                    href="/billing"
                    className="text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 font-medium inline-flex items-center gap-1"
                  >
                    Upgrade Plan <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Connect New Account Buttons */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Connect New Account</h2>
          <div className="flex flex-wrap gap-4">
            <button
              onClick={() => handleConnect('facebook')}
              disabled={isConnecting || (quota ? !quota.within_limits.accounts : false)}
              className="flex items-center gap-3 px-6 py-3 bg-[#1877F2] hover:bg-[#0C63D4] disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-medium rounded-lg transition-colors"
            >
              {isConnecting ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Facebook className="w-5 h-5" fill="currentColor" />
              )}
              Connect Facebook Page
            </button>

            <div className="relative group">
              <button
                disabled={true}
                className="flex items-center gap-3 px-6 py-3 bg-gray-300 cursor-not-allowed text-gray-500 font-medium rounded-lg transition-colors"
                title="LinkedIn integration pending platform review"
              >
                <Linkedin className="w-5 h-5" fill="currentColor" />
                Connect LinkedIn Profile
              </button>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-3 bg-gray-900 text-white text-sm rounded-lg shadow-lg z-10">
                <p className="font-semibold mb-1">Coming Soon</p>
              </div>
            </div>
          </div>
        </div>

        {/* Connected Accounts List */}
        <div className="space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">Connected Accounts ({accounts.length})</h2>

          {accounts.length === 0 ? (
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-12 text-center">
              <div className="max-w-sm mx-auto">
                <Plus className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-900 mb-2">No accounts connected</h3>
                <p className="text-gray-600 mb-6">
                  Connect your first social media account to start publishing content directly from Serelo.
                </p>
                <button
                  onClick={() => handleConnect('facebook')}
                  disabled={isConnecting}
                  className="inline-flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors"
                >
                  <Plus className="w-5 h-5" />
                  Connect Facebook
                </button>
              </div>
            </div>
          ) : (
            <div className="grid gap-4">
              {accounts.map((account) => {
                const PlatformIcon = getPlatformIcon(account.platform);
                const needsReauth = socialMediaService.needsReverification(account);

                return (
                  <div
                    key={account.id}
                    className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
                  >
                    <div className="flex items-start justify-between">
                      {/* Account Info */}
                      <div className="flex items-start gap-4 flex-1">
                        {/* Platform Icon & Avatar */}
                        <div className="relative">
                          {account.profile_image_url ? (
                            <img
                              src={account.profile_image_url}
                              alt={account.account_name}
                              className="w-12 h-12 rounded-full object-cover"
                            />
                          ) : (
                            <div className="w-12 h-12 rounded-full bg-gray-100 flex items-center justify-center">
                              <PlatformIcon className="w-6 h-6" style={{ color: socialMediaService.getPlatformColor(account.platform) }} />
                            </div>
                          )}
                          {/* Platform Badge */}
                          <div
                            className="absolute -bottom-1 -right-1 w-6 h-6 rounded-full flex items-center justify-center"
                            style={{ backgroundColor: socialMediaService.getPlatformColor(account.platform) }}
                          >
                            <PlatformIcon className="w-3 h-3 text-white" fill="white" />
                          </div>
                        </div>

                        {/* Account Details */}
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <h3 className="text-lg font-semibold text-gray-900">
                              {account.account_name}
                            </h3>
                            {getStatusIcon(account.status)}
                          </div>

                          <div className="flex items-center gap-2 text-sm text-gray-600 mb-2">
                            <span className="capitalize">{socialMediaService.getPlatformName(account.platform)}</span>
                            <span>•</span>
                            <span className="capitalize">{socialMediaService.formatAccountType(account.account_type)}</span>
                            <span>•</span>
                            <span className="capitalize">{socialMediaService.getStatusText(account.status)}</span>
                          </div>

                          <div className="flex items-center gap-4 text-sm text-gray-500">
                            <div className="flex items-center gap-1">
                              <TrendingUp className="w-4 h-4" />
                              <span>{account.posts_published} posts published</span>
                            </div>
                            <span>•</span>
                            <span>Connected {formatDate(account.connected_at)}</span>
                          </div>

                          {needsReauth && (
                            <div className="mt-3 flex items-center gap-2 text-sm text-amber-700 bg-amber-50 px-3 py-2 rounded-md">
                              <AlertCircle className="w-4 h-4" />
                              <span>Token expiring soon. Please verify connection.</span>
                            </div>
                          )}

                          {account.error_message && (
                            <div className="mt-3 flex items-center gap-2 text-sm text-red-700 bg-red-50 px-3 py-2 rounded-md">
                              <XCircle className="w-4 h-4" />
                              <span>{account.error_message}</span>
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="flex items-center gap-2 ml-4">
                        <button
                          onClick={() => handleVerify(account.id)}
                          disabled={verifyingId === account.id}
                          className="p-2 text-gray-600 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors disabled:opacity-50"
                          title="Verify connection"
                        >
                          {verifyingId === account.id ? (
                            <Loader2 className="w-5 h-5 animate-spin" />
                          ) : (
                            <RefreshCw className="w-5 h-5" />
                          )}
                        </button>

                        <button
                          onClick={() => handleDisconnect(account)}
                          disabled={deletingId === account.id}
                          className="p-2 text-gray-600 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
                          title="Disconnect account"
                        >
                          {deletingId === account.id ? (
                            <Loader2 className="w-5 h-5 animate-spin" />
                          ) : (
                            <Trash2 className="w-5 h-5" />
                          )}
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Help Section */}
        <div className="mt-8 bg-blue-50 rounded-lg p-6 border border-blue-100">
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Need Help?</h3>
          <p className="text-gray-700 mb-4">
            Learn more about connecting social media accounts and publishing content in our documentation.
          </p>
          <a
            href="/docs/social-publishing"
            className="inline-flex items-center gap-2 text-blue-600 hover:text-blue-700 font-medium"
          >
            View Documentation <ExternalLink className="w-4 h-4" />
          </a>
        </div>
      </div>

      {/* Disconnect Confirmation Modal */}
      <DisconnectAccountModal
        isOpen={disconnectModalOpen}
        onClose={() => {
          setDisconnectModalOpen(false);
          setAccountToDisconnect(null);
        }}
        onConfirm={confirmDisconnect}
        account={accountToDisconnect}
        isLoading={deletingId === accountToDisconnect?.id}
      />

      {/* Destination Chooser Modal */}
      <DestinationChooserModal
        isOpen={destinationChooserOpen}
        onClose={() => {
          setDestinationChooserOpen(false);
          setAvailableDestinations([]);
          setCurrentPlatform(null);
          setOauthData(null);
        }}
        platform={currentPlatform || 'linkedin'}
        destinations={availableDestinations.map(dest => ({
          id: dest.destination_id,
          name: dest.destination_name,
          type: dest.destination_type,
          profileImageUrl: dest.profile_image_url,
          platform: currentPlatform || 'linkedin',
        }))}
        onSelect={handleDestinationSelect}
      />
    </Layout>
  );
}
