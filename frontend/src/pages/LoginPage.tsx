/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect, useRef } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Loader2, Lock, Mail } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { OAuthButtonGroup, OAuthDivider } from '../components/OAuthButton';
import { OAuthProvider } from '../services/oauthService';
import { recaptchaService } from '../services/recaptchaService';
import toast from 'react-hot-toast';

export function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOAuthLoading] = useState(false);
  const [error, setError] = useState('');
  const [emailInvalid, setEmailInvalid] = useState(false);
  const [passwordInvalid, setPasswordInvalid] = useState(false);
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { login, loginWithOAuth } = useAuth();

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

  // Check HTML5 validity on input change
  const handleEmailChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setEmail(e.target.value);
    setEmailInvalid(!e.target.validity.valid);
  };

  const handlePasswordChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setPassword(e.target.value);
    setPasswordInvalid(!e.target.validity.valid);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    // Check HTML5 validation
    const emailValid = emailRef.current?.checkValidity() ?? true;
    const passwordValid = passwordRef.current?.checkValidity() ?? true;

    setEmailInvalid(!emailValid);
    setPasswordInvalid(!passwordValid);

    if (!emailValid || !passwordValid) {
      return;
    }

    setError('');
    setLoading(true);

    try {
      // Get reCAPTCHA token (invisible, no user interaction)
      const captchaToken = await recaptchaService.getLoginToken();

      await login(email, password, captchaToken);
      toast.success('Welcome back!');
      // Navigate after successful login
      navigate('/dashboard');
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

    // This will redirect to OAuth provider immediately
    loginWithOAuth(provider);
    // Code after this won't execute due to redirect
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4 pb-20">
      <div className="card max-w-md w-full shadow-lg border-0">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Welcome Back</h1>
          <p className="text-gray-600">Sign in to your Serelo account</p>
        </div>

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

        <form onSubmit={handleSubmit} className="space-y-6" data-testid="login-form">
          <div>
            <label htmlFor="email" id="email-label" className="block text-sm font-medium text-gray-700 mb-2">
              Email Address
            </label>
            <input
              ref={emailRef}
              id="email"
              type="email"
              value={email}
              onChange={handleEmailChange}
              className="input focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Enter your email address"
              required
              disabled={loading}
              autoComplete="email"
              aria-labelledby="email-label"
              aria-invalid={emailInvalid}
              aria-describedby={error ? 'login-error' : undefined}
            />
          </div>

          <div>
            <label htmlFor="password" id="password-label" className="block text-sm font-medium text-gray-700 mb-2">
              Password
            </label>
            <input
              ref={passwordRef}
              id="password"
              type="password"
              value={password}
              onChange={handlePasswordChange}
              className="input focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Enter your password"
              required
              disabled={loading}
              autoComplete="current-password"
              aria-labelledby="password-label"
              aria-invalid={passwordInvalid}
              aria-describedby={error ? 'login-error' : undefined}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="text-sm">
              <Link
                to="/forgot-password"
                className="link-touch font-medium text-blue-600 hover:text-blue-500"
                aria-label="Reset your password"
              >
                Forgot your password?
              </Link>
            </div>
          </div>

          {error && (
            <div
              id="login-error"
              className="error alert-error bg-red-50 border border-red-200 rounded-md p-4"
              data-testid="error-message"
              role="alert"
              aria-live="assertive"
            >
              <div className="flex">
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">
                    Authentication Error
                  </h3>
                  <div className="mt-1 text-sm text-red-700">
                    {error}
                  </div>
                </div>
              </div>
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary w-full text-base font-medium transition-all duration-200 hover:shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
            disabled={loading}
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

        <div className="mt-8 text-center">
          <p className="text-sm text-gray-600">
            Don't have an account?{' '}
            <Link
              to="/register"
              className="link-touch font-medium text-blue-600 hover:text-blue-500"
              aria-label="Create a new account"
            >
              Create one now
            </Link>
          </p>
        </div>

        <div className="mt-8 pt-6 border-t border-gray-200">
          <div className="text-xs text-gray-500 text-center space-y-1">
            <p className="flex items-center justify-center">
              <span className="inline-block w-2 h-2 bg-green-500 rounded-full mr-2"></span>
              Secured with enterprise-grade encryption
            </p>
            <p className="flex items-center justify-center gap-2">
              <Lock className="h-3 w-3" />
              <span>HttpOnly cookies + CSRF protection</span>
            </p>
          </div>
        </div>
      </div>

      {/* Legal Footer */}
      <div className="fixed bottom-0 left-0 right-0 bg-white/80 backdrop-blur-sm border-t border-gray-200 py-3">
        <div className="max-w-7xl mx-auto px-4 text-center">
          <div className="flex flex-wrap justify-center gap-4 text-xs text-gray-600">
            <a href="/legal/terms" target="_blank" rel="noopener noreferrer" className="hover:text-blue-600 underline">
              Terms of Service
            </a>
            <span className="text-gray-400">•</span>
            <a href="/legal/privacy" target="_blank" rel="noopener noreferrer" className="hover:text-blue-600 underline">
              Privacy Policy
            </a>
            <span className="text-gray-400">•</span>
            <a href="/legal/cookies" target="_blank" rel="noopener noreferrer" className="hover:text-blue-600 underline">
              Cookie Policy
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
