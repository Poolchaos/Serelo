/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Edit Post Modal
 *
 * Modal for editing a scheduled post's content, scheduled time, and target accounts.
 */

import { useState, useEffect } from 'react';
import { X, Calendar, Loader2 } from 'lucide-react';
import type { ScheduledPost } from '../../services/scheduledPostService';

interface EditPostModalProps {
  post: ScheduledPost;
  onClose: () => void;
  onSave: (data: { content?: string; scheduledFor?: string; accountIds?: string[] }) => Promise<void>;
}

export default function EditPostModal({ post, onClose, onSave }: EditPostModalProps) {
  const [content, setContent] = useState(post.content);
  const [scheduledDate, setScheduledDate] = useState('');
  const [scheduledTime, setScheduledTime] = useState('');
  const [selectedAccounts, setSelectedAccounts] = useState<string[]>(post.accountIds);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize date/time from post.scheduledFor
  useEffect(() => {
    // Removed console.log
    const date = new Date(post.scheduledFor);
    // Removed console.log - UTC String
    // Removed console.log - Local String
    // Removed console.log - Hours/Minutes

    // Format in local timezone for display
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');

    // Removed console.log

    setScheduledDate(`${year}-${month}-${day}`);
    setScheduledTime(`${hours}:${minutes}`);
  }, [post.scheduledFor]);

  const handleSave = async () => {
    try {
      setSaving(true);
      setError(null);

      // Build the scheduled datetime in LOCAL timezone
      // Then convert to UTC ISO string for the API
      const [year, month, day] = scheduledDate.split('-').map(Number);
      const [hours, minutes] = scheduledTime.split(':').map(Number);

      const scheduledFor = new Date(year, month - 1, day, hours, minutes);

      // Validate future date
      if (scheduledFor <= new Date()) {
        setError('Scheduled time must be in the future');
        return;
      }

      // Only send changed fields
      const updates: { content?: string; scheduledFor?: string; accountIds?: string[] } = {};

      if (content !== post.content) {
        updates.content = content;
      }

      // Compare the ISO strings to detect changes
      const currentScheduledFor = new Date(post.scheduledFor);
      if (scheduledFor.getTime() !== currentScheduledFor.getTime()) {
        updates.scheduledFor = scheduledFor.toISOString();
      }

      if (JSON.stringify(selectedAccounts.sort()) !== JSON.stringify(post.accountIds.sort())) {
        updates.accountIds = selectedAccounts;
      }

      // Call the save handler
      await onSave(updates);

      onClose();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to update post';
      setError(message);
      throw err;
    } finally {
      setSaving(false);
    }
  };

  const handleAccountToggle = (accountId: string) => {
    if (selectedAccounts.includes(accountId)) {
      setSelectedAccounts(selectedAccounts.filter(id => id !== accountId));
    } else {
      setSelectedAccounts([...selectedAccounts, accountId]);
    }
  };

  const characterCount = content.length;
  const maxLength = 3000;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-xl font-semibold text-gray-900">Edit Scheduled Post</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4">
              <p className="text-sm text-red-800">{error}</p>
            </div>
          )}

          {/* Content Editor */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Post Content
            </label>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
              rows={8}
              maxLength={maxLength}
              placeholder="What would you like to share?"
            />
            <div className="flex items-center justify-between mt-2">
              <p className="text-xs text-gray-500">
                {characterCount} / {maxLength} characters
              </p>
              {characterCount > maxLength * 0.9 && (
                <p className="text-xs text-amber-600">Approaching character limit</p>
              )}
            </div>
          </div>

          {/* Scheduled Date & Time */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Scheduled Date
              </label>
              <div className="relative">
                <Calendar className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                <input
                  type="date"
                  value={scheduledDate}
                  onChange={(e) => setScheduledDate(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Scheduled Time
              </label>
              <input
                type="time"
                value={scheduledTime}
                onChange={(e) => setScheduledTime(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>

          {/* Target Accounts */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-3">
              Target Accounts
            </label>
            <div className="space-y-2">
              {post.accounts.map((account) => (
                <label
                  key={account.id}
                  className="flex items-center p-3 bg-gray-50 rounded-lg hover:bg-gray-100 cursor-pointer transition-colors"
                >
                  <input
                    type="checkbox"
                    checked={selectedAccounts.includes(account.id)}
                    onChange={() => handleAccountToggle(account.id)}
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                  />
                  <div className="ml-3 flex items-center gap-3">
                    {account.profile_image_url && (
                      <img
                        src={account.profile_image_url}
                        alt={account.account_name}
                        className="w-8 h-8 rounded-full"
                      />
                    )}
                    <div>
                      <p className="text-sm font-medium text-gray-900">{account.account_name}</p>
                      <p className="text-xs text-gray-500 capitalize">{account.platform}</p>
                    </div>
                  </div>
                </label>
              ))}
            </div>
            {selectedAccounts.length === 0 && (
              <p className="text-sm text-red-600 mt-2">At least one account must be selected</p>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-gray-200 bg-gray-50">
          <button
            onClick={onClose}
            disabled={saving}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving || selectedAccounts.length === 0}
            className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {saving ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Saving...
              </>
            ) : (
              'Save Changes'
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
