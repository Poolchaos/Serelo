/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { format } from 'date-fns';
import { Calendar, Clock, ArrowRight } from 'lucide-react';

interface RescheduleConfirmModalProps {
  isOpen: boolean;
  postTitle: string;
  oldDate: Date;
  newDate: Date;
  onConfirm: () => void;
  onCancel: () => void;
  loading?: boolean;
}

/**
 * Confirmation modal for rescheduling posts via drag-and-drop
 * Shows old vs new date/time and requires user confirmation
 */
export function RescheduleConfirmModal({
  isOpen,
  postTitle,
  oldDate,
  newDate,
  onConfirm,
  onCancel,
  loading = false,
}: RescheduleConfirmModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={onCancel}
      />

      {/* Modal */}
      <div className="flex items-center justify-center min-h-screen p-4">
        <div className="relative bg-white rounded-lg shadow-xl max-w-md w-full p-6 animate-in fade-in zoom-in duration-200">
          {/* Icon */}
          <div className="flex items-center justify-center w-12 h-12 mx-auto bg-blue-100 rounded-full mb-4">
            <Calendar className="w-6 h-6 text-blue-600" />
          </div>

          {/* Title */}
          <h3 className="text-lg font-semibold text-gray-900 text-center mb-2">
            Reschedule Post?
          </h3>

          {/* Post Title */}
          <p className="text-sm text-gray-600 text-center mb-6 line-clamp-2">
            {postTitle}
          </p>

          {/* Date Comparison */}
          <div className="space-y-3 mb-6">
            {/* Old Date */}
            <div className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
              <Clock className="w-5 h-5 text-gray-400 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-xs font-medium text-gray-500 mb-1">Current Time</p>
                <p className="text-sm font-semibold text-gray-900">
                  {format(oldDate, 'EEEE, MMM d, yyyy')}
                </p>
                <p className="text-sm text-gray-700">
                  {format(oldDate, 'h:mm a')}
                </p>
              </div>
            </div>

            {/* Arrow */}
            <div className="flex justify-center">
              <ArrowRight className="w-5 h-5 text-blue-600" />
            </div>

            {/* New Date */}
            <div className="flex items-start gap-3 p-3 bg-blue-50 rounded-lg border-2 border-blue-200">
              <Clock className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-xs font-medium text-blue-600 mb-1">New Time</p>
                <p className="text-sm font-semibold text-gray-900">
                  {format(newDate, 'EEEE, MMM d, yyyy')}
                </p>
                <p className="text-sm text-gray-700">
                  {format(newDate, 'h:mm a')}
                </p>
              </div>
            </div>
          </div>

          {/* Actions */}
          <div className="flex gap-3">
            <button
              onClick={onCancel}
              disabled={loading}
              className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancel
            </button>
            <button
              onClick={onConfirm}
              disabled={loading}
              className="flex-1 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Rescheduling...' : 'Confirm'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
