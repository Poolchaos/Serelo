/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { RefreshCw } from 'lucide-react';
import { GenerationConfig } from '../../services/postService';
import { getVoiceOptions, VoicePreset } from '../../config/voices';
import { useUserPlan } from '../../hooks/useUserPlan';
import { Modal } from '../common/Modal';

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
  const [targetLength, setTargetLength] = useState<'snippet' | 'feature' | 'deep-dive' | 'pillar'>(
    (originalConfig.targetLength as 'snippet' | 'feature' | 'deep-dive' | 'pillar') || 'feature'
  );
  const [channel, setChannel] = useState<'blog' | 'linkedin' | 'facebook'>(
    (originalConfig.channel as 'blog' | 'linkedin' | 'facebook') || 'blog'
  );
  const [customInstructions, setCustomInstructions] = useState(originalConfig.customInstructions || '');
  const [includeImagePlaceholder, setIncludeImagePlaceholder] = useState(
    originalConfig.includeImagePlaceholder || false
  );
  const [linkAttachment, setLinkAttachment] = useState(originalConfig.linkAttachment || '');

  // Reset form when modal opens with new config
  useEffect(() => {
    if (isOpen) {
      setTopic(originalConfig.topic || '');
      setVoice(originalConfig.voice || VoicePreset.PROFESSIONAL);
      setTargetLength((originalConfig.targetLength as 'snippet' | 'feature' | 'deep-dive' | 'pillar') || 'feature');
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

    if (targetLength !== originalConfig.targetLength) {
      modifiedConfig.targetLength = targetLength;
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

    // Close modal immediately and let parent handle loading state
    onClose();

    try {
      await onRegenerate(modifiedConfig);
    } catch (error) {
      // Error handled by parent
      console.error('Regeneration failed:', error);
    }
  };

  const voiceOptions = getVoiceOptions((subscription?.plan_type?.toUpperCase() as 'FREE' | 'STARTER' | 'PRO') || 'FREE');

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Regenerate Post"
      size="lg"
      footer={
        <div className="flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-neutral-700 dark:text-neutral-300 hover:text-neutral-900 dark:hover:text-white transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 flex items-center gap-2 text-sm font-medium transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Regenerate Post
          </button>
        </div>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Topic */}
        <div>
          <label htmlFor="topic" className="block text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-2">
            Topic
          </label>
          <input
            type="text"
            id="topic"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="w-full px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white transition-colors"
            placeholder="Enter post topic or title"
            required
          />
        </div>

        {/* Voice & Tone */}
        <div>
          <label htmlFor="voice" className="block text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-2">
            Voice & Tone
          </label>
          <select
            id="voice"
            value={voice}
            onChange={(e) => setVoice(e.target.value)}
            className="w-full px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white transition-colors"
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
          <label htmlFor="channel" className="block text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-2">
            Channel
          </label>
          <select
            id="channel"
            value={channel}
            onChange={(e) => setChannel(e.target.value as 'blog' | 'linkedin' | 'facebook')}
            className="w-full px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white transition-colors"
          >
            <option value="blog">Blog Post</option>
            <option value="linkedin">LinkedIn Post</option>
            <option value="facebook">Facebook Post</option>
          </select>
        </div>

        {/* Target Length */}
        <div>
          <label htmlFor="targetLength" className="block text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-2">
            Target Length
          </label>
          <select
            id="targetLength"
            value={targetLength}
            onChange={(e) => setTargetLength(e.target.value as typeof targetLength)}
            className="w-full px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white transition-colors"
          >
            {channel === 'blog' ? (
              <>
                <option value="snippet">Snippet (300-500 words) - Quick insight, ~2-3 min read</option>
                <option value="feature">Feature (800-1200 words) - Standard article, ~4-6 min read</option>
                <option value="deep-dive">Deep Dive (1500-2000 words) - Comprehensive guide, ~8-10 min read</option>
                <option value="pillar">Pillar (2500+ words) - Evergreen content, ~12+ min read</option>
              </>
            ) : channel === 'linkedin' ? (
              <>
                <option value="snippet">Short (500-800 characters) - Quick update or thought</option>
                <option value="feature">Standard (1,000-1,500 characters) - Engaging post with value</option>
                <option value="deep-dive">Long (2,000-3,000 characters) - In-depth insight or story</option>
              </>
            ) : (
              <>
                <option value="snippet">Short (100-250 characters) - Quick update or question</option>
                <option value="feature">Standard (250-500 characters) - Story or announcement</option>
                <option value="deep-dive">Long (500-1,000 characters) - Detailed post with context</option>
              </>
            )}
          </select>
          {channel !== 'blog' && (
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-2">
              Character counts are approximate. Actual length will be optimized for {channel === 'linkedin' ? 'LinkedIn' : 'Facebook'} engagement.
            </p>
          )}
        </div>

        {/* Custom Instructions */}
        <div>
          <label htmlFor="customInstructions" className="block text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-2">
            Additional Instructions (Optional)
          </label>
          <textarea
            id="customInstructions"
            value={customInstructions}
            onChange={(e) => setCustomInstructions(e.target.value)}
            rows={3}
            maxLength={2000}
            className="w-full px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white transition-colors"
            placeholder="E.g., 'Focus on practical examples' or 'Include statistics from recent studies'"
          />
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
            {customInstructions.length}/2000 characters
          </p>
        </div>

        {/* Content Enhancement Options */}
        <div className="p-4 bg-neutral-50 dark:bg-neutral-900 rounded-lg border border-neutral-200 dark:border-neutral-700 space-y-4">
          <h3 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-3">
            {channel === 'blog' ? 'Content Enhancement' : `${channel === 'linkedin' ? 'LinkedIn' : 'Facebook'} Post Options`}
          </h3>

          {/* Image Placeholder */}
          <div className="flex items-start gap-3">
            <input
              type="checkbox"
              id="includeImagePlaceholder"
              checked={includeImagePlaceholder}
              onChange={(e) => setIncludeImagePlaceholder(e.target.checked)}
              className="mt-1 w-4 h-4 text-primary-600 border-neutral-300 dark:border-neutral-600 rounded focus:ring-primary-500"
            />
            <div className="flex-1">
              <label htmlFor="includeImagePlaceholder" className="text-sm font-medium text-neutral-700 dark:text-neutral-300 cursor-pointer">
                Include Image Placeholder
              </label>
              <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
                Add AI-generated image suggestions with descriptions and alt text
              </p>
            </div>
          </div>

          {/* Link Attachment */}
          <div>
            <label htmlFor="linkAttachment" className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
              Link Preview Attachment (Optional)
            </label>
            <input
              type="url"
              id="linkAttachment"
              value={linkAttachment}
              onChange={(e) => setLinkAttachment(e.target.value)}
              className="w-full px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white transition-colors"
              placeholder="https://example.com/article"
            />
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
              Attach a link preview card to social media posts
            </p>
          </div>
        </div>
      </form>
    </Modal>
  );
}
