/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Billing Success Page
 * Handles successful payment callback from Paystack
 */
import { useEffect, useState, useCallback, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Layout } from '../components/layout/Layout';
import { toast } from 'react-hot-toast';
import { siteConfig } from '../config/site';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'BillingSuccessPage' });

export function BillingSuccessPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [isVerifying, setIsVerifying] = useState(true);
  const [verificationStatus, setVerificationStatus] = useState<'pending' | 'success' | 'failed'>('pending');
  const hasVerified = useRef(false);

  const verifyPayment = useCallback(async (reference: string) => {
    try {
      const response = await fetch(`/api/v1/billing/verify-payment/${reference}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
      });

      if (response.ok) {
        setVerificationStatus('success');
        toast.success('Payment successful! Your subscription has been activated.');
        // Notify other components (e.g. Header) to refresh plan data
        window.dispatchEvent(new Event('subscription-updated'));
      } else {
        const errorData = await response.json().catch(() => ({}));
        const detail = errorData.detail;
        const errorMessage = typeof detail === 'string'
          ? detail
          : (detail?.message || 'Payment verification failed');
        setVerificationStatus('failed');
        toast.error(errorMessage);
      }
    } catch (error) {
      log.error('Error verifying payment', { error, reference });
      setVerificationStatus('failed');
      toast.error('Unable to verify payment. Please contact support.');
    } finally {
      setIsVerifying(false);
    }
  }, []);

  useEffect(() => {
    document.title = 'Payment Processing - Serelo';

    // Prevent duplicate verification in React Strict Mode
    if (hasVerified.current) {
      return;
    }

    const reference = searchParams.get('reference') || searchParams.get('trxref');

    if (!reference) {
      toast.error('Invalid payment reference');
      navigate('/billing');
      return;
    }

    hasVerified.current = true;
    verifyPayment(reference);
  }, [searchParams, navigate, verifyPayment]);

  return (
    <Layout>
      <div className="max-w-2xl mx-auto">
        {/* Verification Status Card */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-8">
          {isVerifying && (
            <div className="text-center">
              <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 rounded-full mb-4">
                <svg className="animate-spin h-8 w-8 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">Verifying Payment</h2>
              <p className="text-gray-600">Please wait while we confirm your payment...</p>
            </div>
          )}

          {!isVerifying && verificationStatus === 'success' && (
            <div className="text-center">
              <div className="inline-flex items-center justify-center w-16 h-16 bg-green-100 rounded-full mb-4">
                <svg className="h-8 w-8 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">Payment Successful!</h2>
              <p className="text-gray-600 mb-6">
                Your subscription has been activated. You now have access to all premium features.
              </p>
              <button
                onClick={() => navigate('/billing')}
                className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-md font-medium transition-colors shadow-sm"
              >
                Go to Billing Dashboard
              </button>
            </div>
          )}

          {!isVerifying && verificationStatus === 'failed' && (
            <div className="text-center">
              <div className="inline-flex items-center justify-center w-16 h-16 bg-red-100 rounded-full mb-4">
                <svg className="h-8 w-8 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">Verification Failed</h2>
              <p className="text-gray-600 mb-6">
                We couldn't verify your payment. If you were charged, please contact support.
              </p>
              <div className="flex gap-4 justify-center">
                <button
                  onClick={() => navigate('/billing')}
                  className="px-6 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md font-medium transition-colors"
                >
                  Back to Billing
                </button>
                <a
                  href={`mailto:${siteConfig.emails.support}`}
                  className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-md font-medium transition-colors"
                >
                  Contact Support
                </a>
              </div>
            </div>
          )}
        </div>

        {/* Help Section */}
        <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-blue-900 mb-2">Need Help?</h3>
          <p className="text-sm text-blue-700">
            If you have any questions about your payment or subscription, please contact us at{' '}
            <a href={`mailto:${siteConfig.emails.support}`} className="underline">
              {siteConfig.emails.support}
            </a>
          </p>
        </div>
      </div>
    </Layout>
  );
}
