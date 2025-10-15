/**
 * Billing and Subscription Management Page
 * Handles plan selection, payment processing, and subscription management
 */
import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { useUserPlan } from '../hooks/useUserPlan';
import { toast } from 'react-hot-toast';

interface PlanTier {
  id: string;
  name: string;
  price: number;
  currency: string;
  posts_limit: number;
  features: string[];
  popular?: boolean;
}

interface ApiPlan {
  plan_type: string;
  name: string;
  price: string;
  post_limit: number;
  features: string[];
  is_popular?: boolean;
}

export function BillingPage() {
  const { usage, subscription } = useUserPlan();
  const [isLoading, setIsLoading] = useState(false);
  const [plans, setPlans] = useState<PlanTier[]>([]);

  useEffect(() => {
    document.title = 'Billing - Serelo';
    loadPlans();
  }, []);

  const loadPlans = async () => {
    try {
      const response = await fetch('/api/v1/billing/plans', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        // API returns array directly, not wrapped in object
        // Map plan_type to id for frontend consistency
        const mappedPlans = data.map((plan: ApiPlan) => ({
          id: plan.plan_type,
          name: plan.name,
          price: parseFloat(plan.price),
          currency: 'ZAR',
          posts_limit: plan.post_limit,
          features: plan.features,
          popular: plan.is_popular || false
        }));
        setPlans(mappedPlans);
      }
    } catch (error) {
      console.error('Error loading plans:', error);
      // Fallback to static plans (accurate as of 2025-10-14)
      setPlans([
        {
          id: 'free',
          name: 'Free',
          price: 0,
          currency: 'ZAR',
          posts_limit: 10,
          features: [
            '10 posts per month',
            'Single post generation',
            'Core SEO metadata',
            '4 voice presets',
            'Basic HTML/Markdown export',
            'Community support'
          ]
        },
        {
          id: 'starter',
          name: 'Starter',
          price: 450,
          currency: 'ZAR',
          posts_limit: 100,
          features: [
            '100 posts per month',
            'Bulk CSV generation (100 posts/batch)',
            'WordPress publishing',
            'Post regeneration',
            'HTML/Markdown/ZIP export',
            'Advanced SEO analysis',
            'Email support'
          ],
          popular: true
        },
        {
          id: 'pro',
          name: 'Pro',
          price: 1200,
          currency: 'ZAR',
          posts_limit: 250,
          features: [
            '250 posts per month',
            'Everything in Starter',
            'Bulk generation (500 posts/batch)',
            'White-label exports (no branding)',
            'Increased rate limits (50/hr)',
            'Priority support',
            '🚀 Team collaboration (coming soon)',
            '🚀 Advanced analytics (coming soon)'
          ]
        }
      ]);
    }
  };

  const handleUpgrade = async (planId: string) => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/billing/checkout', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify({ plan_type: planId }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        // Handle both string and object detail formats
        let errorMessage = 'Failed to create checkout session';
        if (typeof errorData.detail === 'string') {
          errorMessage = errorData.detail;
        } else if (errorData.detail?.message) {
          errorMessage = errorData.detail.message;
        }
        toast.error(errorMessage);
        return;
      }

      const data = await response.json();
      if (data.checkout_url) {
        window.location.href = data.checkout_url;
      } else {
        toast.error('Checkout URL not received. Please try again.');
      }
    } catch (error) {
      console.error('Error creating checkout:', error);
      toast.error('Unable to connect to payment service. Please check your connection and try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const formatCurrency = (amount: number, currency: string = 'ZAR') => {
    return new Intl.NumberFormat('en-ZA', {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 0,
    }).format(amount);
  };

  return (
    <Layout>
      <div className="space-y-8">
        {/* Header */}
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Billing & Plans</h1>
          <p className="text-gray-600 mt-2">
            Choose the perfect plan for your content generation needs
          </p>
        </div>

        {/* Current Plan Status */}
        {subscription && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-blue-900">
                  Current Plan: {subscription.plan_type.charAt(0).toUpperCase() + subscription.plan_type.slice(1)}
                </h3>
                <p className="text-blue-700">
                  {usage && (
                    <>
                      {usage.posts_used}/{usage.posts_limit} posts used this month
                      ({usage.posts_remaining} remaining)
                    </>
                  )}
                </p>
              </div>
              {subscription.plan_type !== 'free' && subscription.next_billing_date && (
                <div className="text-sm text-blue-700">
                  <p>Next billing: {new Date(subscription.next_billing_date).toLocaleDateString('en-ZA')}</p>
                  <p>Status: {subscription.status}</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Usage Stats */}
        {usage && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <svg className="h-8 w-8 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Posts Used</p>
                  <p className="text-2xl font-bold text-gray-900">{usage.posts_used}</p>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <svg className="h-8 w-8 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                  </svg>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Monthly Limit</p>
                  <p className="text-2xl font-bold text-gray-900">{usage.posts_limit}</p>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <svg className="h-8 w-8 text-orange-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Remaining</p>
                  <p className="text-2xl font-bold text-gray-900">{usage.posts_remaining}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Plans Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {plans.map((plan) => (
            <div
              key={plan.id}
              className={`relative bg-white rounded-lg border-2 p-8 ${
                plan.popular
                  ? 'border-blue-500 shadow-lg transform scale-105'
                  : 'border-gray-200 shadow-sm'
              }`}
            >
              {plan.popular && (
                <div className="absolute top-0 left-1/2 transform -translate-x-1/2 -translate-y-1/2">
                  <span className="bg-blue-500 text-white px-4 py-1 text-sm font-medium rounded-full">
                    Most Popular
                  </span>
                </div>
              )}

              <div className="text-center">
                <h3 className="text-2xl font-bold text-gray-900">{plan.name}</h3>
                <div className="mt-4">
                  <span className="text-4xl font-bold text-gray-900">
                    {formatCurrency(plan.price)}
                  </span>
                  <span className="text-gray-500">/month</span>
                </div>
                <p className="mt-2 text-sm text-gray-600">
                  {plan.posts_limit} posts per month
                </p>
              </div>

              <ul className="mt-8 space-y-4">
                {plan.features.map((feature, index) => (
                  <li key={index} className="flex items-start">
                    <svg className="flex-shrink-0 h-5 w-5 text-green-500 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="ml-3 text-sm text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              <div className="mt-8">
                {subscription?.plan_type === plan.id ? (
                  <button
                    disabled
                    className="w-full bg-gray-100 text-gray-500 py-3 px-4 rounded-md font-medium cursor-not-allowed"
                  >
                    Current Plan
                  </button>
                ) : plan.id === 'free' ? (
                  <button
                    disabled
                    className="w-full bg-gray-100 text-gray-500 py-3 px-4 rounded-md font-medium cursor-not-allowed"
                  >
                    Free Plan
                  </button>
                ) : (
                  <button
                    onClick={() => handleUpgrade(plan.id)}
                    disabled={isLoading}
                    className={`w-full py-3 px-4 rounded-md font-medium transition-colors ${
                      plan.popular
                        ? 'bg-blue-600 hover:bg-blue-700 text-white'
                        : 'bg-gray-900 hover:bg-gray-800 text-white'
                    } disabled:opacity-50 disabled:cursor-not-allowed`}
                  >
                    {isLoading ? 'Processing...' : `Upgrade to ${plan.name}`}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Payment Info */}
        <div className="bg-gray-50 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Payment Information</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm text-gray-600">
            <div>
              <h4 className="font-medium text-gray-900 mb-2">Secure Payments</h4>
              <ul className="space-y-1">
                <li>• Powered by Paystack</li>
                <li>• PCI DSS compliant</li>
                <li>• 256-bit SSL encryption</li>
                <li>• Support for all major cards</li>
              </ul>
            </div>
            <div>
              <h4 className="font-medium text-gray-900 mb-2">Billing Details</h4>
              <ul className="space-y-1">
                <li>• Monthly billing cycle</li>
                <li>• Cancel anytime</li>
                <li>• Automatic renewal</li>
                <li>• Invoices via email</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
}