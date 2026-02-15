/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

/**
 * Connect to WordPress Modal
 * Form to add new WordPress site connections
 */

import { useState } from 'react';
import { Loader2, CheckCircle2, AlertCircle, ExternalLink } from 'lucide-react';
import toast from 'react-hot-toast';
import { Modal } from '../common/Modal';
import { wordpressService } from '../../services/wordpressService';

interface ConnectWordPressModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: () => void;
  organizationId?: string;
}

interface ConnectionForm {
  siteUrl: string;
  siteName: string;
  username: string;
  applicationPassword: string;
}

export default function ConnectWordPressModal({
  isOpen,
  onClose,
  onSuccess,
  organizationId,
}: ConnectWordPressModalProps) {
  const [form, setForm] = useState<ConnectionForm>({
    siteUrl: '',
    siteName: '',
    username: '',
    applicationPassword: '',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{
    status: 'success' | 'error';
    message: string;
    wpVersion?: string;
    wpUserName?: string;
    wpUserRoles?: string[];
  } | null>(null);

  const handleChange = (field: keyof ConnectionForm, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setError(null);
    setTestResult(null);
  };

  const validateForm = () => {
    if (!form.siteUrl.trim()) {
      setError('WordPress site URL is required');
      return false;
    }

    if (!form.siteUrl.startsWith('http://') && !form.siteUrl.startsWith('https://')) {
      setError('Site URL must start with http:// or https://');
      return false;
    }

    if (!form.username.trim()) {
      setError('WordPress username is required');
      return false;
    }

    if (!form.applicationPassword.trim()) {
      setError('Application password is required');
      return false;
    }

    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setTestResult(null);

    if (!validateForm()) {
      return;
    }

    setIsSubmitting(true);

    try {
      const data = {
        site_url: form.siteUrl.trim(),
        site_name: form.siteName.trim() || undefined,
        username: form.username.trim(),
        application_password: form.applicationPassword.trim(),
        organization_id: organizationId,
      };

      const result = await wordpressService.createConnection(data);

      setTestResult({
        status: 'success',
        message: 'Connection successful!',
        wpVersion: result.wp_version,
        wpUserName: result.username,
      });

      toast.success('WordPress connection added successfully!');

      // Wait a moment to show success, then close and callback
      setTimeout(() => {
        onClose();
        onSuccess?.();
        resetForm();
      }, 1500);
    } catch (err) {
      let errorMessage = 'Failed to connect to WordPress';
      if (err && typeof err === 'object' && 'response' in err) {
        errorMessage = (err as { response?: { data?: { detail?: string } } }).response?.data?.detail || errorMessage;
      } else if (err instanceof Error) {
        errorMessage = err.message;
      }

      setTestResult({
        status: 'error',
        message: errorMessage,
      });
      setError(errorMessage);
      console.error('Error connecting to WordPress:', err);
    } finally {
      setIsSubmitting(false);
    }
  };

  const resetForm = () => {
    setForm({
      siteUrl: '',
      siteName: '',
      username: '',
      applicationPassword: '',
    });
    setError(null);
    setTestResult(null);
  };

  const handleClose = () => {
    resetForm();
    onClose();
  };

  const footer = (
    <div className="flex gap-3">
      <button
        data-testid="wordpress-connect-submit"
        onClick={handleSubmit}
        disabled={isSubmitting}
        className="flex-1 px-4 py-2 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
      >
        {isSubmitting ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            Connecting...
          </>
        ) : (
          'Connect WordPress'
        )}
      </button>
      <button
        data-testid="wordpress-connect-cancel"
        onClick={handleClose}
        disabled={isSubmitting}
        className="flex-1 px-4 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg text-neutral-700 dark:text-neutral-300 font-medium hover:bg-neutral-50 dark:hover:bg-neutral-700 transition-colors disabled:opacity-50"
      >
        Cancel
      </button>
    </div>
  );

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Connect WordPress Site"
      size="lg"
      loading={isSubmitting}
      footer={footer}
    >
      <div className="space-y-4">
        <p className="text-sm text-neutral-600 dark:text-neutral-400">
          Connect your WordPress site to publish content directly from Serelo.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Site URL */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              WordPress Site URL <span className="text-red-500">*</span>
            </label>
            <input
              type="url"
              data-testid="wordpress-site-url"
              value={form.siteUrl}
              onChange={(e) => handleChange('siteUrl', e.target.value)}
              placeholder="https://example.com"
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100 placeholder:text-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <p className="text-xs text-neutral-500 dark:text-neutral-400">
              The full URL of your WordPress site (including http:// or https://)
            </p>
          </div>

          {/* Site Name */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Site Name (Optional)
            </label>
            <input
              type="text"
              data-testid="wordpress-site-name"
              value={form.siteName}
              onChange={(e) => handleChange('siteName', e.target.value)}
              placeholder="My Blog"
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100 placeholder:text-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <p className="text-xs text-neutral-500 dark:text-neutral-400">
              A friendly name to identify this connection
            </p>
          </div>

          {/* Username */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              WordPress Username <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              data-testid="wordpress-username"
              value={form.username}
              onChange={(e) => handleChange('username', e.target.value)}
              placeholder="admin"
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100 placeholder:text-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          {/* Application Password */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300">
              Application Password <span className="text-red-500">*</span>
            </label>
            <input
              type="password"
              data-testid="wordpress-app-password"
              value={form.applicationPassword}
              onChange={(e) => handleChange('applicationPassword', e.target.value)}
              placeholder="xxxx xxxx xxxx xxxx xxxx xxxx"
              className="w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-neutral-100 placeholder:text-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary font-mono"
            />
            <div className="flex items-start gap-2 p-2 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded text-xs">
              <AlertCircle className="w-4 h-4 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
              <div className="text-blue-800 dark:text-blue-200">
                <p className="font-medium mb-1">How to generate an Application Password:</p>
                <ol className="list-decimal list-inside space-y-1">
                  <li>Go to your WordPress admin dashboard</li>
                  <li>Navigate to Users → Your Profile</li>
                  <li>Scroll to "Application Passwords" section</li>
                  <li>Enter a name like "Serelo" and click "Add New Application Password"</li>
                  <li>Copy the generated password and paste it here</li>
                </ol>
                <a
                  href="https://make.wordpress.org/core/2020/11/05/application-passwords-integration-guide/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-blue-600 dark:text-blue-400 hover:underline mt-2"
                >
                  Learn more
                  <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            </div>
          </div>

          {/* Error Message - only show if no testResult (to avoid duplicate) */}
          {error && !testResult && (
            <div
              data-testid="wordpress-connect-error"
              className="flex items-start gap-3 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg"
            >
              <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
              <p className="text-sm text-red-800 dark:text-red-200">{error}</p>
            </div>
          )}

          {/* Test Result */}
          {testResult && (
            <div
              className={`flex items-start gap-3 p-3 rounded-lg border ${
                testResult.status === 'success'
                  ? 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'
                  : 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
              }`}
            >
              {testResult.status === 'success' ? (
                <CheckCircle2 className="w-5 h-5 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
              ) : (
                <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
              )}
              <div className="flex-1">
                <p
                  className={`text-sm font-semibold ${
                    testResult.status === 'success'
                      ? 'text-green-800 dark:text-green-200'
                      : 'text-red-800 dark:text-red-200'
                  }`}
                >
                  {testResult.message}
                </p>
                {testResult.status === 'success' && testResult.wpVersion && (
                  <p
                    className="text-xs text-green-700 dark:text-green-300 mt-1"
                  >
                    WordPress {testResult.wpVersion}
                    {testResult.wpUserName && ` • ${testResult.wpUserName}`}
                  </p>
                )}
              </div>
            </div>
          )}
        </form>
      </div>
    </Modal>
  );
}
