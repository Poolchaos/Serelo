/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Social Media Service
 * Handles social media account connections, OAuth flows, and quota management
 */

import apiClient from './apiClient';

// ============================================================================
// Types
// ============================================================================

export type SocialPlatform = 'facebook' | 'linkedin';
export type AccountStatus = 'active' | 'expired' | 'revoked' | 'error';
export type AccountType = 'page' | 'profile' | 'group';

export interface ConnectedAccount {
  id: string;
  platform: SocialPlatform;
  account_type: AccountType;
  account_name: string;
  account_id: string;
  profile_image_url?: string;
  status: AccountStatus;
  connected_at: string;
  last_verified_at: string;
  posts_published: number;
  last_published_at?: string;
  token_expires_at: string;
  scopes?: string[];
  error_message?: string;
}

export interface QuotaInfo {
  connected_accounts: number;
  max_connected_accounts: number | 'unlimited';
  can_connect_more: boolean;
}

export interface QuotaStatus {
  plan: string;
  current_usage: {
    connected_accounts: number;
    posts_scheduled_this_month: number;
    posts_published_this_month: number;
    ai_images_generated_this_month: number;
  };
  limits: {
    max_connected_accounts: number | 'unlimited';
    max_posts_per_month: number | 'unlimited';
    max_ai_images_per_month: number | 'unlimited';
  };
  within_limits: {
    accounts: boolean;
    posts: boolean;
    images: boolean;
  };
  quota_period: {
    start: string;
    end: string;
  };
}

export interface OAuthInitResponse {
  authorization_url: string;
  state: string;
}

export interface AvailableDestination {
  destination_id: string;
  destination_name: string;
  destination_type: 'profile' | 'page' | 'group';
  profile_image_url?: string;
  author_urn: string;
  scopes: string[];
}

export interface OAuthCallbackResponse {
  // New format (LinkedIn with destination chooser)
  platform?: string;
  destinations?: AvailableDestination[];
  oauth_data?: {
    access_token: string;
    expires_in: number;
  };

  // Old format (Facebook - auto-connect)
  success?: boolean;
  accounts?: Array<{
    id: string;
    platform: string;
    account_name: string;
    account_id: string;
    profile_image_url?: string;
  }>;
  message?: string;
}

export interface AccountsResponse {
  accounts: ConnectedAccount[];
  quota: QuotaInfo;
}

// ============================================================================
// API Functions
// ============================================================================

/**
 * Initiate OAuth flow for a social media platform
 */
export async function initiateOAuth(platform: SocialPlatform): Promise<OAuthInitResponse> {
  const response = await apiClient.get<OAuthInitResponse>(
    `/social/auth/${platform}/initiate`
  );
  return response.data;
}

/**
 * Handle OAuth callback (complete the flow)
 */
export async function handleOAuthCallback(
  platform: SocialPlatform,
  code: string,
  state: string
): Promise<OAuthCallbackResponse> {
  const response = await apiClient.get<OAuthCallbackResponse>(
    `/social/auth/${platform}/callback`,
    {
      params: { code, state },
    }
  );
  return response.data;
}

/**
 * Choose a specific destination to connect (for LinkedIn granular control)
 */
export async function chooseDestination(
  platform: SocialPlatform,
  destinationId: string,
  oauthData: { access_token: string; expires_in: number }
): Promise<ConnectedAccount> {
  const response = await apiClient.post<ConnectedAccount>('/social/choose-destination', {
    platform,
    destination_id: destinationId,
    oauth_data: oauthData,
  });
  return response.data;
}

/**
 * List all connected social media accounts
 */
export async function listConnectedAccounts(
  platform?: SocialPlatform
): Promise<AccountsResponse> {
  const response = await apiClient.get<AccountsResponse>('/social/accounts', {
    params: platform ? { platform } : {},
  });
  return response.data;
}

/**
 * Get details of a specific connected account
 */
export async function getConnectedAccount(accountId: string): Promise<ConnectedAccount> {
  const response = await apiClient.get<ConnectedAccount>(`/social/accounts/${accountId}`);
  return response.data;
}

/**
 * Verify that a connected account is still valid
 */
export async function verifyConnectedAccount(
  accountId: string
): Promise<{ success: boolean; message: string; verified_at: string }> {
  const response = await apiClient.post(`/social/accounts/${accountId}/verify`);
  return response.data;
}

/**
 * Disconnect (revoke) a social media account
 */
export async function disconnectAccount(
  accountId: string
): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.delete(`/social/accounts/${accountId}`);
  return response.data;
}

/**
 * Get current quota status and limits
 */
export async function getQuotaStatus(): Promise<QuotaStatus> {
  const response = await apiClient.get<QuotaStatus>('/social/quota');
  return response.data;
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Get platform display name
 */
export function getPlatformName(platform: SocialPlatform): string {
  const names: Record<SocialPlatform, string> = {
    facebook: 'Facebook',
    linkedin: 'LinkedIn',
  };
  return names[platform];
}

/**
 * Get platform color for UI theming
 */
export function getPlatformColor(platform: SocialPlatform): string {
  const colors: Record<SocialPlatform, string> = {
    facebook: '#1877F2', // Facebook Blue
    linkedin: '#0A66C2', // LinkedIn Blue
  };
  return colors[platform];
}

/**
 * Get status badge color
 */
export function getStatusColor(status: AccountStatus): string {
  const colors: Record<AccountStatus, string> = {
    active: 'green',
    expired: 'yellow',
    revoked: 'gray',
    error: 'red',
  };
  return colors[status];
}

/**
 * Get status display text
 */
export function getStatusText(status: AccountStatus): string {
  const texts: Record<AccountStatus, string> = {
    active: 'Active',
    expired: 'Expired',
    revoked: 'Disconnected',
    error: 'Error',
  };
  return texts[status];
}

/**
 * Check if account needs reverification
 */
export function needsReverification(account: ConnectedAccount): boolean {
  const expiresAt = new Date(account.token_expires_at);
  const now = new Date();
  const daysUntilExpiry = (expiresAt.getTime() - now.getTime()) / (1000 * 60 * 60 * 24);

  // Needs reverification if expiring within 7 days or already expired
  return daysUntilExpiry < 7 || account.status !== 'active';
}

/**
 * Format account type for display
 */
export function formatAccountType(type: AccountType): string {
  const types: Record<AccountType, string> = {
    page: 'Page',
    profile: 'Profile',
    group: 'Group',
  };
  return types[type];
}

/**
 * Open OAuth popup window
 */
export function openOAuthPopup(url: string, platform: SocialPlatform): Window | null {
  const width = 600;
  const height = 700;
  const left = window.screenX + (window.outerWidth - width) / 2;
  const top = window.screenY + (window.outerHeight - height) / 2;

  return window.open(
    url,
    `${platform}_oauth`,
    `width=${width},height=${height},left=${left},top=${top},toolbar=no,menubar=no,scrollbars=yes`
  );
}

// ============================================================================
// Service Object (for consistency with other services)
// ============================================================================

export const socialMediaService = {
  initiateOAuth,
  handleOAuthCallback,
  chooseDestination,
  listConnectedAccounts,
  getConnectedAccount,
  verifyConnectedAccount,
  disconnectAccount,
  getQuotaStatus,
  getPlatformName,
  getPlatformColor,
  getStatusColor,
  getStatusText,
  needsReverification,
  formatAccountType,
  openOAuthPopup,
};

export default socialMediaService;
