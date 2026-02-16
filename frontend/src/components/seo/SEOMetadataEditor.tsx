/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

import { useState, useEffect } from 'react';
import { Edit2, Save, X, Globe, Search } from 'lucide-react';
import { postService, SEOMetadata } from '../../services/postService';
import toast from 'react-hot-toast';

interface SEOMetadataEditorProps {
  postId: string;
  postTitle: string;
  currentMetadata?: SEOMetadata;
  onUpdate: () => void;
}

// Character limits for SEO fields
const LIMITS = {
  seoTitle: { min: 50, max: 60, warning: 55 },
  metaDescription: { min: 150, max: 160, warning: 155 },
  urlSlug: { min: 10, max: 75, warning: 60 },
  focusKeyword: { min: 2, max: 50, warning: 40 },
};

function CharacterCount({
  current,
  min,
  max,
  warning
}: {
  current: number;
  min: number;
  max: number;
  warning: number;
}) {
  const getColor = () => {
    if (current < min) return 'text-warning-600 dark:text-warning-400';
    if (current > max) return 'text-danger-600 dark:text-danger-400';
    if (current > warning) return 'text-warning-600 dark:text-warning-400';
    return 'text-success-600 dark:text-success-400';
  };

  return (
    <span className={`text-xs font-medium ${getColor()}`}>
      {current}/{max}
    </span>
  );
}

function SERPPreview({
  title,
  description,
  slug,
}: {
  title: string;
  description: string;
  slug: string;
}) {
  const displayUrl = `yourdomain.com/${slug || 'your-post-url'}`;
  const truncatedTitle = title.length > 60 ? title.substring(0, 57) + '...' : title;
  const truncatedDesc = description.length > 160 ? description.substring(0, 157) + '...' : description;

  return (
    <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-lg p-4">
      <div className="flex items-center gap-2 mb-2">
        <Search className="w-4 h-4 text-neutral-400" />
        <span className="text-xs text-neutral-500 uppercase tracking-wide font-medium">SERP Preview</span>
      </div>
      <div className="space-y-1">
        <div className="text-sm text-success-700 dark:text-success-400 truncate">
          {displayUrl}
        </div>
        <div className="text-lg text-primary-700 dark:text-primary-400 hover:underline cursor-pointer font-medium">
          {truncatedTitle || 'Your SEO Title'}
        </div>
        <div className="text-sm text-neutral-600 dark:text-neutral-400 line-clamp-2">
          {truncatedDesc || 'Your meta description will appear here. Write a compelling summary to improve click-through rates.'}
        </div>
      </div>
    </div>
  );
}

export function SEOMetadataEditor({
  postId,
  postTitle,
  currentMetadata,
  onUpdate
}: SEOMetadataEditorProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState<SEOMetadata>({
    seoTitle: currentMetadata?.seoTitle || postTitle || '',
    metaDescription: currentMetadata?.metaDescription || '',
    urlSlug: currentMetadata?.urlSlug || '',
    focusKeyword: currentMetadata?.focusKeyword || '',
    canonicalUrl: currentMetadata?.canonicalUrl || '',
  });

  useEffect(() => {
    setFormData({
      seoTitle: currentMetadata?.seoTitle || postTitle || '',
      metaDescription: currentMetadata?.metaDescription || '',
      urlSlug: currentMetadata?.urlSlug || '',
      focusKeyword: currentMetadata?.focusKeyword || '',
      canonicalUrl: currentMetadata?.canonicalUrl || '',
    });
  }, [currentMetadata, postTitle]);

  const handleSave = async () => {
    try {
      setSaving(true);
      await postService.updatePost(postId, {
        seoMetadata: formData,
      });
      toast.success('SEO metadata updated');
      setIsEditing(false);
      onUpdate();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to update SEO metadata');
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setFormData({
      seoTitle: currentMetadata?.seoTitle || postTitle || '',
      metaDescription: currentMetadata?.metaDescription || '',
      urlSlug: currentMetadata?.urlSlug || '',
      focusKeyword: currentMetadata?.focusKeyword || '',
      canonicalUrl: currentMetadata?.canonicalUrl || '',
    });
    setIsEditing(false);
  };

  if (!isEditing) {
    return (
      <div className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700 p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Globe className="w-5 h-5 text-primary-600 dark:text-primary-400" />
            <h3 className="font-semibold text-neutral-900 dark:text-white text-lg">SEO Metadata</h3>
          </div>
          <button
            onClick={() => setIsEditing(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-primary-600 dark:text-primary-400 hover:bg-primary-50 dark:hover:bg-primary-900/20 rounded-md transition-colors"
          >
            <Edit2 className="w-4 h-4" />
            Edit
          </button>
        </div>

        {/* Display mode */}
        <div className="space-y-4">
          <div>
            <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wide">
              SEO Title
            </label>
            <p className="text-neutral-900 dark:text-white mt-1">
              {formData.seoTitle || <span className="text-neutral-400 italic">Not set</span>}
            </p>
          </div>
          <div>
            <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wide">
              Meta Description
            </label>
            <p className="text-neutral-900 dark:text-white mt-1">
              {formData.metaDescription || <span className="text-neutral-400 italic">Not set</span>}
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wide">
                URL Slug
              </label>
              <p className="text-neutral-900 dark:text-white mt-1 font-mono text-sm">
                {formData.urlSlug || <span className="text-neutral-400 italic">Not set</span>}
              </p>
            </div>
            <div>
              <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wide">
                Focus Keyword
              </label>
              <p className="text-neutral-900 dark:text-white mt-1">
                {formData.focusKeyword || <span className="text-neutral-400 italic">Not set</span>}
              </p>
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wide">
              Canonical URL
            </label>
            <p className="text-neutral-900 dark:text-white mt-1 font-mono text-sm break-all">
              {formData.canonicalUrl || <span className="text-neutral-400 italic">Auto-generated</span>}
            </p>
          </div>

          {/* SERP Preview */}
          <div className="pt-4 border-t border-neutral-200 dark:border-neutral-700">
            <SERPPreview
              title={formData.seoTitle || postTitle || ''}
              description={formData.metaDescription || ''}
              slug={formData.urlSlug || ''}
            />
          </div>
        </div>
      </div>
    );
  }

  // Edit mode
  return (
    <div className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-primary-300 dark:border-primary-600 p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Globe className="w-5 h-5 text-primary-600 dark:text-primary-400" />
          <h3 className="font-semibold text-neutral-900 dark:text-white text-lg">Edit SEO Metadata</h3>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleCancel}
            disabled={saving}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-neutral-600 dark:text-neutral-400 hover:bg-neutral-100 dark:hover:bg-neutral-700 rounded-md transition-colors"
          >
            <X className="w-4 h-4" />
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 rounded-md transition-colors disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Saving...' : 'Save'}
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {/* SEO Title */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="text-sm font-medium text-neutral-700 dark:text-neutral-300">
              SEO Title
            </label>
            <CharacterCount
              current={formData.seoTitle?.length || 0}
              min={LIMITS.seoTitle.min}
              max={LIMITS.seoTitle.max}
              warning={LIMITS.seoTitle.warning}
            />
          </div>
          <input
            type="text"
            value={formData.seoTitle || ''}
            onChange={(e) => setFormData({ ...formData, seoTitle: e.target.value })}
            placeholder="Enter SEO title (50-60 characters recommended)"
            className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-md bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          />
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
            Appears in search results and browser tabs. Keep it under 60 characters.
          </p>
        </div>

        {/* Meta Description */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Meta Description
            </label>
            <CharacterCount
              current={formData.metaDescription?.length || 0}
              min={LIMITS.metaDescription.min}
              max={LIMITS.metaDescription.max}
              warning={LIMITS.metaDescription.warning}
            />
          </div>
          <textarea
            value={formData.metaDescription || ''}
            onChange={(e) => setFormData({ ...formData, metaDescription: e.target.value })}
            placeholder="Enter meta description (150-160 characters recommended)"
            rows={3}
            className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-md bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-primary-500 resize-none"
          />
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
            Summary shown in search results. Include your focus keyword naturally.
          </p>
        </div>

        {/* URL Slug and Focus Keyword */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-sm font-medium text-neutral-700 dark:text-neutral-300">
                URL Slug
              </label>
              <CharacterCount
                current={formData.urlSlug?.length || 0}
                min={LIMITS.urlSlug.min}
                max={LIMITS.urlSlug.max}
                warning={LIMITS.urlSlug.warning}
              />
            </div>
            <input
              type="text"
              value={formData.urlSlug || ''}
              onChange={(e) => setFormData({ ...formData, urlSlug: e.target.value.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '') })}
              placeholder="your-post-url"
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-md bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white font-mono text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            />
          </div>
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-sm font-medium text-neutral-700 dark:text-neutral-300">
                Focus Keyword
              </label>
              <CharacterCount
                current={formData.focusKeyword?.length || 0}
                min={LIMITS.focusKeyword.min}
                max={LIMITS.focusKeyword.max}
                warning={LIMITS.focusKeyword.warning}
              />
            </div>
            <input
              type="text"
              value={formData.focusKeyword || ''}
              onChange={(e) => setFormData({ ...formData, focusKeyword: e.target.value })}
              placeholder="main keyword"
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-md bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            />
          </div>
        </div>

        {/* Canonical URL */}
        <div>
          <label className="text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-1 block">
            Canonical URL
          </label>
          <input
            type="url"
            value={formData.canonicalUrl || ''}
            onChange={(e) => setFormData({ ...formData, canonicalUrl: e.target.value })}
            placeholder="https://example.com/your-post (leave empty for auto)"
            className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-md bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white font-mono text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          />
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
            Set a custom canonical URL to prevent duplicate content issues. Leave empty for automatic generation.
          </p>
        </div>

        {/* Live SERP Preview */}
        <div className="pt-4 border-t border-neutral-200 dark:border-neutral-700">
          <SERPPreview
            title={formData.seoTitle || postTitle || ''}
            description={formData.metaDescription || ''}
            slug={formData.urlSlug || ''}
          />
        </div>
      </div>
    </div>
  );
}
