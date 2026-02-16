/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * Displays post title, status badge, date, word-count, meta description and keywords.
 */

import { Post } from '../../services/postService';

interface PostTitleCardProps {
  post: Post;
}

export function PostTitleCard({ post }: PostTitleCardProps) {
  return (
    <div className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700 p-8">
      <h1 className="text-4xl font-bold text-neutral-900 dark:text-white mb-6 leading-tight">
        {post.title || 'Untitled Post'}
      </h1>

      {/* Metadata badges */}
      <div className="flex flex-wrap gap-3 mb-6">
        <span className="px-3 py-1.5 bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 rounded-full text-sm font-medium">
          {post.status}
        </span>
        <span className="px-3 py-1.5 bg-neutral-100 dark:bg-neutral-700 text-neutral-700 dark:text-neutral-300 rounded-full text-sm font-medium">
          {new Date(post.createdAt).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
          })}
        </span>
        {post.wordCount > 0 && (
          <span className="px-3 py-1.5 bg-success-100 dark:bg-success-900/30 text-success-700 dark:text-success-300 rounded-full text-sm font-medium">
            {post.wordCount.toLocaleString()} words · {Math.ceil(post.wordCount / 200)} min read
          </span>
        )}
      </div>

      {/* Meta Description */}
      {post.metaDescription && (
        <div className="mb-6 p-4 bg-info-50 dark:bg-info-900/20 border-l-4 border-info-500 dark:border-info-400 rounded">
          <h3 className="font-semibold text-neutral-900 dark:text-white mb-2 text-sm uppercase tracking-wide">
            Meta Description
          </h3>
          <p className="text-neutral-700 dark:text-neutral-300 leading-relaxed">{post.metaDescription}</p>
        </div>
      )}

      {/* Keywords */}
      {post.keywords && post.keywords.length > 0 && (
        <div>
          <h3 className="font-semibold text-neutral-900 dark:text-white mb-3 text-sm uppercase tracking-wide">
            Keywords
          </h3>
          <div className="flex flex-wrap gap-2">
            {post.keywords.map((keyword, index) => (
              <span
                key={index}
                className="px-3 py-1 bg-neutral-100 dark:bg-neutral-700 text-neutral-700 dark:text-neutral-300 rounded-full text-sm font-medium hover:bg-neutral-200 dark:hover:bg-neutral-600 transition-colors"
              >
                {keyword}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
