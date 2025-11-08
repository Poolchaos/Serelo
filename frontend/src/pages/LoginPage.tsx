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
import { AuthLayout, AuthFormField } from '../components/auth';
import toast from 'react-hot-toast';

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
        console.error('[Login] Failed to load reCAPTCHA:', err);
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
      console.error('[Login] Error:', err);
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
        <AuthFormField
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

        <AuthFormField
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
            className="text-sm font-medium text-brand-artemis hover:text-brand-artemis-dark transition-colors min-h-[44px] inline-flex items-center py-3 px-2"
            aria-label="Reset your password"
          >
            Forgot password?
          </Link>
        </div>

        {/* Error message */}
        {error && (
          <div
            id="login-error"
            className="bg-red-50 border border-red-200 rounded-lg p-4"
            data-testid="error-message"
            role="alert"
            aria-live="assertive"
          >
            <div className="flex items-start gap-3">
              <svg className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
              <div>
                <h3 className="text-sm font-semibold text-red-800">Authentication Error</h3>
                <p className="mt-1 text-sm text-red-700">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Submit button */}
        <button
          type="submit"
          disabled={loading}
          className="btn btn-primary w-full text-base font-semibold bg-brand-artemis hover:bg-brand-artemis-dark focus:ring-brand-artemis"
        >
          {loading ? (
            <div className="flex items-center justify-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              Signing in...
            </div>
          ) : (
            'Sign In'
          )}
        </button>
      </form>

      {/* Register link */}
      <p className="mt-6 text-center text-sm text-gray-600">
        Don't have an account?{' '}
        <Link
          to="/register"
          className="font-semibold text-brand-artemis hover:text-brand-artemis-dark transition-colors min-h-[44px] inline-flex items-center py-3 px-2"
          aria-label="Create a new account"
        >
          Create one now
        </Link>
      </p>
    </AuthLayout>
  );
}
