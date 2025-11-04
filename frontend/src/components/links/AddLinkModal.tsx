/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * AddLinkModal Component
 *
 * Modal form for creating a new internal link opportunity
 */

import { useState, FormEvent } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Modal } from '../common/Modal';
import { AxiosError } from 'axios';

interface AddLinkModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: {
    sourcePage: string;
    targetUrl: string;
    anchorTexts: string[];
    priority: 'low' | 'medium' | 'high';
  }) => Promise<void>;
}

export function AddLinkModal({ isOpen, onClose, onSubmit }: AddLinkModalProps) {
  const [sourcePage, setSourcePage] = useState('');
  const [targetUrl, setTargetUrl] = useState('');
  const [anchorTexts, setAnchorTexts] = useState<string[]>(['']);
  const [priority, setPriority] = useState<'low' | 'medium' | 'high'>('medium');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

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
      await onSubmit({
        sourcePage: sourcePage.trim(),
        targetUrl: targetUrl.trim(),
        anchorTexts: validAnchorTexts,
        priority
      });

      // Reset form and close modal on success
      setSourcePage('');
      setTargetUrl('');
      setAnchorTexts(['']);
      setPriority('medium');
      onClose();
    } catch (err) {
      // Check for duplicate link error (409)
      const axiosError = err as AxiosError<{ detail?: string }>;
      if (axiosError?.response?.status === 409) {
        setError('This link already exists in your project. Each target URL can only be added once.');
      } else {
        // Generic error handling
        const message = axiosError?.response?.data?.detail || (err instanceof Error ? err.message : null) || 'Failed to create link';
        setError(message);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading) {
      setSourcePage('');
      setTargetUrl('');
      setAnchorTexts(['']);
      setPriority('medium');
      setError('');
      onClose();
    }
  };

  const addAnchorText = () => {
    setAnchorTexts([...anchorTexts, '']);
  };

  const removeAnchorText = (index: number) => {
    setAnchorTexts(anchorTexts.filter((_, i) => i !== index));
  };

  const updateAnchorText = (index: number, value: string) => {
    const updated = [...anchorTexts];
    updated[index] = value;
    setAnchorTexts(updated);
  };

  if (!isOpen) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Add Link Opportunity"
      size="md"
      loading={loading}
      footer={
        <div className="flex justify-end gap-3">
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
            form="add-link-form"
            className="btn btn-primary"
            disabled={loading}
          >
            Add Link
          </button>
        </div>
      }
    >
      <form id="add-link-form" onSubmit={handleSubmit} className="space-y-5">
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
          </form>
        </Modal>
      );
    }
