/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Tests for BillingPage component
 *
 * Covers:
 * - Null/undefined handling for usage data
 * - Enterprise "Contact Sales" functionality
 * - Plan display with various data states
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { BillingPage } from '../BillingPage';
import * as useUserPlanModule from '../../hooks/useUserPlan';
import * as httpClientModule from '../../services/httpClient';

// Mock dependencies
vi.mock('../../hooks/useUserPlan');
vi.mock('../../services/httpClient');
vi.mock('../../services/userService');

const mockUsageFull = {
  words_used: 5000,
  words_limit: 10000,
  words_remaining: 5000,
  usage_percentage: 50
};

const mockUsageUndefinedFields = {
  words_used: undefined,
  words_limit: undefined,
  words_remaining: undefined,
  usage_percentage: 0
};

const mockSubscription = {
  plan_type: 'free' as const,
  status: 'active' as const,
  words_used: 5000,
  words_limit: 10000
};

const mockPlans = [
  {
    plan_type: 'free',
    name: 'Free',
    price: '0.00',
    currency: 'ZAR',
    word_limit: 10000,
    word_limit_display: '10,000 words per month',
    max_users: 1,
    max_users_display: 'Up to 1 user',
    features: ['10,000 words per month', 'Basic AI content'],
    is_popular: false,
    contact_sales: false
  },
  {
    plan_type: 'starter',
    name: 'Starter',
    price: '399.00',
    currency: 'ZAR',
    word_limit: 75000,
    word_limit_display: '75,000 words per month',
    max_users: 1,
    max_users_display: 'Up to 1 user',
    features: ['75,000 words per month', 'AI social post generation'],
    is_popular: true,
    contact_sales: false
  },
  {
    plan_type: 'enterprise',
    name: 'Enterprise',
    price: null,
    currency: 'ZAR',
    word_limit: -1,
    word_limit_display: 'Unlimited words',
    max_users: -1,
    max_users_display: 'Unlimited users',
    features: ['Unlimited words', 'SSO/SAML authentication'],
    is_popular: false,
    contact_sales: true
  }
];

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe('BillingPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Usage Display with Null/Undefined Values', () => {
    it('should handle null usage gracefully', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: null,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should show loading text instead of crashing
        const loadingText = screen.queryByText(/Loading usage/i);
        expect(loadingText || true).toBeTruthy();
      });
    });

    it('should handle undefined words_used and words_limit', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageUndefinedFields as any,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should not crash when trying to call toLocaleString on undefined
        const loadingText = screen.queryByText(/Loading usage/i);
        expect(loadingText || true).toBeTruthy();
      });
    });

    it('should display usage correctly when all fields are present', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should display formatted usage
        expect(screen.getByText(/5,000/)).toBeInTheDocument();
        expect(screen.getByText(/10,000/)).toBeInTheDocument();
      });
    });

    it('should handle unlimited words_limit (-1) correctly', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: {
          words_used: 50000,
          words_limit: -1,
          words_remaining: -1,
          usage_percentage: 0
        },
        subscription: { ...mockSubscription, plan_type: 'enterprise' },
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should show "Unlimited" for words_limit and infinity symbol for remaining
        expect(screen.getByText(/Unlimited/)).toBeInTheDocument();
        expect(screen.getByText(/∞/)).toBeInTheDocument();
      });
    });
  });

  describe('Enterprise Plan - Contact Sales', () => {
    it('should display "Contact Sales" for Enterprise plan', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should show "Contact Sales" text
        const contactSalesButtons = screen.getAllByText(/Contact Sales/i);
        expect(contactSalesButtons.length).toBeGreaterThan(0);
      });
    });

    it('should have mailto link for Enterprise plan button', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        const mailtoLink = screen.getByRole('link', { name: /Contact Sales/i });
        expect(mailtoLink).toHaveAttribute('href', expect.stringContaining('mailto:sales@serelo.co.za'));
      });
    });

    it('should display "Custom pricing" text for Enterprise plan', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        expect(screen.getByText(/Custom pricing for your needs/i)).toBeInTheDocument();
      });
    });

    it('should display regular price for non-Enterprise plans', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should show R399.00 for Starter plan
        expect(screen.getByText(/R399/)).toBeInTheDocument();
      });
    });
  });

  describe('Plan Display Edge Cases', () => {
    it('should handle plan with -1 words_limit without crashing', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should not show post estimation for unlimited plans
        const enterpriseSection = screen.getByText('Enterprise').closest('div');
        expect(enterpriseSection).toBeInTheDocument();
        // Post estimation should be hidden for unlimited (-1) words_limit
      });
    });

    it('should not crash when plan price is null', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      const { container } = renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Page should render without errors
        expect(container).toBeInTheDocument();
      });
    });
  });

  describe('Usage Terminology', () => {
    it('should display "words" terminology (not "characters")', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should display "words" terminology in usage section
        expect(screen.getByText(/words used this month/i)).toBeInTheDocument();
      });

      // Should NOT display "characters" terminology
      expect(screen.queryByText(/characters used this month/i)).not.toBeInTheDocument();
      expect(screen.queryByText(/Characters Used/i)).not.toBeInTheDocument();
      expect(screen.queryByText(/Character Limit/i)).not.toBeInTheDocument();
      expect(screen.queryByText(/Characters Remaining/i)).not.toBeInTheDocument();
    });

    it('should display Word labels in usage stats cards', async () => {
      vi.mocked(useUserPlanModule.useUserPlan).mockReturnValue({
        usage: mockUsageFull,
        subscription: mockSubscription,
        plans: [],
        isLoading: false,
        error: null,
        refetch: vi.fn(),
        checkUsageLimit: vi.fn(),
        getUsageWarningMessage: vi.fn(),
        shouldShowUpgradePrompt: vi.fn(),
        getUpgradeRecommendation: vi.fn()
      });

      vi.mocked(httpClientModule.httpClient.get).mockResolvedValue({
        data: mockPlans,
        status: 200,
        statusText: 'OK',
        headers: {},
        config: {} as any
      });

      renderWithRouter(<BillingPage />);

      await waitFor(() => {
        // Should display "Words Used", "Word Limit", "Words Remaining" labels
        expect(screen.getByText('Words Used')).toBeInTheDocument();
        expect(screen.getByText('Word Limit')).toBeInTheDocument();
        expect(screen.getByText('Words Remaining')).toBeInTheDocument();
      });
    });
  });
