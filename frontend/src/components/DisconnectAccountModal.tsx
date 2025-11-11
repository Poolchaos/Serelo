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

import { AlertTriangle } from 'lucide-react';
import { ConnectedAccount } from '../services/socialMediaService';
import { Modal } from './common/Modal';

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
  if (!account) return null;

  const platformName = account.platform.charAt(0).toUpperCase() + account.platform.slice(1);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Disconnect ${platformName} Account?`}
      size="sm"
      loading={isLoading}
      footer={
        <div className="flex gap-3">
          <button
            onClick={onClose}
            className="flex-1 px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg text-neutral-700 dark:text-neutral-300 font-medium hover:bg-neutral-50 dark:hover:bg-neutral-700 transition-colors disabled:opacity-50"
            disabled={isLoading}
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="flex-1 px-4 py-2 bg-error-600 dark:bg-error-500 text-white rounded-lg font-medium hover:bg-error-700 dark:hover:bg-error-600 transition-colors disabled:opacity-50"
            disabled={isLoading}
          >
            {isLoading ? 'Disconnecting...' : 'Disconnect'}
          </button>
        </div>
      }
    >
      {/* Icon */}
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-error-100 dark:bg-error-900/30">
        <AlertTriangle className="h-6 w-6 text-error-600 dark:text-error-400" />
      </div>

      {/* Account info */}
      <div className="mb-4 rounded-lg bg-neutral-50 dark:bg-neutral-800 p-3">
        <div className="flex items-center gap-3">
          {account.profile_image_url && (
            <img
              src={account.profile_image_url}
              alt={account.account_name}
              className="h-10 w-10 rounded-full"
            />
          )}
          <div>
            <p className="font-medium text-neutral-900 dark:text-white">{account.account_name}</p>
            <p className="text-sm text-neutral-500 dark:text-neutral-400">
              {platformName} • {account.account_type}
            </p>
          </div>
        </div>
      </div>

      {/* Warning message */}
      <div className="mb-2 space-y-2 text-sm text-neutral-600 dark:text-neutral-400">
        <p>
          This will disconnect your {platformName} account from Serelo. You won't be able to:
        </p>
        <ul className="list-disc list-inside space-y-1 ml-2">
          <li>Publish new posts to this account</li>
          <li>View analytics for this account</li>
          <li>Use this account in publishing profiles</li>
        </ul>
        <p className="mt-3 text-warning-600 dark:text-warning-400 font-medium flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 flex-shrink-0" />
          <span>Any scheduled posts for this account will be cancelled.</span>
        </p>
      </div>
    </Modal>
  );
}
