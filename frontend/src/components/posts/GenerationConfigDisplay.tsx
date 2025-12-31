/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { ChevronDown, ChevronUp, Settings } from 'lucide-react';
import { useState } from 'react';
import { GenerationConfig } from '../../services/postService';

interface GenerationConfigDisplayProps {
  config: GenerationConfig;
}

export function GenerationConfigDisplay({ config }: GenerationConfigDisplayProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-6 py-4 flex items-center justify-between hover:bg-neutral-50 dark:hover:bg-neutral-700 transition-colors"
      >
        <div className="flex items-center gap-3">
          <Settings className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
          <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">
            Generation Parameters
          </h3>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
        ) : (
          <ChevronDown className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
        )}
      </button>

      {isExpanded && (
        <div className="px-6 pb-6 border-t border-neutral-200 dark:border-neutral-700 pt-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            {/* Topic */}
            <div>
              <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                Topic
              </label>
              <p className="text-neutral-900 dark:text-white">{config.topic}</p>
            </div>

            {/* Voice */}
            <div>
              <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                Voice
              </label>
              <p className="text-neutral-900 dark:text-white">{config.voice}</p>
            </div>

            {/* Channel */}
            {config.channel && (
              <div>
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Channel
                </label>
                <p className="text-neutral-900 dark:text-white capitalize">{config.channel}</p>
              </div>
            )}

            {/* Target Length */}
            {config.targetLength && (
              <div>
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Target Length
                </label>
                <p className="text-neutral-900 dark:text-white capitalize">{config.targetLength}</p>
              </div>
            )}

            {/* Target Word Count */}
            {config.targetWordCount && (
              <div>
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Target Word Count
                </label>
                <p className="text-neutral-900 dark:text-white">{config.targetWordCount.toLocaleString()} words</p>
              </div>
            )}

            {/* Image Placeholder */}
            {config.includeImagePlaceholder !== undefined && (
              <div>
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Image Placeholder
                </label>
                <p className="text-neutral-900 dark:text-white">
                  {config.includeImagePlaceholder ? 'Enabled' : 'Disabled'}
                </p>
              </div>
            )}

            {/* Link Attachment */}
            {config.linkAttachment && (
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Link Attachment
                </label>
                <a
                  href={config.linkAttachment}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary-600 dark:text-primary-400 hover:underline break-all"
                >
                  {config.linkAttachment}
                </a>
              </div>
            )}

            {/* Sources */}
            {config.sourceIds && config.sourceIds.length > 0 && (
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Sources
                </label>
                <p className="text-neutral-900 dark:text-white">
                  {config.sourceIds.length} source{config.sourceIds.length !== 1 ? 's' : ''} used
                </p>
              </div>
            )}

            {/* Custom Instructions */}
            {config.customInstructions && (
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-1">
                  Custom Instructions
                </label>
                <p className="text-neutral-900 dark:text-white whitespace-pre-wrap">
                  {config.customInstructions}
                </p>
              </div>
            )}

            {/* Linking Config */}
            {config.linkingConfig && (
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-2">
                  Linking Configuration
                </label>
                <div className="grid grid-cols-2 gap-4 text-xs">
                  <div>
                    <span className="text-neutral-500 dark:text-neutral-400">Internal Linking:</span>{' '}
                    <span className="text-neutral-900 dark:text-white font-medium">
                      {config.linkingConfig.enableInternalLinking ? 'Enabled' : 'Disabled'}
                    </span>
                  </div>
                  <div>
                    <span className="text-neutral-500 dark:text-neutral-400">External Linking:</span>{' '}
                    <span className="text-neutral-900 dark:text-white font-medium">
                      {config.linkingConfig.enableExternalLinking ? 'Enabled' : 'Disabled'}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
