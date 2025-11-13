/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Loader2, Lock } from 'lucide-react';
import { authService } from '../services/authService';
import { AuthLayout, PasswordStrengthMeter } from '../components/auth';
import { Banner, FormField } from '../components/common';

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
        <Banner
          variant="error"
          title="Invalid Reset Link"
          message="This password reset link is invalid or has expired. Please request a new one."
          actions={
            <Link
              to="/forgot-password"
              className="btn btn-primary bg-primary-600 hover:bg-primary-700 dark:bg-primary-700 dark:hover:bg-primary-600 focus:ring-primary-500 text-white"
            >
              Request New Reset Link
            </Link>
          }
        />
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
        <Banner
          variant="success"
          title="Password Reset Successful"
          message={
            <>
              <p>Your password has been reset successfully.</p>
              <p className="text-sm mt-1">Redirecting to login...</p>
            </>
          }
        />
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
          <FormField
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
            icon={<Lock className="w-5 h-5" />}
          />
          <PasswordStrengthMeter
            password={password}
            showRequirements
          />
        </div>

        {/* Confirm password */}
        <FormField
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
          icon={<Lock className="w-5 h-5" />}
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
