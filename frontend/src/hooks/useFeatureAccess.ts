/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Feature Access Hook
 *
 * Provides client-side feature gating based on user's subscription plan.
 * Used to show/hide UI elements and redirect users to billing page.
 *
 * Note: This is UI-level gating only. Backend enforcement is critical.
 */
import { useUserPlan } from './useUserPlan';

export enum Feature {
  // Core features (available to all)
  SINGLE_POST_GENERATION = 'single_post_generation',
  CORE_SEO_METADATA = 'core_seo_metadata',
  BASIC_EXPORT = 'basic_export',
  VOICE_PRESETS = 'voice_presets',
  CUSTOM_INSTRUCTIONS = 'custom_instructions',

  // Starter+ features
  BULK_GENERATION = 'bulk_generation',
  WORDPRESS_PUBLISHING = 'wordpress_publishing',
  CUSTOM_TEMPLATES = 'custom_templates',
  POST_REGENERATION = 'post_regeneration',
  ADVANCED_SEO_ANALYSIS = 'advanced_seo_analysis',
  HTML_EXPORT = 'html_export',
  ZIP_EXPORT = 'zip_export',

  // Professional features
  TEAM_COLLABORATION = 'team_collaboration',
  ADVANCED_ANALYTICS = 'advanced_analytics',
  WHITE_LABEL_EXPORTS = 'white_label_exports',
  INCREASED_RATE_LIMITS = 'increased_rate_limits',
  API_KEY_ACCESS = 'api_key_access',
  PRIORITY_SUPPORT = 'priority_support',
}

// Feature to plan mapping (must match backend)
const FEATURE_PLANS: Record<Feature, string[]> = {
  // Core features (Free, Starter, Pro)
  [Feature.SINGLE_POST_GENERATION]: ['free', 'starter', 'pro'],
  [Feature.CORE_SEO_METADATA]: ['free', 'starter', 'pro'],
  [Feature.BASIC_EXPORT]: ['free', 'starter', 'pro'],
  [Feature.VOICE_PRESETS]: ['free', 'starter', 'pro'],
  [Feature.CUSTOM_INSTRUCTIONS]: ['free', 'starter', 'pro'],

  // Starter+ features
  [Feature.BULK_GENERATION]: ['starter', 'pro'],
  [Feature.WORDPRESS_PUBLISHING]: ['starter', 'pro'],
  [Feature.CUSTOM_TEMPLATES]: ['starter', 'pro'],
  [Feature.POST_REGENERATION]: ['starter', 'pro'],
  [Feature.ADVANCED_SEO_ANALYSIS]: ['starter', 'pro'],
  [Feature.HTML_EXPORT]: ['starter', 'pro'],
  [Feature.ZIP_EXPORT]: ['starter', 'pro'],

  // Professional features
  [Feature.TEAM_COLLABORATION]: ['pro'],
  [Feature.ADVANCED_ANALYTICS]: ['pro'],
  [Feature.WHITE_LABEL_EXPORTS]: ['pro'],
  [Feature.INCREASED_RATE_LIMITS]: ['pro'],
  [Feature.API_KEY_ACCESS]: ['pro'],
  [Feature.PRIORITY_SUPPORT]: ['pro'],
};

// Bulk generation limits by plan
export const BULK_GENERATION_LIMITS: Record<string, number> = {
  free: 0,
  starter: 100,
  pro: 500,
};

/**
 * Check if user has access to a specific feature.
 *
 * @param feature - Feature to check
 * @returns true if user's plan includes the feature, false otherwise
 *
 * @example
 * ```tsx
 * const hasBulkAccess = useFeatureAccess(Feature.BULK_GENERATION);
 * if (!hasBulkAccess) {
 *   return <UpgradePrompt />;
 * }
 * ```
 */
export function useFeatureAccess(feature: Feature): boolean {
  const { subscription } = useUserPlan();

  // Get user's current plan (default to 'free')
  const userPlan = subscription?.plan_type?.toLowerCase() || 'free';

  // Check if plan has access to feature
  const allowedPlans = FEATURE_PLANS[feature] || [];
  return allowedPlans.includes(userPlan);
}

/**
 * Get the bulk generation limit for user's current plan.
 *
 * @returns Maximum posts allowed per bulk request
 */
export function useBulkGenerationLimit(): number {
  const { subscription } = useUserPlan();
  const userPlan = subscription?.plan_type?.toLowerCase() || 'free';
  return BULK_GENERATION_LIMITS[userPlan] || 0;
}

/**
 * Check if user has white-label access (Professional only).
 *
 * @returns true if Professional tier, false otherwise
 */
export function useWhiteLabelAccess(): boolean {
  const { subscription } = useUserPlan();
  const userPlan = subscription?.plan_type?.toLowerCase() || 'free';
  return userPlan === 'pro';
}

/**
 * Get user's current plan tier.
 *
 * @returns 'free', 'starter', or 'pro'
 */
export function useCurrentPlan(): 'free' | 'starter' | 'pro' {
  const { subscription } = useUserPlan();
  const planType = subscription?.plan_type?.toLowerCase();

  if (planType === 'starter') return 'starter';
  if (planType === 'pro') return 'pro';
  return 'free';
}
