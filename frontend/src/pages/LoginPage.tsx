/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Loader2, Lock, Mail } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { OAuthButtonGroup, OAuthDivider } from '../components/OAuthButton';
import { OAuthProvider } from '../services/oauthService';
import { recaptchaService } from '../services/recaptchaService';
import { AuthLayout } from '../components/auth';
import { FormField, Banner } from '../components/common';
import { AccessibleButton } from '../components/AccessibleButton';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'LoginPage' });

export function LoginPage() {
  // === STATE ===
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOAuthLoading] = useState(false);
  const [error, setError] = useState('');
  const [loginSuccess, setLoginSuccess] = useState(false);

  // === HOOKS ===
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { login, loginWithOAuth, isAuthenticated, isLoading: authLoading } = useAuth();

  // === EFFECTS ===
  useEffect(() => {
    // Set page title
    document.title = 'Login - Serelo';

    // Handle redirect messages
    const message = searchParams.get('message');
    if (message === 'verification_required') {
      toast('Please verify your email before logging in.', {
        icon: <Mail className="h-5 w-5" />,
        duration: 5000,
      });
    } else if (message === 'password_reset_success') {
      toast.success('Password reset successfully! Please login with your new password.');
    }

    // Preload reCAPTCHA v3
    if (recaptchaService.isConfigured()) {
      recaptchaService.loadRecaptcha().catch(err => {
        log.error('Failed to load reCAPTCHA', { error: err });
      });
    }
  }, [searchParams]);

  // Navigate to dashboard after successful login
  useEffect(() => {
    if (loginSuccess && isAuthenticated && !authLoading) {
      navigate('/dashboard');
    }
  }, [loginSuccess, isAuthenticated, authLoading, navigate]);

  // === HANDLERS ===
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    setLoginSuccess(false);

    try {
      // Get reCAPTCHA token (invisible, no user interaction)
      const captchaToken = await recaptchaService.getLoginToken();

      await login(email, password, captchaToken);
      toast.success('Welcome back!');
      setLoginSuccess(true); // Trigger navigation via useEffect
    } catch (err) {
      // Properly extract error message
      if (err instanceof Error) {
        setError(err.message);
      } else if (typeof err === 'object' && err !== null && 'message' in err) {
        setError(String((err as { message: unknown }).message));
      } else if (typeof err === 'string') {
        setError(err);
      } else {
        setError('Login failed. Please try again.');
      }
      log.error('Login error', { error: err });
    } finally {
      setLoading(false);
    }
  };

  const handleOAuthLogin = (provider: OAuthProvider) => {
    setError('');
    setOAuthLoading(true);
    loginWithOAuth(provider);
  };

  // === RENDER ===
  return (
    <AuthLayout
      maxWidth="md"
      showSocialProof
      title="Welcome Back"
      subtitle="Sign in to your Serelo account"
    >
      {/* OAuth Buttons */}
      <div className="mb-6">
        <OAuthButtonGroup
          providers={['google', 'github']}
          onInitiate={handleOAuthLogin}
          disabled={loading || oauthLoading}
          variant="login"
        />
      </div>

      <OAuthDivider />

      {/* Login Form */}
      <form onSubmit={handleSubmit} className="space-y-5 mt-6" data-testid="login-form">
        <FormField
          id="email"
          label="Email Address"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@example.com"
          autoComplete="email"
          required
          disabled={loading}
          icon={<Mail className="w-5 h-5" />}
        />

        <FormField
          id="password"
          label="Password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Enter your password"
          autoComplete="current-password"
          required
          disabled={loading}
          icon={<Lock className="w-5 h-5" />}
        />

        {/* Forgot password link */}
        <div className="flex justify-end">
          <Link
            to="/forgot-password"
            className="text-sm font-medium text-primary-600 hover:text-primary-700 transition-colors min-h-[44px] inline-flex items-center py-3 px-2"
            aria-label="Reset your password"
          >
            Forgot password?
          </Link>
        </div>

        {/* Error message */}
        {error && (
          <Banner
            variant="error"
            title="Authentication Error"
            message={error}
            dismissible
            onDismiss={() => setError('')}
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
              Signing in...
            </div>
          ) : (
            'Sign In'
          )}
        </AccessibleButton>
      </form>

      {/* Register link */}
      <p className="mt-6 text-center text-sm text-gray-600">
        Don't have an account?{' '}
        <Link
          to="/register"
          className="font-semibold text-primary-600 hover:text-primary-700 transition-colors min-h-[44px] inline-flex items-center py-3 px-2"
          aria-label="Create a new account"
        >
          Create one now
        </Link>
      </p>
    </AuthLayout>
  );
}
