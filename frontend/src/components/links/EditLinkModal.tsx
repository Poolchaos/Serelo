/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * EditLinkModal Component
 *
 * Modal form for editing an existing internal link opportunity
 */

import { useState, FormEvent, useEffect } from 'react';
import { X, Plus, Trash2, Loader2 } from 'lucide-react';
import { AxiosError } from 'axios';

interface InternalLink {
  _id: string;
  projectId: string;
  sourcePage: string;
  targetUrl: string;
  anchorTexts: string[];
  priority: 'low' | 'medium' | 'high';
  createdAt: string;
  updatedAt: string;
}

interface EditLinkModalProps {
  isOpen: boolean;
  link: InternalLink | null;
  onClose: () => void;
  onSubmit: (linkId: string, data: {
    sourcePage: string;
    targetUrl: string;
    anchorTexts: string[];
    priority: 'low' | 'medium' | 'high';
  }) => Promise<void>;
}

export function EditLinkModal({ isOpen, link, onClose, onSubmit }: EditLinkModalProps) {
  const [sourcePage, setSourcePage] = useState('');
  const [targetUrl, setTargetUrl] = useState('');
  const [anchorTexts, setAnchorTexts] = useState<string[]>(['']);
  const [priority, setPriority] = useState<'low' | 'medium' | 'high'>('medium');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Update form when link changes
  useEffect(() => {
    if (link) {
      setSourcePage(link.sourcePage);
      setTargetUrl(link.targetUrl);
      setAnchorTexts(link.anchorTexts.length > 0 ? link.anchorTexts : ['']);
      setPriority(link.priority);
      setError('');
    }
  }, [link]);

  if (!isOpen || !link) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    // Validation
    const validAnchorTexts = anchorTexts.filter(text => text.trim() !== '');

    if (!sourcePage.trim()) {
      setError('Source page is required');
      return;
    }

    if (!targetUrl.trim()) {
      setError('Target URL is required');
      return;
    }

    // Basic URL validation
    try {
      new URL(targetUrl);
    } catch {
      setError('Please enter a valid URL');
      return;
    }

    if (validAnchorTexts.length === 0) {
      setError('At least one anchor text is required');
      return;
    }

    setLoading(true);

    try {
      await onSubmit(link._id, {
        sourcePage: sourcePage.trim(),
        targetUrl: targetUrl.trim(),
        anchorTexts: validAnchorTexts,
        priority
      });

      onClose();
    } catch (err) {
      // Check for duplicate link error (409)
      const axiosError = err as AxiosError<{ detail?: string }>;
      if (axiosError?.response?.status === 409) {
        setError('This link already exists in your project. Each target URL can only be added once.');
      } else {
        // Generic error handling
        const message = axiosError?.response?.data?.detail || (err instanceof Error ? err.message : null) || 'Failed to update link';
        setError(message);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading) {
      setError('');
      onClose();
    }
  };

  const addAnchorText = () => {
    setAnchorTexts([...anchorTexts, '']);
  };

  const removeAnchorText = (index: number) => {
    if (anchorTexts.length > 1) {
      setAnchorTexts(anchorTexts.filter((_, i) => i !== index));
    }
  };

  const updateAnchorText = (index: number, value: string) => {
    const updated = [...anchorTexts];
    updated[index] = value;
    setAnchorTexts(updated);
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          {/* Header */}
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-2xl font-bold text-gray-900">Edit Link Opportunity</h2>
            <button
              onClick={handleClose}
              disabled={loading}
              className="text-gray-400 hover:text-gray-600 transition-colors p-1"
              aria-label="Close modal"
            >
              <X className="w-6 h-6" />
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Source Page */}
            <div>
              <label htmlFor="sourcePage" className="block text-sm font-medium text-gray-700 mb-1">
                Source Page <span className="text-red-600">*</span>
              </label>
              <input
                id="sourcePage"
                type="text"
                value={sourcePage}
                onChange={(e) => setSourcePage(e.target.value)}
                className="input w-full"
                placeholder="e.g., /blog/seo-best-practices"
                required
                disabled={loading}
              />
              <p className="mt-1 text-xs text-gray-500">
                The page path where this link opportunity exists
              </p>
            </div>

            {/* Target URL */}
            <div>
              <label htmlFor="targetUrl" className="block text-sm font-medium text-gray-700 mb-1">
                Target URL <span className="text-red-600">*</span>
              </label>
              <input
                id="targetUrl"
                type="url"
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                className="input w-full"
                placeholder="https://example.com/target-page"
                required
                disabled={loading}
              />
              <p className="mt-1 text-xs text-gray-500">
                The full URL where the link should point
              </p>
            </div>

            {/* Anchor Texts */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Anchor Texts <span className="text-red-600">*</span>
              </label>
              <div className="space-y-2">
                {anchorTexts.map((text, index) => (
                  <div key={index} className="flex gap-2">
                    <input
                      type="text"
                      value={text}
                      onChange={(e) => updateAnchorText(index, e.target.value)}
                      className="input flex-1"
                      placeholder="e.g., learn more about SEO"
                      disabled={loading}
                    />
                    {anchorTexts.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeAnchorText(index)}
                        className="px-3 py-2 text-red-600 hover:text-red-800 hover:bg-red-50 rounded transition-colors"
                        disabled={loading}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
              <button
                type="button"
                onClick={addAnchorText}
                className="mt-2 flex items-center gap-1 text-sm text-blue-600 hover:text-blue-800 font-medium"
                disabled={loading}
              >
                <Plus className="w-4 h-4" />
                Add Another Anchor Text
              </button>
              <p className="mt-1 text-xs text-gray-500">
                Alternative anchor text phrases for this link
              </p>
            </div>

            {/* Priority */}
            <div>
              <label htmlFor="priority" className="block text-sm font-medium text-gray-700 mb-1">
                Priority
              </label>
              <select
                id="priority"
                value={priority}
                onChange={(e) => setPriority(e.target.value as 'low' | 'medium' | 'high')}
                className="input w-full"
                disabled={loading}
              >
                <option value="low">Low - Nice to have</option>
                <option value="medium">Medium - Recommended</option>
                <option value="high">High - Important for SEO</option>
              </select>
              <p className="mt-1 text-xs text-gray-500">
                How important is this link for your SEO strategy?
              </p>
            </div>

            {/* Error Message */}
            {error && (
              <div className="bg-red-50 border border-red-200 rounded-md p-3">
                <p className="text-sm text-red-800">{error}</p>
              </div>
            )}

            {/* Actions */}
            <div className="flex justify-end gap-3 pt-4 border-t">
              <button
                type="button"
                onClick={handleClose}
                className="btn btn-outline"
                disabled={loading}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn btn-primary flex items-center gap-2"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  'Save Changes'
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
