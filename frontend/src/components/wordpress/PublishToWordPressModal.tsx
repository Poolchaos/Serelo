/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

/**
 * Publish to WordPress Modal
 * Allows publishing Serelo posts directly to WordPress sites
 */

import { useState, useEffect } from 'react';
import { Loader2, CheckCircle2, AlertCircle, ExternalLink, Plus } from 'lucide-react';
import toast from 'react-hot-toast';
import { Modal } from '../common/Modal';
import { wordpressService, WordPressConnection, CategoryTag } from '../../services/wordpressService';

interface PublishToWordPressModalProps {
  isOpen: boolean;
  onClose: () => void;
  postId: string;
  postTitle: string;
  onSuccess?: () => void;
  onAddConnection?: () => void;
}

export default function PublishToWordPressModal({
  isOpen,
  onClose,
  postId,
  postTitle,
  onSuccess,
  onAddConnection,
}: PublishToWordPressModalProps) {
  const [connections, setConnections] = useState<WordPressConnection[]>([]);
  const [selectedConnection, setSelectedConnection] = useState<string>('');
  const [publishStatus, setPublishStatus] = useState<'draft' | 'publish'>('draft');
  const [categories, setCategories] = useState<CategoryTag[]>([]);
  const [tags, setTags] = useState<CategoryTag[]>([]);
  const [selectedCategories, setSelectedCategories] = useState<number[]>([]);
  const [selectedTags, setSelectedTags] = useState<number[]>([]);
  const [updateExisting, setUpdateExisting] = useState(false);
  const [isLoadingConnections, setIsLoadingConnections] = useState(false);
  const [isLoadingSiteInfo, setIsLoadingSiteInfo] = useState(false);
  const [isPublishing, setIsPublishing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [publishSuccess, setPublishSuccess] = useState(false);
  const [wpPostUrl, setWpPostUrl] = useState<string | null>(null);

  // Load connections when modal opens
  useEffect(() => {
    if (isOpen) {
      loadConnections();
    } else {
      resetForm();
    }
  }, [isOpen]);

  // Load site info when connection selected
  useEffect(() => {
    if (selectedConnection) {
      loadSiteInfo(selectedConnection);
    }
  }, [selectedConnection]);

  const loadConnections = async () => {
    setIsLoadingConnections(true);
    setError(null);

    try {
      const data = await wordpressService.listConnections();
      const activeConnections = data.filter(conn => conn.status === 'connected');

      setConnections(activeConnections);

      if (activeConnections.length === 0) {
        setError('No active WordPress connections found. Please add a connection first.');
      } else if (activeConnections.length === 1) {
        // Auto-select if only one connection
        setSelectedConnection(activeConnections[0].id);
      }
    } catch (err) {
      setError('Failed to load WordPress connections');
      console.error('Error loading connections:', err);
    } finally {
      setIsLoadingConnections(false);
    }
  };

  const loadSiteInfo = async (connectionId: string) => {
    setIsLoadingSiteInfo(true);
    setError(null);

    try {
      const info = await wordpressService.getSiteInfo(connectionId);
      setCategories(info.categories || []);
      setTags(info.tags || []);
    } catch (err) {
      setError('Failed to load WordPress site information');
      setCategories([]);
      setTags([]);
      console.error('Error loading site info:', err);
    } finally {
      setIsLoadingSiteInfo(false);
    }
  };

  const handlePublish = async () => {
    setError(null);
    setPublishSuccess(false);

    if (!selectedConnection) {
      setError('Please select a WordPress site');
      return;
    }

    setIsPublishing(true);

    try {
      const result = await wordpressService.publishPost(postId, {
        connection_id: selectedConnection,
        status: publishStatus,
        categories: selectedCategories.length > 0 ? selectedCategories : undefined,
        tags: selectedTags.length > 0 ? selectedTags : undefined,
        update_existing: updateExisting,
      });

      setPublishSuccess(true);
      setWpPostUrl(result.wp_post_url || null);

      toast.success(
        publishStatus === 'draft'
          ? 'Saved as draft in WordPress'
          : 'Published to WordPress successfully!'
      );

      // Close modal after showing success
      setTimeout(() => {
        onClose();
        onSuccess?.();
      }, 2000);
    } catch (err) {
      let errorMessage = 'Failed to publish to WordPress';
      if (err && typeof err === 'object' && 'response' in err) {
        errorMessage = (err as { response?: { data?: { detail?: string } } }).response?.data?.detail || errorMessage;
      } else if (err instanceof Error) {
        errorMessage = err.message;
      }
      setError(errorMessage);
      toast.error(errorMessage);
      console.error('Error publishing:', err);
    } finally {
      setIsPublishing(false);
    }
  };

  const toggleCategory = (categoryId: number) => {
    setSelectedCategories(prev =>
      prev.includes(categoryId)
        ? prev.filter(id => id !== categoryId)
        : [...prev, categoryId]
    );
  };

  const toggleTag = (tagId: number) => {
    setSelectedTags(prev =>
      prev.includes(tagId) ? prev.filter(id => id !== tagId) : [...prev, tagId]
    );
  };

  const resetForm = () => {
    setSelectedConnection('');
    setPublishStatus('draft');
    setCategories([]);
    setTags([]);
    setSelectedCategories([]);
    setSelectedTags([]);
    setUpdateExisting(false);
    setError(null);
    setPublishSuccess(false);
    setWpPostUrl(null);
  };

  const selectedConnectionData = connections.find(conn => conn.id === selectedConnection);

  const footer = (
    <div className="flex gap-3">
      <button
        data-testid="wordpress-publish-cancel"
        onClick={onClose}
        disabled={isPublishing}
        className="flex-1 px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg text-neutral-700 dark:text-neutral-300 font-medium hover:bg-neutral-50 dark:hover:bg-neutral-700 transition-colors disabled:opacity-50"
      >
        Cancel
      </button>
      <button
        data-testid="wordpress-publish-submit"
        onClick={handlePublish}
        disabled={!selectedConnection || isLoadingConnections || isLoadingSiteInfo || isPublishing || connections.length === 0}
        className="flex-1 px-4 py-2 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
      >
        {isPublishing ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            Publishing...
          </>
        ) : publishStatus === 'draft' ? (
          'Save as Draft'
        ) : (
          'Publish Now'
        )}
      </button>
    </div>
  );

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Publish to WordPress"
      size="lg"
      loading={isPublishing}
      footer={footer}
    >
      <div data-testid="wordpress-publish-modal" className="space-y-4">
        <p className="text-sm text-neutral-600 dark:text-neutral-400">
          Publish "{postTitle}" directly to your WordPress site.
        </p>

        {/* WordPress Site Selection */}
        <div className="space-y-2">
          <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
            WordPress Site <span className="text-red-500">*</span>
          </label>
          {isLoadingConnections ? (
            <div className="flex items-center gap-2 p-3 border border-neutral-200 dark:border-neutral-700 rounded-lg">
              <Loader2 className="w-4 h-4 animate-spin text-primary" />
              <span className="text-sm">Loading connections...</span>
            </div>
          ) : connections.length === 0 ? (
            <div className="space-y-2">
              <div className="flex items-start gap-3 p-3 bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg">
                <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm text-amber-800 dark:text-amber-200">
                    No WordPress connections found. Add a connection to get started.
                  </p>
                </div>
              </div>
              {onAddConnection && (
                <button
                  data-testid="wordpress-publish-add-connection"
                  onClick={onAddConnection}
                  className="w-full flex items-center justify-center gap-2 px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg text-neutral-700 dark:text-neutral-300 font-medium hover:bg-neutral-50 dark:hover:bg-neutral-700 transition-colors"
                >
                  <Plus className="w-4 h-4" />
                  Add WordPress Connection
                </button>
              )}
            </div>
          ) : (
            <div className="space-y-2">
              <select
                data-testid="wordpress-publish-site-select"
                value={selectedConnection}
                onChange={(e) => setSelectedConnection(e.target.value)}
                className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100 focus:outline-none focus:ring-2 focus:ring-primary"
              >
                <option value="">Select a WordPress site</option>
                {connections.map(conn => (
                  <option key={conn.id} value={conn.id}>
                    {conn.site_name || conn.site_url}
                    {conn.wp_version && ` (WP ${conn.wp_version})`}
                  </option>
                ))}
              </select>
              {selectedConnectionData && (
                <p className="text-xs text-neutral-500 dark:text-neutral-400">
                  {selectedConnectionData.site_url} • {selectedConnectionData.username}
                </p>
              )}
            </div>
          )}
        </div>

        {/* Publish Status */}
        {selectedConnection && (
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Publish Status <span className="text-red-500">*</span>
            </label>
            <select
              data-testid="wordpress-publish-status"
              value={publishStatus}
              onChange={(e) => setPublishStatus(e.target.value as 'draft' | 'publish')}
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100 focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="draft">Save as Draft (not visible to public)</option>
              <option value="publish">Publish Immediately (visible to public)</option>
            </select>
          </div>
        )}

        {/* Categories */}
        {selectedConnection && categories.length > 0 && (
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Categories (Optional)
            </label>
            {isLoadingSiteInfo ? (
              <div className="flex items-center gap-2 p-3 border border-neutral-200 dark:border-neutral-700 rounded-lg">
                <Loader2 className="w-4 h-4 animate-spin text-primary" />
                <span className="text-sm">Loading categories...</span>
              </div>
            ) : (
              <div className="border border-neutral-200 dark:border-neutral-700 rounded-lg p-3 space-y-2 max-h-48 overflow-y-auto">
                {categories.map(category => (
                  <label key={category.id} className="flex items-center gap-2 cursor-pointer hover:bg-neutral-50 dark:hover:bg-neutral-800 p-1 rounded">
                    <input
                      data-testid={`wordpress-publish-category-${category.id}`}
                      type="checkbox"
                      checked={selectedCategories.includes(category.id)}
                      onChange={() => toggleCategory(category.id)}
                      className="w-4 h-4 text-primary border-neutral-300 rounded focus:ring-primary"
                    />
                    <span className="text-sm flex-1">
                      {category.name}
                      <span className="text-xs text-neutral-500 ml-1">({category.count})</span>
                    </span>
                  </label>
                ))}
              </div>
            )}
            {selectedCategories.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {selectedCategories.map(catId => {
                  const cat = categories.find(c => c.id === catId);
                  return cat ? (
                    <span key={catId} className="inline-flex items-center px-2 py-1 rounded text-xs bg-primary/10 text-primary">
                      {cat.name}
                    </span>
                  ) : null;
                })}
              </div>
            )}
          </div>
        )}

        {/* Tags */}
        {selectedConnection && tags.length > 0 && (
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Tags (Optional)
            </label>
            <div className="border border-neutral-200 dark:border-neutral-700 rounded-lg p-3 space-y-2 max-h-48 overflow-y-auto">
              {tags.map(tag => (
                <label key={tag.id} className="flex items-center gap-2 cursor-pointer hover:bg-neutral-50 dark:hover:bg-neutral-800 p-1 rounded">
                  <input
                    data-testid={`wordpress-publish-tag-${tag.id}`}
                    type="checkbox"
                    checked={selectedTags.includes(tag.id)}
                    onChange={() => toggleTag(tag.id)}
                    className="w-4 h-4 text-primary border-neutral-300 rounded focus:ring-primary"
                  />
                  <span className="text-sm flex-1">
                    {tag.name}
                    <span className="text-xs text-neutral-500 ml-1">({tag.count})</span>
                  </span>
                </label>
              ))}
            </div>
            {selectedTags.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {selectedTags.map(tagId => {
                  const tag = tags.find(t => t.id === tagId);
                  return tag ? (
                    <span key={tagId} className="inline-flex items-center px-2 py-1 rounded text-xs border border-primary/30 text-primary">
                      {tag.name}
                    </span>
                  ) : null;
                })}
              </div>
            )}
          </div>
        )}

        {/* Update Existing */}
        {selectedConnection && (
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              data-testid="wordpress-publish-update-existing"
              type="checkbox"
              checked={updateExisting}
              onChange={(e) => setUpdateExisting(e.target.checked)}
              className="w-4 h-4 text-primary border-neutral-300 rounded focus:ring-primary"
            />
            <span className="text-sm text-neutral-700 dark:text-neutral-300">
              Update if previously published to this site
            </span>
          </label>
        )}

        {/* Error Message */}
        {error && (
          <div
            data-testid="wordpress-publish-error"
            className="flex items-start gap-3 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg"
          >
            <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-800 dark:text-red-200">{error}</p>
          </div>
        )}

        {/* Success Message */}
        {publishSuccess && (
          <div
            data-testid="wordpress-publish-success"
            className="flex items-start gap-3 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg"
          >
            <CheckCircle2 className="w-5 h-5 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <p className="text-sm font-semibold text-green-800 dark:text-green-200">
                {publishStatus === 'draft' ? 'Saved as draft!' : 'Published successfully!'}
              </p>
              {wpPostUrl && (
                <a
                  href={wpPostUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm text-green-700 dark:text-green-300 hover:underline inline-flex items-center gap-1 mt-1"
                >
                  View on WordPress
                  <ExternalLink className="w-3 h-3" />
                </a>
              )}
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
