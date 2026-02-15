/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * BriefFirstBanner Component (S3-01)
 *
 * Informational banner displayed when content was generated without uploaded sources.
 * Clarifies that the content is AI-generated from the model's knowledge, not grounded in user documents.
 */

import { Info } from 'lucide-react';

interface BriefFirstBannerProps {
  topic?: string;
}

export function BriefFirstBanner({ topic }: BriefFirstBannerProps) {
  return (
    <div className="mb-6 border-l-4 border-blue-500 bg-blue-50 dark:bg-blue-900/20 dark:border-blue-400 p-4 rounded-r-lg">
      <div className="flex items-start gap-3">
        <Info className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-semibold text-blue-900 dark:text-blue-200">
            AI-Generated Content
          </h3>
          <p className="text-sm text-blue-800 dark:text-blue-300 mt-1">
            This content was generated without uploaded source documents.
            It is based on the AI model's general knowledge about{' '}
            {topic ? `"${topic}"` : 'the topic'} and may contain inaccuracies.
          </p>
          <p className="text-xs text-blue-700 dark:text-blue-400 mt-2">
            For factually grounded content, upload relevant source documents before generating.
          </p>
        </div>
      </div>
    </div>
  );
}
