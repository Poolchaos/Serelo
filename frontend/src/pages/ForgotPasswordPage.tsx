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
import { AuthLayout } from '../components/auth';
import { Banner, FormField } from '../components/common';
import { AccessibleButton } from '../components/AccessibleButton';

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
        <Banner
          variant="success"
          title="Check Your Email"
          message={
            <>
              <p>We've sent a password reset link to</p>
              <p className="font-semibold mt-1">{email}</p>
            </>
          }
        />

        {/* Instructions */}
        <div className="space-y-4">
          <p className="text-sm text-neutral-600 dark:text-neutral-400 text-center">
            Didn't receive the email? Check your spam folder or try again in a few minutes.
          </p>

          {/* Action buttons */}
          <div className="flex flex-col gap-3">
            <button
              onClick={() => {
                setSent(false);
                setEmail('');
              }}
              className="w-full px-4 py-3 text-sm font-semibold rounded-lg border border-gray-300 text-gray-700 hover:bg-gray-50 transition-colors"
              aria-label="Try a different email address"
            >
              Try Different Email
            </button>

            <Link
              to="/login"
              className="w-full px-4 py-3 text-sm font-semibold text-center rounded-lg bg-primary-600 hover:bg-primary-700 text-white transition-colors"
            >
              Back to Login
            </Link>
          </div>

          {/* Security note */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <p className="flex items-center justify-center gap-2 text-xs text-gray-500">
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
        <FormField
          id="email"
          label="Email Address"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Enter your email address"
          required
          disabled={loading}
          autoComplete="email"
          icon={<Mail className="w-5 h-5" />}
        />

        {/* Error message */}
        {error && (
          <Banner
            variant="error"
            title="Error"
            message={error}
          />
        )}

        {/* Submit button */}
        <AccessibleButton
          type="submit"
          variant="primary"
          size="lg"
          disabled={loading}
          className="w-full"
        >
          {loading ? (
            <div className="flex items-center justify-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              Sending reset link...
            </div>
          ) : (
            'Send Reset Link'
          )}
        </AccessibleButton>
      </form>

      {/* Login link */}
      <div className="mt-6 text-center">
        <p className="text-sm text-gray-500">
          Remember your password?{' '}
          <Link
            to="/login"
            className="font-semibold text-primary-600 hover:text-primary-700 transition-colors"
          >
            Back to Login
          </Link>
        </p>
      </div>

      {/* Security note */}
      <div className="mt-6 pt-6 border-t border-gray-200">
        <p className="flex items-center justify-center gap-2 text-xs text-gray-500">
          <Lock className="h-3 w-3" />
          <span>Reset links expire after 1 hour for security</span>
        </p>
      </div>
    </AuthLayout>
  );
}