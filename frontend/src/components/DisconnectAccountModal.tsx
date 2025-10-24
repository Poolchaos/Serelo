/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Disconnect Account Confirmation Modal
 *
 * Displays a confirmation dialog before disconnecting a social media account.
 * Shows account details and warnings about scheduled posts.
 */

import { X, AlertTriangle } from 'lucide-react';
import { ConnectedAccount } from '../services/socialMediaService';

interface DisconnectAccountModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  account: ConnectedAccount | null;
  isLoading?: boolean;
}

export function DisconnectAccountModal({
  isOpen,
  onClose,
  onConfirm,
  account,
  isLoading = false,
}: DisconnectAccountModalProps) {
  if (!isOpen || !account) return null;

  const platformName = account.platform.charAt(0).toUpperCase() + account.platform.slice(1);

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative w-full max-w-md transform rounded-lg bg-white p-6 shadow-xl transition-all">
          {/* Close button */}
          <button
            onClick={onClose}
            className="absolute right-4 top-4 text-gray-400 hover:text-gray-600"
            disabled={isLoading}
          >
            <X className="h-5 w-5" />
          </button>

          {/* Icon */}
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-100">
            <AlertTriangle className="h-6 w-6 text-red-600" />
          </div>

          {/* Title */}
          <h3 className="text-lg font-semibold text-gray-900 mb-2">
            Disconnect {platformName} Account?
          </h3>

          {/* Account info */}
          <div className="mb-4 rounded-lg bg-gray-50 p-3">
            <div className="flex items-center gap-3">
              {account.profile_image_url && (
                <img
                  src={account.profile_image_url}
                  alt={account.account_name}
                  className="h-10 w-10 rounded-full"
                />
              )}
              <div>
                <p className="font-medium text-gray-900">{account.account_name}</p>
                <p className="text-sm text-gray-500">
                  {platformName} • {account.account_type}
                </p>
              </div>
            </div>
          </div>

          {/* Warning message */}
          <div className="mb-6 space-y-2 text-sm text-gray-600">
            <p>
              This will disconnect your {platformName} account from Serelo. You won't be able to:
            </p>
            <ul className="list-disc list-inside space-y-1 ml-2">
              <li>Publish new posts to this account</li>
              <li>View analytics for this account</li>
              <li>Use this account in publishing profiles</li>
            </ul>
            <p className="mt-3 text-amber-600 font-medium flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 flex-shrink-0" />
              <span>Any scheduled posts for this account will be cancelled.</span>
            </p>
          </div>

          {/* Actions */}
          <div className="flex gap-3">
            <button
              onClick={onClose}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-gray-700 font-medium hover:bg-gray-50 transition-colors disabled:opacity-50"
              disabled={isLoading}
            >
              Cancel
            </button>
            <button
              onClick={onConfirm}
              className="flex-1 px-4 py-2 bg-red-600 text-white rounded-lg font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
              disabled={isLoading}
            >
              {isLoading ? 'Disconnecting...' : 'Disconnect'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
