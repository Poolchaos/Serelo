/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { authService } from '../services/authService';
import { useAuth } from '../hooks/useAuth';
import { OAuthButtonGroup, OAuthDivider } from '../components/OAuthButton';
import { OAuthProvider } from '../services/oauthService';
import { recaptchaService } from '../services/recaptchaService';
import { AuthLayout, AuthFormField, PasswordStrengthMeter } from '../components/auth';
import toast from 'react-hot-toast';

export function RegisterPage() {
  // === STATE ===
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOAuthLoading] = useState(false);
  const [error, setError] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);

  // Validation states
  const [emailError, setEmailError] = useState('');
  const [firstNameError, setFirstNameError] = useState('');
  const [lastNameError, setLastNameError] = useState('');
  const [confirmPasswordError, setConfirmPasswordError] = useState('');

  // === HOOKS ===
  const navigate = useNavigate();
  const { loginWithOAuth } = useAuth();

  // === VALIDATION HELPERS ===
  const validateEmail = (value: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(value);
  };

  const validateName = (value: string): boolean => {
    return value.trim().length >= 2 && value.trim().length <= 50;
  };

  // === EFFECTS ===
  useEffect(() => {
    document.title = 'Register - Serelo';

    // Preload reCAPTCHA v3
    if (recaptchaService.isConfigured()) {
      recaptchaService.loadRecaptcha().catch(err => {
        console.error('[Register] Failed to load reCAPTCHA:', err);
      });
    }
  }, []);

  // Validate confirm password match
  useEffect(() => {
    if (confirmPassword && password !== confirmPassword) {
      setConfirmPasswordError('Passwords do not match');
    } else {
      setConfirmPasswordError('');
    }
  }, [password, confirmPassword]);

  // === HANDLERS ===
  const handleEmailBlur = () => {
    if (email && !validateEmail(email)) {
      setEmailError('Please enter a valid email address');
    } else {
      setEmailError('');
    }
  };

  const handleFirstNameBlur = () => {
    if (firstName && !validateName(firstName)) {
      setFirstNameError('First name must be between 2 and 50 characters');
    } else {
      setFirstNameError('');
    }
  };

  const handleLastNameBlur = () => {
    if (lastName && !validateName(lastName)) {
      setLastNameError('Last name must be between 2 and 50 characters');
    } else {
      setLastNameError('');
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    // Validate all fields
    let hasError = false;

    if (!validateName(firstName)) {
      setFirstNameError('First name must be between 2 and 50 characters');
      hasError = true;
    }

    if (!validateName(lastName)) {
      setLastNameError('Last name must be between 2 and 50 characters');
      hasError = true;
    }

    if (!validateEmail(email)) {
      setEmailError('Please enter a valid email address');
      hasError = true;
    }

    if (password !== confirmPassword) {
      setConfirmPasswordError('Passwords do not match');
      hasError = true;
    }

    if (!acceptedTerms) {
      setError('You must accept the Terms of Service and Privacy Policy to register');
      hasError = true;
    }

    if (password.length < 12) {
      setError('Password must be at least 12 characters long');
      hasError = true;
    }

    if (email && password.toLowerCase().includes(email.split('@')[0].toLowerCase())) {
      setError('Password cannot contain parts of your email address');
      hasError = true;
    }

    if (hasError) return;

    setLoading(true);

    try {
      // Get reCAPTCHA token
      const captchaToken = await recaptchaService.getRegisterToken();

      await authService.register({
        email,
        password,
        first_name: firstName,
        last_name: lastName,
        captcha_token: captchaToken
      });

      toast.success('Registration successful! Please check your email to verify your account before logging in.', {
        duration: 6000,
      });
      navigate('/login');
    } catch (err) {
      // Extract error message
      let errorMessage = 'Registration failed. Please try again.';

      if (err instanceof Error) {
        errorMessage = err.message;
      } else if (typeof err === 'string') {
        errorMessage = err;
      } else if (typeof err === 'object' && err !== null) {
        const errObj = err as Record<string, unknown>;
        const response = errObj.response as Record<string, unknown> | undefined;
        const responseData = response?.data as Record<string, unknown> | undefined;

        if (responseData?.detail) {
          errorMessage = typeof responseData.detail === 'string'
            ? responseData.detail
            : JSON.stringify(responseData.detail);
        } else if (responseData?.message) {
          errorMessage = typeof responseData.message === 'string'
            ? responseData.message
            : JSON.stringify(responseData.message);
        } else if (errObj.message) {
          errorMessage = typeof errObj.message === 'string'
            ? errObj.message
            : JSON.stringify(errObj.message);
        }
      }

      setError(typeof errorMessage === 'string' ? errorMessage : JSON.stringify(errorMessage));
      console.error('[Register] Error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleOAuthSignup = (provider: OAuthProvider) => {
    setError('');
    setOAuthLoading(true);
    loginWithOAuth(provider);
  };

  // === RENDER ===
  return (
    <AuthLayout
      maxWidth="lg"
      showSocialProof
      title="Create Your Account"
      subtitle="Start creating amazing content today"
    >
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

      {/* Registration Form */}
      <form onSubmit={handleSubmit} className="space-y-5 mt-6" data-testid="register-form">
        {/* Name fields - side by side */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <AuthFormField
            id="firstName"
            label="First Name"
            type="text"
            value={firstName}
            onChange={(e) => setFirstName(e.target.value)}
            onBlur={handleFirstNameBlur}
            error={firstNameError}
            placeholder="John"
            required
            disabled={loading}
            autoComplete="given-name"
            name="firstName"
          />

          <AuthFormField
            id="lastName"
            label="Last Name"
            type="text"
            value={lastName}
            onChange={(e) => setLastName(e.target.value)}
            onBlur={handleLastNameBlur}
            error={lastNameError}
            placeholder="Doe"
            required
            disabled={loading}
            autoComplete="family-name"
            name="lastName"
          />
        </div>

        {/* Email */}
        <AuthFormField
          id="email"
          label="Email Address"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onBlur={handleEmailBlur}
          error={emailError}
          placeholder="you@example.com"
          required
          disabled={loading}
          autoComplete="email"
          name="email"
        />

        {/* Password with strength meter */}
        <div className="space-y-2">
          <AuthFormField
            id="password"
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Create a strong password"
            required
            disabled={loading}
            autoComplete="new-password"
            helperText="Minimum 12 characters"
            name="password"
          />
          <PasswordStrengthMeter
            password={password}
            email={email}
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
          placeholder="Confirm your password"
          required
          disabled={loading}
          autoComplete="new-password"
          name="confirmPassword"
        />

        {/* Terms of Service checkbox */}
        <div className="flex items-start gap-3">
          <input
            id="accept-terms"
            type="checkbox"
            checked={acceptedTerms}
            onChange={(e) => setAcceptedTerms(e.target.checked)}
            className="mt-1 min-w-[20px] min-h-[20px] text-brand-artemis focus:ring-brand-artemis border-gray-300 rounded cursor-pointer disabled:cursor-not-allowed"
            required
            disabled={loading}
            aria-describedby="terms-description"
          />
          <label htmlFor="accept-terms" className="text-sm text-gray-700 cursor-pointer select-none">
            <span id="terms-description">
              I agree to the{' '}
              <a
                href="/legal/terms"
                target="_blank"
                rel="noopener noreferrer"
                className="text-brand-artemis hover:text-brand-artemis-dark underline font-medium min-h-[44px] inline-flex items-center py-2"
                onClick={(e) => e.stopPropagation()}
              >
                Terms of Service
              </a>
              {' '}and{' '}
              <a
                href="/legal/privacy"
                target="_blank"
                rel="noopener noreferrer"
                className="text-brand-artemis hover:text-brand-artemis-dark underline font-medium min-h-[44px] inline-flex items-center py-2"
                onClick={(e) => e.stopPropagation()}
              >
                Privacy Policy
              </a>
            </span>
          </label>
        </div>

        {/* Error message */}
        {error && (
          <div
            id="register-error"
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
                <h3 className="text-sm font-semibold text-red-800">Registration Error</h3>
                <p className="mt-1 text-sm text-red-700">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Submit button */}
        <button
          type="submit"
          disabled={loading || !acceptedTerms}
          className="btn btn-primary w-full text-base font-semibold bg-brand-artemis hover:bg-brand-artemis-dark focus:ring-brand-artemis"
        >
          {loading ? (
            <div className="flex items-center justify-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              Creating Account...
            </div>
          ) : (
            'Create Account'
          )}
        </button>
      </form>

      {/* Login link */}
      <p className="mt-6 text-center text-sm text-gray-600">
        Already have an account?{' '}
        <Link
          to="/login"
          className="font-semibold text-brand-artemis hover:text-brand-artemis-dark transition-colors min-h-[44px] inline-flex items-center py-3 px-2"
          aria-label="Login to your account"
        >
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
