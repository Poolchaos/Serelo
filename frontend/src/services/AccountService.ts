/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Account Service
 *
 * Handles account lifecycle operations: deletion, status checks, and data
 * subject requests (POPIA / GDPR). Wraps the backend's hard-delete cascade
 * which performs 13 steps including Paystack subscription cancellation,
 * OAuth revocation, S3 file deletion, and pseudonymised billing retention.
 */
import apiClient from './apiClient';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface DeletionRequest {
  /** Optional reason for leaving (shown to the user in a dropdown). */
  reason?: string;
  /**
   * If `true`, the backend skips the 30-day grace period and triggers an
   * immediate hard delete (Paystack cancel → data wipe → confirmation email).
   */
  immediate?: boolean;
}

export interface DeletionRequestResult {
  message: string;
  /** ISO-8601 timestamp of when the hard delete is scheduled. */
  scheduled_for: string;
}

export interface DeletionStatus {
  status: 'active' | 'pending_deletion' | 'deleted';
  is_deletion_pending: boolean;
  message: string;
  can_cancel?: boolean;
  deletion_requested_at?: string;
  deletion_scheduled_at?: string;
  deletion_reason?: string;
  deletion_info?: {
    requested_at?: string;
    hard_delete_at?: string;
    reason?: string;
  };
}

export interface CancelDeletionResult {
  message: string;
}

// ---------------------------------------------------------------------------
// Service
// ---------------------------------------------------------------------------

class AccountService {
  /**
   * Request account deletion.
   *
   * **Default (immediate = false):**
   *   Sets account status to `pending_deletion` with a 30-day grace period.
   *   During the grace period the user can still log in and cancel.
   *
   * **Immediate (immediate = true):**
   *   Triggers the full hard-delete cascade right now:
   *     1. Cancels all Paystack subscriptions via API
   *     2. Revokes OAuth tokens (Google, GitHub, Facebook, LinkedIn)
   *     3. Deletes WordPress connections & encrypted credentials
   *     4. Deletes all projects, posts, source files (S3 + MongoDB)
   *     5. Deletes usage records, scheduled posts, jobs
   *     6. Pseudonymises payment transactions (7-year ZA tax retention)
   *     7. Pseudonymises audit logs (90-day retention)
   *     8. Sends deletion confirmation email
   *     9. Permanently deletes user record from MongoDB
   */
  async requestDeletion(
    options: DeletionRequest = {}
  ): Promise<DeletionRequestResult> {
    const { reason, immediate = false } = options;
    const response = await apiClient.post<DeletionRequestResult>(
      '/users/me/request-deletion',
      { reason, immediate }
    );
    return response.data;
  }

  /**
   * Cancel a pending deletion request (within the 30-day grace period).
   * Restores the account to `active` status.
   */
  async cancelDeletion(): Promise<CancelDeletionResult> {
    const response = await apiClient.post<CancelDeletionResult>(
      '/users/me/cancel-deletion'
    );
    return response.data;
  }

  /**
   * Get the current deletion status of the authenticated account.
   *
   * Possible states:
   *   - `active`            — no deletion in progress
   *   - `pending_deletion`  — grace period countdown (can_cancel = true)
   *   - `deleted`           — account has been permanently removed
   */
  async getDeletionStatus(): Promise<DeletionStatus> {
    const response = await apiClient.get<DeletionStatus>(
      '/users/me/deletion-status'
    );
    return response.data;
  }
}

export const accountService = new AccountService();
