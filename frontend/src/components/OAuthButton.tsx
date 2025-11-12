/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * OAuth Provider Button Component
 * Reusable button for OAuth authentication with proper branding
 * Meets WCAG 2.1 AA accessibility standards
 */

import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import type { OAuthProvider } from '../services/oauthService';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'OAuthButton' });

interface OAuthButtonProps {
  provider: OAuthProvider;
  onInitiate: (provider: OAuthProvider) => void | Promise<void>;
  disabled?: boolean;
  variant?: 'login' | 'signup' | 'link';
  className?: string;
}

// Provider branding configuration
const PROVIDER_CONFIG: Record<
  OAuthProvider,
  {
    name: string;
    iconPath: string; // Path to SVG icon file
    iconClass: string; // CSS class for icon styling
    bgColor: string;
    hoverBgColor: string;
    textColor: string;
    borderColor: string;
  }
> = {
  google: {
    name: 'Google',
    iconPath: '/images/google-icon.svg',
    iconClass: '', // No filter needed - colored icon
    bgColor: 'bg-white',
    hoverBgColor: 'hover:bg-gray-50',
    textColor: 'text-gray-700',
    borderColor: 'border-gray-300',
  },
  github: {
    name: 'GitHub',
    iconPath: '/images/github-icon.svg',
    iconClass: 'brightness-0 invert', // Make black icon white
    bgColor: 'bg-gray-900',
    hoverBgColor: 'hover:bg-gray-800',
    textColor: 'text-white',
    borderColor: 'border-gray-900',
  },
};

export function OAuthButton({
  provider,
  onInitiate,
  disabled = false,
  variant = 'login',
  className = '',
}: OAuthButtonProps) {
  const [loading, setLoading] = useState(false);
  const config = PROVIDER_CONFIG[provider];

  const getButtonText = () => {
    const providerName = config.name;
    switch (variant) {
      case 'signup':
        return `Sign up with ${providerName}`;
      case 'link':
        return `Connect ${providerName}`;
      case 'login':
      default:
        return `Continue with ${providerName}`;
    }
  };

  const handleClick = async () => {
    if (loading || disabled) return;

    setLoading(true);
    try {
      await onInitiate(provider);
    } catch (error) {
      // Error handling is done in parent component
      log.error('OAuth initiation error', { provider, error });
    } finally {
      setLoading(false);
    }
  };

  const isDisabled = disabled || loading;

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={isDisabled}
      className={`
        w-full flex items-center justify-center gap-3 px-4 py-3 rounded-lg
        border-2 transition-all duration-200 font-medium text-base
        min-h-[48px] relative overflow-hidden
        ${config.bgColor} ${config.textColor} ${config.borderColor}
        ${!isDisabled && config.hoverBgColor}
        ${isDisabled ? 'opacity-50 cursor-not-allowed' : 'hover:shadow-md focus:ring-4 focus:ring-offset-2'}
        ${provider === 'google' ? 'focus:ring-blue-100' : 'focus:ring-gray-200'}
        ${className}
      `}
      aria-label={getButtonText()}
      aria-busy={loading}
    >
      {loading ? (
        <>
          <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
          <span>Connecting...</span>
        </>
      ) : (
        <>
          <img
            src={config.iconPath}
            alt={`${config.name} icon`}
            className={`w-5 h-5 flex-shrink-0 ${config.iconClass}`}
            aria-hidden="true"
          />
          <span className="flex-1 text-center">{getButtonText()}</span>
        </>
      )}
    </button>
  );
}

/**
 * OAuth Divider Component
 * Visual separator with "or" text between OAuth and email/password forms
 */
export function OAuthDivider() {
  return (
    <div className="relative my-6" role="separator" aria-label="or">
      <div className="absolute inset-0 flex items-center">
        <div className="w-full border-t border-gray-300"></div>
      </div>
      <div className="relative flex justify-center text-sm">
        <span className="px-4 bg-white text-gray-500 font-medium">
          Or continue with email
        </span>
      </div>
    </div>
  );
}

/**
 * OAuth Button Group Component
 * Displays multiple OAuth providers in a clean grid layout
 */
interface OAuthButtonGroupProps {
  providers: OAuthProvider[];
  onInitiate: (provider: OAuthProvider) => void | Promise<void>;
  disabled?: boolean;
  variant?: 'login' | 'signup' | 'link';
  className?: string;
}

export function OAuthButtonGroup({
  providers,
  onInitiate,
  disabled = false,
  variant = 'login',
  className = '',
}: OAuthButtonGroupProps) {
  return (
    <div
      className={`space-y-3 ${className}`}
      role="group"
      aria-label="Sign in with social accounts"
    >
      {providers.map((provider) => (
        <OAuthButton
          key={provider}
          provider={provider}
          onInitiate={onInitiate}
          disabled={disabled}
          variant={variant}
        />
      ))}
    </div>
  );
}
