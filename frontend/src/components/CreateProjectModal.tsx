/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { createPortal } from 'react-dom';

interface CreateProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: { name: string; description: string }) => Promise<void>;
  initialData?: { name: string; description: string };
  mode?: 'create' | 'edit';
  existingProjects?: Array<{ id?: string; name: string }>;
}

export function CreateProjectModal({
  isOpen,
  onClose,
  onSubmit,
  initialData,
  mode = 'create',
  existingProjects = []
}: CreateProjectModalProps) {
  const [name, setName] = useState(initialData?.name || '');
  const [description, setDescription] = useState(initialData?.description || '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [nameError, setNameError] = useState('');

  // Update form when initialData changes (for edit mode)
  useEffect(() => {
    if (initialData) {
      setName(initialData.name);
      setDescription(initialData.description);
    }
  }, [initialData]);

  // Validate name for duplicates
  const validateName = (value: string) => {
    if (!value.trim()) {
      setNameError('');
      return;
    }

    const trimmedName = value.trim().toLowerCase();
    const originalName = initialData?.name?.toLowerCase();

    // Skip validation if the name hasn't changed (edit mode)
    if (mode === 'edit' && trimmedName === originalName) {
      setNameError('');
      return;
    }

    const isDuplicate = existingProjects.some(
      project => project.name.toLowerCase() === trimmedName
    );

    if (isDuplicate) {
      setNameError('A project with this name already exists');
    } else {
      setNameError('');
    }
  };

  const handleNameChange = (value: string) => {
    setName(value);
    validateName(value);
  };

  if (!isOpen) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    // Re-validate before submit
    validateName(name);
    if (nameError) {
      return;
    }

    setLoading(true);

    try {
      await onSubmit({ name, description });
      // Reset form and close modal on success
      setName('');
      setDescription('');
      setNameError('');
      onClose();
    } catch (err) {
      console.error('[CreateProjectModal] Error details:', err);

      let errorMessage = 'Failed to create project';

      // Type guard for AxiosError
      if (err && typeof err === 'object' && 'isAxiosError' in err) {
        const axiosError = err as { response?: { status: number; data?: { detail?: string; message?: string } }; request?: unknown };

        if (axiosError.response) {
          // The request was made and the server responded with a status code
          // that falls out of the range of 2xx
          const status = axiosError.response.status;
          const data = axiosError.response.data;
          errorMessage = `Server error (${status}): ${data?.detail || data?.message || 'Unknown error'}`;
        } else if (axiosError.request) {
          // The request was made but no response was received
          errorMessage = 'No response from server. Please check your connection or try disabling browser extensions.';
        }
      } else if (err instanceof Error) {
        errorMessage = err.message;
      }

      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading) {
      setName('');
      setDescription('');
      setError('');
      setNameError('');
      onClose();
    }
  };

  if (!isOpen) return null;

  const modalContent = (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
        <div className="p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-2xl font-bold text-gray-900">
              {mode === 'edit' ? 'Edit Project' : 'Create New Project'}
            </h2>
            <button
              onClick={handleClose}
              disabled={loading}
              className="text-gray-400 hover:text-gray-600 text-2xl leading-none"
            >
              &times;
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-gray-700 mb-1">
                Project Name *
              </label>
              <input
                id="name"
                type="text"
                value={name}
                onChange={(e) => handleNameChange(e.target.value)}
                className={`input ${nameError ? 'border-red-500 focus:border-red-500 focus:ring-red-500' : ''}`}
                placeholder="Enter project name"
                required
                disabled={loading}
                maxLength={100}
              />
              {nameError && (
                <p className="mt-1 text-sm text-red-600">{nameError}</p>
              )}
            </div>

            <div>
              <label htmlFor="description" className="block text-sm font-medium text-gray-700 mb-1">
                Description (Optional)
              </label>
              <textarea
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="input"
                placeholder="Enter project description"
                disabled={loading}
                rows={4}
                maxLength={500}
              />
            </div>

            {error && (
              <div className="error-text">
                {error}
              </div>
            )}

            <div className="flex gap-3 pt-4">
              <button
                type="button"
                onClick={handleClose}
                disabled={loading}
                className="btn btn-secondary flex-1"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading || !name.trim() || !!nameError}
                className="btn btn-primary flex-1"
              >
                {loading
                  ? (mode === 'edit' ? 'Saving...' : 'Creating...')
                  : (mode === 'edit' ? 'Save Changes' : 'Create Project')}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );

  return createPortal(modalContent, document.body);
}
