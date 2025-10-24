/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { authService } from '../services/authService';
import { useAuth } from '../hooks/useAuth';
import { OAuthButtonGroup, OAuthDivider } from '../components/OAuthButton';
import { OAuthProvider } from '../services/oauthService';
import { recaptchaService } from '../services/recaptchaService';
import toast from 'react-hot-toast';

export function RegisterPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOAuthLoading] = useState(false);
  const [error, setError] = useState('');
  const [passwordsMatch, setPasswordsMatch] = useState(true);
  const [acceptedTerms, setAcceptedTerms] = useState(false);

  // Validation states
  const [emailValid, setEmailValid] = useState(true);
  const [firstNameValid, setFirstNameValid] = useState(true);
  const [lastNameValid, setLastNameValid] = useState(true);

  const navigate = useNavigate();
  const { login, loginWithOAuth } = useAuth();

  // Validation helpers
  const validateEmail = (value: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(value);
  };

  const validateName = (value: string): boolean => {
    return value.trim().length >= 2 && value.trim().length <= 50;
  };

  const getPasswordStrength = () => {
    if (!password) return { score: 0, label: '', color: '' };

    let score = 0;
    const checks = {
      length: password.length >= 12,
      hasUpper: /[A-Z]/.test(password),
      hasLower: /[a-z]/.test(password),
      hasNumber: /\d/.test(password),
      hasSpecial: /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?]/.test(password),
      noEmail: !email || !password.toLowerCase().includes(email.split('@')[0].toLowerCase())
    };

    if (checks.length) score++;
    if (checks.hasUpper) score++;
    if (checks.hasLower) score++;
    if (checks.hasNumber) score++;
    if (checks.hasSpecial) score++;
    if (checks.noEmail) score++;

    if (score <= 2) return { score, label: 'Weak', color: 'text-red-600', checks };
    if (score <= 4) return { score, label: 'Medium', color: 'text-yellow-600', checks };
    return { score, label: 'Strong', color: 'text-green-600', checks };
  };

  const passwordStrength = getPasswordStrength();

  useEffect(() => {
    // Set page title
    document.title = 'Register - Serelo';

    // Preload reCAPTCHA v3
    if (recaptchaService.isConfigured()) {
      recaptchaService.loadRecaptcha().catch(err => {
        console.error('[Register] Failed to load reCAPTCHA:', err);
      });
    }
  }, []);

  useEffect(() => {
    // Check if passwords match
    if (confirmPassword) {
      setPasswordsMatch(password === confirmPassword);
    }
  }, [password, confirmPassword]);

  // Validate email on change
  useEffect(() => {
    if (email) {
      setEmailValid(validateEmail(email));
    } else {
      setEmailValid(true); // Don't show error when empty
    }
  }, [email]);

  // Validate names on change
  useEffect(() => {
    if (firstName) {
      setFirstNameValid(validateName(firstName));
    } else {
      setFirstNameValid(true);
    }
  }, [firstName]);

  useEffect(() => {
    if (lastName) {
      setLastNameValid(validateName(lastName));
    } else {
      setLastNameValid(true);
    }
  }, [lastName]);

  const handleSubmit = async (e: FormEvent) => {
    console.log('[RegisterPage] handleSubmit called');
    e.preventDefault();
    setError('');

    console.log('[RegisterPage] Form data:', { email, firstName, lastName, passwordLength: password.length });

    // Validate first name
    if (!validateName(firstName)) {
      setError('First name must be between 2 and 50 characters');
      setFirstNameValid(false);
      return;
    }

    // Validate last name
    if (!validateName(lastName)) {
      setError('Last name must be between 2 and 50 characters');
      setLastNameValid(false);
      return;
    }

    // Validate email format
    if (!validateEmail(email)) {
      setError('Please enter a valid email address');
      setEmailValid(false);
      return;
    }

    // Validate passwords match
    if (password !== confirmPassword) {
      console.log('[RegisterPage] Validation failed: passwords do not match');
      setError('Passwords do not match');
      return;
    }

    // Validate ToS acceptance
    if (!acceptedTerms) {
      console.log('[RegisterPage] Validation failed: terms not accepted');
      setError('You must accept the Terms of Service and Privacy Policy to register');
      return;
    }

    // Validate password strength (match backend requirements)
    if (password.length < 12) {
      console.log('[RegisterPage] Validation failed: password too short');
      setError('Password must be at least 12 characters long');
      return;
    }

    // Check if password contains email
    if (email && password.toLowerCase().includes(email.split('@')[0].toLowerCase())) {
      setError('Password cannot contain parts of your email address');
      return;
    }

    console.log('[RegisterPage] Validation passed, setting loading=true');
    setLoading(true);

    try {
      // Get reCAPTCHA token (invisible, no user interaction)
      console.log('[RegisterPage] Getting reCAPTCHA token...');
      const captchaToken = await recaptchaService.getRegisterToken();
      console.log('[RegisterPage] reCAPTCHA token received:', captchaToken ? 'token present' : 'empty token');

      console.log('[RegisterPage] Calling authService.register...');
      await authService.register({
        email,
        password,
        first_name: firstName,
        last_name: lastName,
        captcha_token: captchaToken
      });
      console.log('[RegisterPage] Registration successful');

      // After successful registration, login with email and password using AuthContext
      console.log('[RegisterPage] Logging in user...');
      await login(email, password);
      console.log('[RegisterPage] Login successful');

      toast.success('Welcome to Serelo! Your account has been created.');
      navigate('/dashboard');
    } catch (err) {
      // Properly extract error message from various error types
      console.error('[RegisterPage] Error caught:', err);
      console.error('[RegisterPage] Error stringified:', String(err));
      console.error('[RegisterPage] Error instanceof Error:', err instanceof Error);
      console.error('[RegisterPage] Error typeof:', typeof err);

      let errorMessage = 'Registration failed. Please try again.';

      if (err instanceof Error) {
        errorMessage = err.message;
        console.error('[RegisterPage] Using Error.message:', errorMessage);
      } else if (typeof err === 'string') {
        errorMessage = err;
        console.error('[RegisterPage] Using string error:', errorMessage);
      } else if (typeof err === 'object' && err !== null) {
        // Handle Axios errors and other object-based errors
        const errObj = err as Record<string, unknown>;
        const response = errObj.response as Record<string, unknown> | undefined;
        const responseData = response?.data as Record<string, unknown> | undefined;

        console.error('[RegisterPage] Checking object error. Keys:', Object.keys(errObj));
        console.error('[RegisterPage] errObj.message:', errObj.message);
        console.error('[RegisterPage] errObj.detail:', errObj.detail);
        console.error('[RegisterPage] response:', response);
        console.error('[RegisterPage] responseData:', responseData);

        if (responseData?.detail) {
          errorMessage = typeof responseData.detail === 'string'
            ? responseData.detail
            : (responseData.detail as Record<string, unknown>).message as string || JSON.stringify(responseData.detail);
        } else if (responseData?.message) {
          errorMessage = typeof responseData.message === 'string' ? responseData.message : JSON.stringify(responseData.message);
        } else if (errObj.message) {
          errorMessage = typeof errObj.message === 'string' ? errObj.message : JSON.stringify(errObj.message);
        } else if (errObj.detail) {
          errorMessage = typeof errObj.detail === 'string' ? errObj.detail : JSON.stringify(errObj.detail);
        } else {
          // Last resort - stringify the whole error object
          errorMessage = JSON.stringify(err);
        }
      }

      console.error('[RegisterPage] Final error message:', errorMessage);
      console.error('[RegisterPage] Final error message type:', typeof errorMessage);

      // Safety check: ensure we never set error to an object
      const safeErrorMessage = typeof errorMessage === 'string' ? errorMessage : JSON.stringify(errorMessage);
      setError(safeErrorMessage);
    } finally {
      console.log('[RegisterPage] Setting loading=false');
      setLoading(false);
    }
  };

  const handleOAuthSignup = (provider: OAuthProvider) => {
    setError('');
    setOAuthLoading(true);

    // This will redirect to OAuth provider immediately
    loginWithOAuth(provider);
    // Code after this won't execute due to redirect
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4 py-12 pb-20">
      <div className="card max-w-md w-full shadow-lg border-0">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Create Account</h1>
          <p className="text-gray-600">Get started with Serelo today</p>
        </div>

        {/* OAuth Buttons */}
        <div className="mb-6">
          <OAuthButtonGroup
            providers={['google', 'github']}
            onInitiate={handleOAuthSignup}
            disabled={loading || oauthLoading}
            variant="signup"
          />
        </div>

        <OAuthDivider />

        <form onSubmit={handleSubmit} className="space-y-4" data-testid="register-form">
                    <div>
            <label htmlFor="firstName" className="block text-sm font-medium text-gray-700 mb-1">
              First Name
            </label>
            <input
              id="firstName"
              name="firstName"
              type="text"
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
              className={`input ${!firstNameValid ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''}`}
              placeholder="Enter your first name"
              required
              minLength={2}
              maxLength={50}
              disabled={loading}
              aria-invalid={!firstNameValid}
            />
            {!firstNameValid && firstName && (
              <p className="mt-1 text-xs text-red-600">First name must be between 2 and 50 characters</p>
            )}
          </div>

          <div>
            <label htmlFor="lastName" className="block text-sm font-medium text-gray-700 mb-1">
              Last Name
            </label>
            <input
              id="lastName"
              name="lastName"
              type="text"
              value={lastName}
              onChange={(e) => setLastName(e.target.value)}
              className={`input ${!lastNameValid ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''}`}
              placeholder="Enter your last name"
              required
              minLength={2}
              maxLength={50}
              disabled={loading}
              aria-invalid={!lastNameValid}
            />
            {!lastNameValid && lastName && (
              <p className="mt-1 text-xs text-red-600">Last name must be between 2 and 50 characters</p>
            )}
          </div>

          <div>
            <label htmlFor="email" id="email-label" className="block text-sm font-medium text-gray-700 mb-1">
              Email
            </label>
            <input
              id="email"
              name="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={`input ${!emailValid ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''}`}
              placeholder="Enter your email"
              required
              disabled={loading}
              aria-labelledby="email-label"
              aria-invalid={!emailValid}
              aria-describedby="email-requirements"
            />
            {!emailValid && email && (
              <p id="email-requirements" className="mt-1 text-xs text-red-600">Please enter a valid email address</p>
            )}
          </div>

          <div>
            <label htmlFor="password" id="password-label" className="block text-sm font-medium text-gray-700 mb-1">
              Password {password && <span className={`text-xs ${passwordStrength.color}`}>({passwordStrength.label})</span>}
            </label>
            <input
              id="password"
              name="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input"
              placeholder="Create a strong password"
              required
              minLength={12}
              disabled={loading}
              aria-labelledby="password-label"
              aria-invalid={error || !passwordsMatch ? 'true' : 'false'}
              aria-describedby="password-requirements"
            />
            <div id="password-requirements" className="mt-2 text-xs">
              <p className="font-medium mb-1 text-gray-700">Password requirements:</p>
              <ul className="list-disc list-inside space-y-0.5">
                <li
                  className={
                    password.length === 0
                      ? 'text-gray-600'
                      : passwordStrength.checks?.length
                        ? 'text-green-600'
                        : 'text-red-600'
                  }
                >
                  At least 12 characters long
                </li>
                <li
                  className={
                    password.length === 0
                      ? 'text-gray-600'
                      : passwordStrength.checks?.noEmail
                        ? 'text-green-600'
                        : 'text-red-600'
                  }
                >
                  No parts of your email address
                </li>
                <li
                  className={
                    password.length === 0
                      ? 'text-gray-600'
                      : passwordStrength.checks?.hasUpper
                        ? 'text-green-600'
                        : 'text-orange-600'
                  }
                >
                  Contains uppercase letters (recommended)
                </li>
                <li
                  className={
                    password.length === 0
                      ? 'text-gray-600'
                      : passwordStrength.checks?.hasLower
                        ? 'text-green-600'
                        : 'text-orange-600'
                  }
                >
                  Contains lowercase letters (recommended)
                </li>
                <li
                  className={
                    password.length === 0
                      ? 'text-gray-600'
                      : passwordStrength.checks?.hasNumber
                        ? 'text-green-600'
                        : 'text-orange-600'
                  }
                >
                  Contains numbers (recommended)
                </li>
                <li
                  className={
                    password.length === 0
                      ? 'text-gray-600'
                      : passwordStrength.checks?.hasSpecial
                        ? 'text-green-600'
                        : 'text-orange-600'
                  }
                >
                  Contains special characters (recommended)
                </li>
              </ul>
            </div>
          </div>

          <div>
            <label htmlFor="confirmPassword" id="confirmPassword-label" className="block text-sm font-medium text-gray-700 mb-1">
              Confirm Password
            </label>
            <input
              id="confirmPassword"
              name="confirmPassword"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className={`input ${
                passwordsMatch ? '' : 'border-red-300 focus:ring-red-500 focus:border-red-500'
              }`}
              placeholder="Confirm your password"
              required
              disabled={loading}
              aria-labelledby="confirmPassword-label"
              aria-invalid={!passwordsMatch && confirmPassword ? 'true' : 'false'}
              aria-describedby={!passwordsMatch && confirmPassword ? 'password-mismatch-error' : error ? 'register-error' : undefined}
            />
            {!passwordsMatch && confirmPassword && (
              <p id="password-mismatch-error" className="mt-1 text-xs text-red-600" role="alert" aria-live="polite">
                Passwords do not match
              </p>
            )}
          </div>

          {error && (
            <div
              id="register-error"
              className="error alert-error bg-red-50 border border-red-200 rounded-md p-4"
              data-testid="error-message"
              role="alert"
              aria-live="assertive"
            >
              <div className="flex">
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">
                    Registration Error
                  </h3>
                  <div className="mt-1 text-sm text-red-700">
                    {typeof error === 'string' ? error : JSON.stringify(error)}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Terms of Service Acceptance */}
          <div className="flex items-start">
            <div className="flex items-center h-5">
              <input
                id="accept-terms"
                name="accept-terms"
                type="checkbox"
                checked={acceptedTerms}
                onChange={(e) => setAcceptedTerms(e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded cursor-pointer"
                required
                disabled={loading}
                aria-describedby="terms-description"
              />
            </div>
            <div className="ml-3 text-sm">
              <label htmlFor="accept-terms" className="font-medium text-gray-700 cursor-pointer">
                <span id="terms-description">
                  I agree to the{' '}
                  <a
                    href="/legal/terms"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:text-blue-700 underline"
                    onClick={(e) => e.stopPropagation()}
                  >
                    Terms of Service
                  </a>
                  {' '}and{' '}
                  <a
                    href="/legal/privacy"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:text-blue-700 underline"
                    onClick={(e) => e.stopPropagation()}
                  >
                    Privacy Policy
                  </a>
                </span>
              </label>
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary w-full"
            disabled={loading || !passwordsMatch}
          >
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-gray-600">
          Already have an account?{' '}
          <Link
            to="/login"
            className="link-touch text-blue-600 hover:text-blue-700 font-medium"
            aria-label="Login to your account"
          >
            Login
          </Link>
        </p>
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
