import React, { useState } from 'react';
import { Building2, AlertCircle, Loader2 } from 'lucide-react';
import apiClient from '../../services/apiClient';
import { Modal } from '../common/Modal';

interface Organization {
  id: string;
  name: string;
  slug: string;
  plan: string;
  defaultRole: string;
  createdBy: string;
  createdAt: string;
  updatedAt: string;
}

interface CreateOrganizationModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (organization: Organization) => void;
}

const CreateOrganizationModal: React.FC<CreateOrganizationModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    plan: 'free',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Auto-generate slug from name
  const handleNameChange = (value: string) => {
    setFormData({
      ...formData,
      name: value,
      slug: value
        .toLowerCase()
        .replace(/[^a-z0-9\s-]/g, '')
        .replace(/\s+/g, '-')
        .replace(/-+/g, '-')
        .slice(0, 50),
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validation
    if (formData.name.length < 2) {
      setError('Organization name must be at least 2 characters');
      return;
    }
    if (formData.slug.length < 2) {
      setError('Slug must be at least 2 characters');
      return;
    }
    if (!/^[a-z0-9-]+$/.test(formData.slug)) {
      setError('Slug can only contain lowercase letters, numbers, and hyphens');
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await apiClient.post('/organizations', formData);
      onSuccess(response.data);
      setFormData({ name: '', slug: '', plan: 'free' });
      onClose();
    } catch (err) {
      console.error('Failed to create organization:', err);
      const error = err as { response?: { data?: { detail?: string; message?: string } } };
      setError(
        error.response?.data?.detail ||
          error.response?.data?.message ||
          'Failed to create organization'
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Create Organization"
      size="lg"
      loading={isSubmitting}
      footer={
        <div className="flex gap-3">
          <button
            type="button"
            onClick={onClose}
            className="flex-1 px-4 py-2.5 bg-white dark:bg-gray-800 text-neutral-700 dark:text-white rounded-lg hover:bg-neutral-50 dark:hover:bg-gray-700 transition-colors font-medium border border-neutral-300 dark:border-gray-700"
            disabled={isSubmitting}
          >
            Cancel
          </button>
          <button
            type="submit"
            form="create-org-form"
            className="flex-1 px-4 py-2.5 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            disabled={isSubmitting}
          >
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Creating...
              </>
            ) : (
              <>
                <Building2 className="h-4 w-4" />
                Create Organization
              </>
            )}
          </button>
        </div>
      }
    >
      <form id="create-org-form" onSubmit={handleSubmit} className="space-y-6">
        {/* Error Alert */}
        {error && (
          <div className="flex items-start gap-3 p-4 bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/20 rounded-lg">
            <AlertCircle className="h-5 w-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <h4 className="text-sm font-medium text-red-800 dark:text-red-400">Error</h4>
              <p className="text-sm text-red-700 dark:text-red-300 mt-1">{error}</p>
            </div>
          </div>
        )}

        {/* Organization Name */}
        <div>
          <label className="block text-sm font-medium text-neutral-700 dark:text-gray-300 mb-2">
            Organization Name <span className="text-red-600 dark:text-red-400">*</span>
          </label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => handleNameChange(e.target.value)}
            className="w-full px-4 py-2.5 bg-white dark:bg-gray-800 border border-neutral-300 dark:border-gray-700 rounded-lg text-neutral-900 dark:text-white placeholder-neutral-400 dark:placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-shadow"
            placeholder="Acme Inc."
            required
            minLength={2}
            maxLength={100}
            disabled={isSubmitting}
          />
          <p className="text-xs text-neutral-500 dark:text-gray-500 mt-1.5">
            The name of your company or team
          </p>
        </div>

        {/* Slug */}
        <div>
          <label className="block text-sm font-medium text-neutral-700 dark:text-gray-300 mb-2">
            Organization Slug <span className="text-red-600 dark:text-red-400">*</span>
          </label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-neutral-500 dark:text-gray-500 text-sm">
              {window.location.hostname}/
            </span>
            <input
              type="text"
              value={formData.slug}
              onChange={(e) =>
                setFormData({ ...formData, slug: e.target.value })
              }
              className="w-full pl-24 pr-4 py-2.5 bg-white dark:bg-gray-800 border border-neutral-300 dark:border-gray-700 rounded-lg text-neutral-900 dark:text-white placeholder-neutral-400 dark:placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-shadow font-mono text-sm"
              placeholder="acme-inc"
              required
              minLength={2}
              maxLength={50}
              pattern="[a-z0-9\-]+"
              disabled={isSubmitting}
            />
          </div>
          <p className="text-xs text-neutral-500 dark:text-gray-500 mt-1.5">
            URL-friendly identifier (lowercase letters, numbers, hyphens only)
          </p>
        </div>

        {/* Plan Selection */}
        <div>
          <label className="block text-sm font-medium text-neutral-700 dark:text-gray-300 mb-2">
            Subscription Plan
          </label>
          <select
            value={formData.plan}
            onChange={(e) =>
              setFormData({ ...formData, plan: e.target.value })
            }
            className="w-full px-4 py-2.5 bg-white dark:bg-gray-800 border border-neutral-300 dark:border-gray-700 rounded-lg text-neutral-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-shadow"
            disabled={isSubmitting}
          >
            <option value="free">Free - 10K words/month</option>
            <option value="starter">Starter - 40K words/month</option>
            <option value="pro">Pro - 200K words/month</option>
            <option value="business">Business - 1M words/month</option>
            <option value="enterprise">Enterprise - Unlimited</option>
          </select>
          <p className="text-xs text-neutral-500 dark:text-gray-500 mt-1.5">
            You can upgrade or downgrade at any time
          </p>
        </div>

        {/* Info Box */}
        <div className="flex items-start gap-3 p-4 bg-purple-50 dark:bg-purple-500/10 border border-purple-200 dark:border-purple-500/20 rounded-lg">
          <Building2 className="h-5 w-5 text-purple-600 dark:text-purple-400 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <h4 className="text-sm font-medium text-purple-800 dark:text-purple-400">
              Organization Benefits
            </h4>
            <ul className="text-sm text-purple-700 dark:text-purple-300 mt-2 space-y-1 list-disc list-inside">
              <li>Collaborate with team members</li>
              <li>Share projects and templates</li>
              <li>Centralized billing and quota management</li>
              <li>Audit logs for compliance</li>
            </ul>
          </div>
        </div>
      </form>
    </Modal>
  );
};

export default CreateOrganizationModal;
