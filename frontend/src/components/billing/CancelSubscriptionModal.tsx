/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Cancel Subscription Modal Component
 * Confirms subscription cancellation with reason collection
 */
import { useState } from 'react';
import { X } from 'lucide-react';

interface CancelSubscriptionModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (reason?: string) => Promise<void>;
  nextBillingDate?: string;
  planName?: string;
}

export function CancelSubscriptionModal({
  isOpen,
  onClose,
  onConfirm,
  nextBillingDate,
  planName,
}: CancelSubscriptionModalProps) {
  const [reason, setReason] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen) return null;

  const handleConfirm = async () => {
    setIsSubmitting(true);
    try {
      await onConfirm(reason || undefined);
      onClose();
    } catch (error) {
      // Error handling done in parent
    } finally {
      setIsSubmitting(false);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-ZA', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto" onClick={onClose}>
      <div className="flex min-h-screen items-center justify-center p-4">
        {/* Backdrop */}
        <div
          className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
          data-testid="cancel-subscription-backdrop"
          aria-hidden="true"
        />

        {/* Modal */}
        <div
          className="relative bg-white rounded-lg shadow-xl max-w-md w-full p-4 sm:p-6 z-10"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg sm:text-xl font-semibold text-gray-900">
              Cancel Subscription
            </h2>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 transition-colors p-1"
              aria-label="Close modal"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Content */}
          <div className="space-y-4">
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3 sm:p-4">
              <p className="text-sm text-yellow-800">
                <strong>Your subscription will be cancelled</strong>
              </p>
              <p className="text-sm text-yellow-700 mt-2">
                You'll continue to have access to {planName || 'your plan'} features until{' '}
                {nextBillingDate ? formatDate(nextBillingDate) : 'the end of your billing period'}.
                After that, your account will be downgraded to the Free plan.
              </p>
            </div>

            {/* Optional reason */}
            <div>
              <label htmlFor="cancel-reason" className="block text-sm font-medium text-gray-700 mb-2">
                Why are you cancelling? (Optional)
              </label>
              <select
                id="cancel-reason"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="w-full px-3 py-2.5 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 text-sm sm:text-base"
                disabled={isSubmitting}
              >
                <option value="">Select a reason...</option>
                <option value="too_expensive">Too expensive</option>
                <option value="not_using">Not using enough</option>
                <option value="missing_features">Missing features I need</option>
                <option value="switching_service">Switching to another service</option>
                <option value="temporary_pause">Just need a temporary pause</option>
                <option value="other">Other</option>
              </select>
            </div>

            <p className="text-xs text-gray-500">
              You can resubscribe at any time from the Billing page.
            </p>
          </div>

          {/* Actions */}
          <div className="mt-6 flex flex-col sm:flex-row gap-3">
            <button
              onClick={onClose}
              disabled={isSubmitting}
              className="flex-1 px-4 py-3 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50 font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed text-sm sm:text-base"
            >
              Keep Subscription
            </button>
            <button
              onClick={handleConfirm}
              disabled={isSubmitting}
              className="flex-1 px-4 py-3 bg-red-600 text-white rounded-md hover:bg-red-700 font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed text-sm sm:text-base"
            >
              {isSubmitting ? 'Cancelling...' : 'Cancel Subscription'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
