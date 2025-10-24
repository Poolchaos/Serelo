/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { X, Calendar, Clock, CheckCircle, AlertCircle, Edit2, Trash2 } from 'lucide-react';
import { format } from 'date-fns';

interface Post {
  id: string;
  title: string;
  start: Date;
  end: Date;
  status: string;
  channels: string[];
  postId?: string;
}

interface PostDetailModalProps {
  post: Post | null;
  onClose: () => void;
  onViewFullPost?: (postId: string) => void;
  onEdit?: (post: Post | null) => void;
  onDelete?: (post: Post | null) => void;
}

/**
 * Modal to display scheduled post details
 * Shows content preview, schedule time, platforms, and actions
 */
export function PostDetailModal({ post, onClose, onViewFullPost, onEdit, onDelete }: PostDetailModalProps) {
  if (!post) return null;

  const canEdit = post.status === 'scheduled';
  const canDelete = post.status === 'scheduled';

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'published':
        return 'text-green-700 bg-green-100';
      case 'scheduled':
        return 'text-blue-700 bg-blue-100';
      case 'failed':
        return 'text-red-700 bg-red-100';
      case 'cancelled':
        return 'text-gray-700 bg-gray-100';
      case 'cancelled_by_downgrade':
        return 'text-purple-700 bg-purple-100';
      default:
        return 'text-gray-700 bg-gray-100';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'published':
        return <CheckCircle className="w-5 h-5" />;
      case 'scheduled':
        return <Clock className="w-5 h-5" />;
      case 'failed':
      case 'cancelled':
      case 'cancelled_by_downgrade':
        return <AlertCircle className="w-5 h-5" />;
      default:
        return <Clock className="w-5 h-5" />;
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'cancelled_by_downgrade':
        return 'Cancelled (Subscription Ended)';
      default:
        return status.charAt(0).toUpperCase() + status.slice(1);
    }
  };

  const getPlatformBadge = (platform: string) => {
    const configs = {
      linkedin: { bg: 'bg-blue-100', text: 'text-blue-700', label: 'LinkedIn' },
      facebook: { bg: 'bg-blue-100', text: 'text-blue-800', label: 'Facebook' },
      twitter: { bg: 'bg-sky-100', text: 'text-sky-700', label: 'Twitter' },
    };

    const config = configs[platform as keyof typeof configs] || {
      bg: 'bg-gray-100',
      text: 'text-gray-700',
      label: platform,
    };

    return (
      <span className={`px-2 py-1 text-xs font-medium rounded ${config.bg} ${config.text}`}>
        {config.label}
      </span>
    );
  };

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 z-40 transition-opacity"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <div
          className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="flex items-start justify-between p-6 border-b border-gray-200">
            <div className="flex-1">
              <h2 className="text-xl font-bold text-gray-900 mb-2">Scheduled Post</h2>
              <div className="flex items-center gap-2">
                <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(post.status)}`}>
                  {getStatusIcon(post.status)}
                  {getStatusLabel(post.status)}
                </span>
              </div>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 transition-colors"
              aria-label="Close modal"
            >
              <X className="w-6 h-6" />
            </button>
          </div>

          {/* Content */}
          <div className="p-6 space-y-6">
            {/* Schedule Info */}
            <div className="space-y-3">
              <div className="flex items-center gap-3 text-gray-700">
                <Calendar className="w-5 h-5 text-gray-400" />
                <div>
                  <p className="text-sm font-medium">Scheduled for</p>
                  <p className="text-base">{format(post.start, 'EEEE, MMMM d, yyyy')}</p>
                </div>
              </div>
              <div className="flex items-center gap-3 text-gray-700">
                <Clock className="w-5 h-5 text-gray-400" />
                <div>
                  <p className="text-sm font-medium">Time</p>
                  <p className="text-base">{format(post.start, 'h:mm a')}</p>
                </div>
              </div>
            </div>

            {/* Platforms */}
            <div>
              <p className="text-sm font-medium text-gray-700 mb-2">Publishing to</p>
              <div className="flex flex-wrap gap-2">
                {post.channels.map((channel) => (
                  <div key={channel}>{getPlatformBadge(channel)}</div>
                ))}
              </div>
            </div>

            {/* Content Preview */}
            <div>
              <p className="text-sm font-medium text-gray-700 mb-2">Content Preview</p>
              <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
                <p className="text-gray-800 whitespace-pre-wrap">{post.title}</p>
              </div>
            </div>
          </div>

          {/* Footer Actions */}
          <div className="flex items-center justify-between p-6 border-t border-gray-200 bg-gray-50">
            <div className="flex items-center gap-2">
              {canEdit && onEdit && (
                <button
                  onClick={() => {
                    onEdit(post);
                    onClose();
                  }}
                  className="flex items-center gap-2 px-4 py-2 text-gray-700 hover:text-gray-900 font-medium border border-gray-300 rounded-lg hover:bg-white transition-colors"
                >
                  <Edit2 className="w-4 h-4" />
                  Edit
                </button>
              )}
              {canDelete && onDelete && (
                <button
                  onClick={() => {
                    onDelete(post);
                    onClose();
                  }}
                  className="flex items-center gap-2 px-4 py-2 text-red-600 hover:text-red-700 font-medium border border-red-300 rounded-lg hover:bg-red-50 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                  Cancel
                </button>
              )}
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={onClose}
                className="px-4 py-2 text-gray-700 hover:text-gray-900 font-medium transition-colors"
              >
                Close
              </button>
              {post.postId && onViewFullPost && (
                <button
                  onClick={() => onViewFullPost(post.postId!)}
                  className="px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
                >
                  View Full Post
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
