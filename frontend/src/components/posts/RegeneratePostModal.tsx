/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { X, RefreshCw, Loader2 } from 'lucide-react';
import { GenerationConfig } from '../../services/postService';
import { getVoiceOptions, VoicePreset } from '../../config/voices';
import { useUserPlan } from '../../hooks/useUserPlan';

interface RegeneratePostModalProps {
  isOpen: boolean;
  onClose: () => void;
  onRegenerate: (config: Partial<GenerationConfig>) => Promise<void>;
  originalConfig: GenerationConfig;
}

/**
 * Modal for regenerating a post with optional configuration changes
 */
export function RegeneratePostModal({
  isOpen,
  onClose,
  onRegenerate,
  originalConfig,
}: RegeneratePostModalProps) {
  const { subscription } = useUserPlan();
  
  // Form state - initialized with original config
  const [topic, setTopic] = useState(originalConfig.topic || '');
  const [voice, setVoice] = useState(originalConfig.voice || VoicePreset.PROFESSIONAL);
  const [targetWordCount, setTargetWordCount] = useState(originalConfig.targetWordCount?.toString() || '');
  const [channel, setChannel] = useState<'blog' | 'linkedin' | 'facebook'>(
    (originalConfig.channel as 'blog' | 'linkedin' | 'facebook') || 'blog'
  );
  const [customInstructions, setCustomInstructions] = useState(originalConfig.customInstructions || '');
  const [includeImagePlaceholder, setIncludeImagePlaceholder] = useState(
    originalConfig.includeImagePlaceholder || false
  );
  const [linkAttachment, setLinkAttachment] = useState(originalConfig.linkAttachment || '');

  const [regenerating, setRegenerating] = useState(false);

  // Reset form when modal opens with new config
  useEffect(() => {
    if (isOpen) {
      setTopic(originalConfig.topic || '');
      setVoice(originalConfig.voice || VoicePreset.PROFESSIONAL);
      setTargetWordCount(originalConfig.targetWordCount?.toString() || '');
      setChannel((originalConfig.channel as 'blog' | 'linkedin' | 'facebook') || 'blog');
      setCustomInstructions(originalConfig.customInstructions || '');
      setIncludeImagePlaceholder(originalConfig.includeImagePlaceholder || false);
      setLinkAttachment(originalConfig.linkAttachment || '');
    }
  }, [isOpen, originalConfig]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Build modified config - only include changed fields
    const modifiedConfig: Partial<GenerationConfig> = {};

    if (topic !== originalConfig.topic) {
      modifiedConfig.topic = topic;
    }

    if (voice !== originalConfig.voice) {
      modifiedConfig.voice = voice;
    }

    const wordCount = targetWordCount ? parseInt(targetWordCount, 10) : undefined;
    if (wordCount !== originalConfig.targetWordCount) {
      modifiedConfig.targetWordCount = wordCount;
    }

    if (channel !== originalConfig.channel) {
      modifiedConfig.channel = channel;
    }

    if (customInstructions !== (originalConfig.customInstructions || '')) {
      modifiedConfig.customInstructions = customInstructions || undefined;
    }

    if (includeImagePlaceholder !== originalConfig.includeImagePlaceholder) {
      modifiedConfig.includeImagePlaceholder = includeImagePlaceholder;
    }

    if (linkAttachment !== (originalConfig.linkAttachment || '')) {
      modifiedConfig.linkAttachment = linkAttachment || undefined;
    }

    try {
      setRegenerating(true);
      await onRegenerate(modifiedConfig);
      onClose();
    } catch (error) {
      // Error handled by parent
      console.error('Regeneration failed:', error);
    } finally {
      setRegenerating(false);
    }
  };

  const voiceOptions = getVoiceOptions((subscription?.plan_type?.toUpperCase() as 'FREE' | 'STARTER' | 'PRO') || 'FREE');

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="sticky top-0 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 p-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <RefreshCw className="w-6 h-6 text-blue-600" />
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
              Regenerate Post
            </h2>
          </div>
          <button
            onClick={onClose}
            disabled={regenerating}
            className="text-gray-400 hover:text-gray-500 dark:hover:text-gray-300 disabled:opacity-50"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          {/* Topic */}
          <div>
            <label htmlFor="topic" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Topic
            </label>
            <input
              type="text"
              id="topic"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              placeholder="Enter post topic or title"
              required
              disabled={regenerating}
            />
          </div>

          {/* Voice */}
          <div>
            <label htmlFor="voice" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Voice & Tone
            </label>
            <select
              id="voice"
              value={voice}
              onChange={(e) => setVoice(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              disabled={regenerating}
            >
              {voiceOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label} - {option.description}
                </option>
              ))}
            </select>
          </div>

          {/* Channel */}
          <div>
            <label htmlFor="channel" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Channel
            </label>
            <select
              id="channel"
              value={channel}
              onChange={(e) => setChannel(e.target.value as 'blog' | 'linkedin' | 'facebook')}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              disabled={regenerating}
            >
              <option value="blog">Blog Post</option>
              <option value="linkedin">LinkedIn Post</option>
              <option value="facebook">Facebook Post</option>
            </select>
          </div>

          {/* Target Word Count */}
          <div>
            <label htmlFor="targetWordCount" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Target Word Count
            </label>
            <input
              type="number"
              id="targetWordCount"
              value={targetWordCount}
              onChange={(e) => setTargetWordCount(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              placeholder="e.g., 1000"
              min="100"
              max="10000"
              disabled={regenerating}
            />
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              Leave empty to use channel defaults (Blog: 800-1200, LinkedIn: 150-300, Facebook: 100-250)
            </p>
          </div>

          {/* Custom Instructions */}
          <div>
            <label htmlFor="customInstructions" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Additional Instructions (Optional)
            </label>
            <textarea
              id="customInstructions"
              value={customInstructions}
              onChange={(e) => setCustomInstructions(e.target.value)}
              rows={3}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              placeholder="Any specific requirements or modifications..."
              disabled={regenerating}
            />
          </div>

          {/* Image Placeholder */}
          <div className="flex items-start gap-3">
            <input
              type="checkbox"
              id="includeImagePlaceholder"
              checked={includeImagePlaceholder}
              onChange={(e) => setIncludeImagePlaceholder(e.target.checked)}
              className="mt-1 w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              disabled={regenerating}
            />
            <div className="flex-1">
              <label htmlFor="includeImagePlaceholder" className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Include Image Placeholder
              </label>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                Add AI-generated image suggestions with descriptions and alt text
              </p>
            </div>
          </div>

          {/* Link Attachment */}
          <div>
            <label htmlFor="linkAttachment" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Link Preview Attachment (Optional)
            </label>
            <input
              type="url"
              id="linkAttachment"
              value={linkAttachment}
              onChange={(e) => setLinkAttachment(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              placeholder="https://example.com/article"
              disabled={regenerating}
            />
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              Attach a link preview card to social media posts
            </p>
          </div>

          {/* Action Buttons */}
          <div className="flex items-center justify-end gap-3 pt-4 border-t border-gray-200 dark:border-gray-700">
            <button
              type="button"
              onClick={onClose}
              disabled={regenerating}
              className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={regenerating}
              className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 text-sm font-medium"
            >
              {regenerating ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Regenerating...
                </>
              ) : (
                <>
                  <RefreshCw className="w-4 h-4" />
                  Regenerate Post
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
