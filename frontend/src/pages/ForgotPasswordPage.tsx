/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Loader2, Lock, Mail } from 'lucide-react';
import { authService } from '../services/authService';
import { AuthLayout, AuthFormField } from '../components/auth';

export function ForgotPasswordPage() {
  // === STATE ===
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState('');

  // === EFFECTS ===
  useEffect(() => {
    document.title = 'Forgot Password - Serelo';
  }, []);

  // === HANDLERS ===
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await authService.requestPasswordReset(email);
      setSent(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send reset email');
    } finally {
      setLoading(false);
    }
  };

  // === RENDER: SUCCESS STATE ===
  if (sent) {
    return (
      <AuthLayout
        maxWidth="md"
        showSocialProof={false}
        title="Check Your Email"
        subtitle="We've sent you a password reset link"
      >
        {/* Success message */}
        <div
          className="bg-success-50 dark:bg-success-900/20 border border-success-200 dark:border-success-700 rounded-lg p-6 mb-6 text-center"
          data-testid="success-message"
          role="alert"
          aria-live="polite"
        >
          <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-success-100 dark:bg-success-900/30 mb-4">
            <Mail className="h-8 w-8 text-success-600 dark:text-success-400" />
          </div>
          <p className="text-gray-700 dark:text-gray-300 mb-1">
            We've sent a password reset link to
          </p>
          <p className="text-gray-900 dark:text-white font-semibold">{email}</p>
        </div>

        {/* Instructions */}
        <div className="space-y-4">
          <p className="text-sm text-gray-600 dark:text-gray-400 text-center">
            Didn't receive the email? Check your spam folder or try again in a few minutes.
          </p>

          {/* Action buttons */}
          <div className="flex flex-col gap-3">
            <button
              onClick={() => {
                setSent(false);
                setEmail('');
              }}
              className="btn btn-outline w-full"
              aria-label="Try a different email address"
            >
              Try Different Email
            </button>

            <Link
              to="/login"
              className="btn btn-primary w-full text-center bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 focus:ring-primary-500 text-white"
            >
              Back to Login
            </Link>
          </div>

          {/* Security note */}
          <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700">
            <p className="flex items-center justify-center gap-2 text-xs text-gray-500 dark:text-gray-400">
              <Lock className="h-3 w-3" />
              <span>Reset links expire after 1 hour for security</span>
            </p>
          </div>
        </div>
      </AuthLayout>
    );
  }

  // === RENDER: FORM STATE ===
  return (
    <AuthLayout
      maxWidth="md"
      showSocialProof={false}
      title="Forgot Password?"
      subtitle="No worries! Enter your email and we'll send you a reset link."
    >
      <form onSubmit={handleSubmit} className="space-y-6" data-testid="forgot-password-form">
        {/* Email input */}
        <AuthFormField
          id="email"
          label="Email Address"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Enter your email address"
          required
          disabled={loading}
          autoComplete="email"
        />

        {/* Error message */}
        {error && (
          <div
            className="bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-700 rounded-lg p-4"
            role="alert"
            aria-live="assertive"
          >
            <div className="flex items-start gap-3">
              <svg className="w-5 h-5 text-error-600 dark:text-error-400 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
              <div>
                <h3 className="text-sm font-semibold text-error-800 dark:text-error-200">Error</h3>
                <p className="mt-1 text-sm text-error-700 dark:text-error-300">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Submit button */}
        <button
          type="submit"
          disabled={loading}
          className="btn btn-primary w-full text-base font-semibold bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 focus:ring-primary-500 text-white"
        >
          {loading ? (
            <div className="flex items-center justify-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              Sending reset link...
            </div>
          ) : (
            'Send Reset Link'
          )}
        </button>
      </form>

      {/* Login link */}
      <div className="mt-6 text-center">
        <p className="text-sm text-gray-600 dark:text-gray-400">
          Remember your password?{' '}
          <Link
            to="/login"
            className="font-semibold text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 transition-colors"
          >
            Back to Login
          </Link>
        </p>
      </div>

      {/* Security note */}
      <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700">
        <p className="flex items-center justify-center gap-2 text-xs text-gray-500 dark:text-gray-400">
          <Lock className="h-3 w-3" />
          <span>Reset links expire after 1 hour for security</span>
        </p>
      </div>
    </AuthLayout>
  );
}