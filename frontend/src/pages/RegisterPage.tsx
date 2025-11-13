/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Loader2, Mail, Lock, User } from 'lucide-react';
import { authService } from '../services/authService';
import { useAuth } from '../hooks/useAuth';
import { OAuthButtonGroup, OAuthDivider } from '../components/OAuthButton';
import { OAuthProvider } from '../services/oauthService';
import { recaptchaService } from '../services/recaptchaService';
import { AuthLayout, PasswordStrengthMeter } from '../components/auth';
import { FormField, Banner } from '../components/common';
import { AccessibleButton } from '../components/AccessibleButton';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'RegisterPage' });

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
        log.error('Failed to load reCAPTCHA', { error: err });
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
        captcha_token: captchaToken,
        accepted_terms: acceptedTerms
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
      log.error('Registration error', { error: err });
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
          <FormField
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
            icon={<User className="w-5 h-5" />}
          />

          <FormField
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
            icon={<User className="w-5 h-5" />}
          />
        </div>

        {/* Email */}
        <FormField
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
          icon={<Mail className="w-5 h-5" />}
        />

        {/* Password with strength meter */}
        <div className="space-y-2">
          <FormField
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
            icon={<Lock className="w-5 h-5" />}
          />
          <PasswordStrengthMeter
            password={password}
            email={email}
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
          placeholder="Confirm your password"
          required
          disabled={loading}
          autoComplete="new-password"
          name="confirmPassword"
          icon={<Lock className="w-5 h-5" />}
        />

        {/* Terms of Service checkbox */}
        <div className="flex items-start gap-3">
          <input
            id="accept-terms"
            type="checkbox"
            checked={acceptedTerms}
            onChange={(e) => setAcceptedTerms(e.target.checked)}
            className="mt-1 min-w-[20px] min-h-[20px] text-primary-600 focus:ring-primary-500 border-gray-300 rounded cursor-pointer disabled:cursor-not-allowed"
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
                className="text-primary-600 hover:text-primary-700 underline font-medium min-h-[44px] inline-flex items-center py-2"
                onClick={(e) => e.stopPropagation()}
              >
                Terms of Service
              </a>
              {' '}and{' '}
              <a
                href="/legal/privacy"
                target="_blank"
                rel="noopener noreferrer"
                className="text-primary-600 hover:text-primary-700 underline font-medium min-h-[44px] inline-flex items-center py-2"
                onClick={(e) => e.stopPropagation()}
              >
                Privacy Policy
              </a>
            </span>
          </label>
        </div>

        {/* Error message */}
        {error && (
          <Banner
            variant="error"
            title="Registration Error"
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
          disabled={loading || !acceptedTerms}
          className="w-full"
        >
          {loading ? (
            <div className="flex items-center justify-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              Creating Account...
            </div>
          ) : (
            'Create Account'
          )}
        </AccessibleButton>
      </form>

      {/* Login link */}
      <p className="mt-6 text-center text-sm text-gray-600">
        Already have an account?{' '}
        <Link
          to="/login"
          className="font-semibold text-primary-600 hover:text-primary-700 transition-colors min-h-[44px] inline-flex items-center py-3 px-2"
          aria-label="Login to your account"
        >
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
