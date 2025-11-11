/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Loader2, XCircle, CheckCircle } from 'lucide-react';
import { authService } from '../services/authService';
import { AuthLayout, AuthFormField, PasswordStrengthMeter } from '../components/auth';

export function ResetPasswordPage() {
  // === STATE ===
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [confirmPasswordError, setConfirmPasswordError] = useState('');

  // === HOOKS ===
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get('token');

  // === EFFECTS ===
  useEffect(() => {
    document.title = 'Reset Password - Serelo';

    if (!token) {
      setError('Invalid or missing reset token');
    }
  }, [token]);

  // Validate confirm password match
  useEffect(() => {
    if (confirmPassword && password !== confirmPassword) {
      setConfirmPasswordError('Passwords do not match');
    } else {
      setConfirmPasswordError('');
    }
  }, [password, confirmPassword]);

  // === HANDLERS ===
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setConfirmPasswordError('Passwords do not match');
      return;
    }

    if (password.length < 12) {
      setError('Password must be at least 12 characters long');
      return;
    }

    if (!token) {
      setError('Invalid or missing reset token');
      return;
    }

    setLoading(true);

    try {
      await authService.confirmPasswordReset(token, password);
      setSuccess(true);

      // Redirect to login after a delay
      setTimeout(() => {
        navigate('/login', {
          state: { message: 'Password reset successfully. Please login with your new password.' }
        });
      }, 2000);
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Password reset failed. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  // === RENDER: INVALID TOKEN STATE ===
  if (!token) {
    return (
      <AuthLayout
        maxWidth="md"
        showSocialProof={false}
        title="Invalid Reset Link"
        subtitle="This password reset link is invalid or has expired"
      >
        <div className="bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-700 rounded-lg p-6 mb-6 text-center">
          <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-error-100 dark:bg-error-900/30 mb-4">
            <XCircle className="h-8 w-8 text-error-600 dark:text-error-400" />
          </div>
          <p className="text-gray-700 dark:text-gray-300 mb-4">
            This password reset link is invalid or has expired. Please request a new one.
          </p>
          <Link
            to="/forgot-password"
            className="btn btn-primary bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 focus:ring-primary-500 text-white"
          >
            Request New Reset Link
          </Link>
        </div>
      </AuthLayout>
    );
  }

  // === RENDER: SUCCESS STATE ===
  if (success) {
    return (
      <AuthLayout
        maxWidth="md"
        showSocialProof={false}
        title="Password Reset Successful"
        subtitle="Your password has been reset successfully"
      >
        <div
          className="bg-success-50 dark:bg-success-900/20 border border-success-200 dark:border-success-700 rounded-lg p-6 text-center"
          data-testid="success-message"
          role="alert"
          aria-live="polite"
        >
          <div className="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-success-100 dark:bg-success-900/30 mb-4">
            <CheckCircle className="h-8 w-8 text-success-600 dark:text-success-400" />
          </div>
          <p className="text-gray-700 dark:text-gray-300 mb-1">
            Your password has been reset successfully.
          </p>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Redirecting to login...
          </p>
        </div>
      </AuthLayout>
    );
  }

  // === RENDER: FORM STATE ===
  return (
    <AuthLayout
      maxWidth="md"
      showSocialProof={false}
      title="Reset Your Password"
      subtitle="Enter your new password below"
    >
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* New password with strength meter */}
        <div className="space-y-2">
          <AuthFormField
            id="password"
            label="New Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Create a strong password"
            required
            disabled={loading}
            autoComplete="new-password"
            helperText="Minimum 12 characters"
          />
          <PasswordStrengthMeter
            password={password}
            showRequirements
          />
        </div>

        {/* Confirm password */}
        <AuthFormField
          id="confirmPassword"
          label="Confirm Password"
          type="password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          error={confirmPasswordError}
          placeholder="Confirm your new password"
          required
          disabled={loading}
          autoComplete="new-password"
        />

        {/* Error message */}
        {error && (
          <div
            className="bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-700 rounded-lg p-4"
            data-testid="error-message"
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
              Resetting Password...
            </div>
          ) : (
            'Reset Password'
          )}
        </button>
      </form>

      {/* Login link */}
      <p className="mt-6 text-center text-sm text-gray-600 dark:text-gray-400">
        Remember your password?{' '}
        <Link
          to="/login"
          className="font-semibold text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 transition-colors"
        >
          Back to Login
        </Link>
      </p>
    </AuthLayout>
  );
}
