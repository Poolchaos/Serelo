/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Publishing Profiles Service
 * Handles grouping of social media accounts for batch publishing
 */

import apiClient from './apiClient';
import { ConnectedAccount } from './socialMediaService';

// ============================================================================
// Types
// ============================================================================

export interface PublishingProfile {
  id: string;
  name: string;
  description?: string;
  accountIds: string[];
  accounts: ConnectedAccount[];
  isDefault: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface PublishingProfileCreate {
  name: string;
  description?: string;
  accountIds: string[];
  isDefault?: boolean;
}

export interface PublishingProfileUpdate {
  name?: string;
  description?: string;
  accountIds?: string[];
  isDefault?: boolean;
}

export interface ProfilesResponse {
  profiles: PublishingProfile[];
}

// ============================================================================
// API Functions
// ============================================================================

/**
 * Create a new publishing profile
 */
export async function createPublishingProfile(
  data: PublishingProfileCreate
): Promise<PublishingProfile> {
  const response = await apiClient.post<PublishingProfile>('/social/profiles', data);
  return response.data;
}

/**
 * List all publishing profiles for the current user
 */
export async function listPublishingProfiles(): Promise<PublishingProfile[]> {
  const response = await apiClient.get<ProfilesResponse>('/social/profiles');
  return response.data.profiles;
}

/**
 * Get details of a specific publishing profile
 */
export async function getPublishingProfile(profileId: string): Promise<PublishingProfile> {
  const response = await apiClient.get<PublishingProfile>(`/social/profiles/${profileId}`);
  return response.data;
}

/**
 * Update a publishing profile
 */
export async function updatePublishingProfile(
  profileId: string,
  data: PublishingProfileUpdate
): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.put(`/social/profiles/${profileId}`, data);
  return response.data;
}

/**
 * Delete a publishing profile
 */
export async function deletePublishingProfile(
  profileId: string
): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.delete(`/social/profiles/${profileId}`);
  return response.data;
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Get platform distribution for a profile
 */
export function getProfilePlatformDistribution(profile: PublishingProfile): Record<string, number> {
  const distribution: Record<string, number> = {};

  profile.accounts.forEach((account) => {
    distribution[account.platform] = (distribution[account.platform] || 0) + 1;
  });

  return distribution;
}

/**
 * Check if profile has any accounts from a specific platform
 */
export function profileHasPlatform(profile: PublishingProfile, platform: string): boolean {
  return profile.accounts.some((account) => account.platform === platform);
}

/**
 * Get account count for a profile
 */
export function getProfileAccountCount(profile: PublishingProfile): number {
  return profile.accounts.length;
}
