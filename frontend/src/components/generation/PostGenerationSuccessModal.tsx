/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * PostGenerationSuccessModal Component
 *
 * Modal shown after successful post generation with options to view or generate another.
 */

import React from 'react';
import { CheckCircle, Eye, Sparkles, X } from 'lucide-react';
import { Post } from '../../services/postService';

interface PostGenerationSuccessModalProps {
  isOpen: boolean;
  post: Post | null;
  onViewPost: () => void;
  onGenerateAnother: () => void;
  onClose: () => void;
}

export const PostGenerationSuccessModal: React.FC<PostGenerationSuccessModalProps> = ({
  isOpen,
  post,
  onViewPost,
  onGenerateAnother,
  onClose,
}) => {
  if (!isOpen || !post) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 z-50 transition-opacity"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none">
        <div
          className="bg-white rounded-xl shadow-2xl max-w-lg w-full p-6 pointer-events-auto transform transition-all"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Close button */}
          <button
            onClick={onClose}
            className="absolute top-4 right-4 text-gray-400 hover:text-gray-600 transition-colors"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>

          {/* Success Icon */}
          <div className="flex justify-center mb-4">
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
              <CheckCircle className="w-10 h-10 text-green-600" />
            </div>
          </div>

          {/* Title */}
          <h2 className="text-2xl font-bold text-gray-900 text-center mb-2">
            Post Generated Successfully!
          </h2>

          {/* Post Preview */}
          <div className="bg-gray-50 rounded-lg p-4 mb-6">
            <h3 className="font-semibold text-gray-900 mb-2 line-clamp-2">
              {post.title}
            </h3>
            {post.metaDescription && (
              <p className="text-sm text-gray-600 line-clamp-3">
                {post.metaDescription}
              </p>
            )}
            <div className="mt-3 flex items-center gap-4 text-xs text-gray-500">
              <span>{post.wordCount?.toLocaleString() || 0} words</span>
              <span>~{Math.ceil((post.wordCount || 0) / 200)} min read</span>
              {post.linkMetadata && (
                <>
                  {post.linkMetadata.internalLinksInserted > 0 && (
                    <span className="text-blue-600">
                      {post.linkMetadata.internalLinksInserted} internal links
                    </span>
                  )}
                  {post.linkMetadata.externalLinksInserted > 0 && (
                    <span className="text-purple-600">
                      {post.linkMetadata.externalLinksInserted} external links
                    </span>
                  )}
                </>
              )}
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-col sm:flex-row gap-3">
            <button
              onClick={onViewPost}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors shadow-sm"
            >
              <Eye className="w-5 h-5" />
              View Post
            </button>
            <button
              onClick={onGenerateAnother}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-3 bg-white text-gray-700 border border-gray-300 rounded-lg font-semibold hover:bg-gray-50 transition-colors"
            >
              <Sparkles className="w-5 h-5" />
              Generate Another
            </button>
          </div>

          {/* Helper Text */}
          <p className="text-xs text-center text-gray-500 mt-4">
            You can also find this post in the <strong>Posts</strong> tab
          </p>
        </div>
      </div>
    </>
  );
};
