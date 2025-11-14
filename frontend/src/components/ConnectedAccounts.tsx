/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Connected Accounts Component
 * Manages OAuth provider connections (Google, GitHub)
 * Allows users to link/unlink social accounts from their profile
 */

import { useState } from 'react';
import { CheckCircle, XCircle, Loader2, AlertCircle } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { oauthService, OAuthProvider } from '../services/oauthService';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';
import { ConfirmationModal } from './ConfirmationModal';

const log = logger.child({ component: 'ConnectedAccounts' });

interface ConnectedAccountsProps {
  className?: string;
}

const PROVIDER_CONFIG: Record<
  OAuthProvider,
  {
    name: string;
    icon: string;
    color: string;
    bgColor: string;
    description: string;
  }
> = {
  google: {
    name: 'Google',
    icon: 'M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z',
    color: 'text-red-600',
    bgColor: 'bg-red-50',
    description: 'Sign in with your Google account',
  },
  github: {
    name: 'GitHub',
    icon: 'M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z',
    color: 'text-gray-900',
    bgColor: 'bg-gray-50',
    description: 'Sign in with your GitHub account',
  },
};

export function ConnectedAccounts({ className = '' }: ConnectedAccountsProps) {
  const { user, refetchUser } = useAuth();
  const [loadingProviders, setLoadingProviders] = useState<Set<OAuthProvider>>(new Set());
  const [showDisconnectConfirm, setShowDisconnectConfirm] = useState(false);
  const [providerToDisconnect, setProviderToDisconnect] = useState<OAuthProvider | null>(null);

  const isProviderLinked = (provider: OAuthProvider): boolean => {
    return oauthService.isProviderLinked(provider, user?.social_connections);
  };

  const getProviderEmail = (provider: OAuthProvider): string | undefined => {
    return user?.social_connections?.find((conn) => conn.provider === provider)?.email;
  };

  const handleConnect = async (provider: OAuthProvider) => {
    setLoadingProviders((prev) => new Set(prev).add(provider));

    try {
      await oauthService.linkAccount(provider);
      toast.success(`${PROVIDER_CONFIG[provider].name} account connected successfully!`);
      await refetchUser(); // Refresh user data to show new connection
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : `Failed to connect ${PROVIDER_CONFIG[provider].name} account`;
      toast.error(errorMessage);
      log.error('Failed to connect OAuth account', { provider, error });
    } finally {
      setLoadingProviders((prev) => {
        const next = new Set(prev);
        next.delete(provider);
        return next;
      });
    }
  };

  const handleDisconnect = async (provider: OAuthProvider) => {
    // Check if user has a password or other OAuth providers
    const hasPassword = user?.social_connections?.length === 1; // If only one connection and no password

    if (hasPassword && user.social_connections?.length === 1) {
      toast.error(
        'Cannot disconnect your only sign-in method. Please set a password first or connect another account.'
      );
      return;
    }

    // Store provider and show confirmation
    setProviderToDisconnect(provider);
    setShowDisconnectConfirm(true);
  };

  const handleConfirmedDisconnect = async () => {
    if (!providerToDisconnect) return;

    setShowDisconnectConfirm(false);
    setLoadingProviders((prev) => new Set(prev).add(providerToDisconnect));

    try {
      await oauthService.unlinkAccount(providerToDisconnect);
      toast.success(`${PROVIDER_CONFIG[providerToDisconnect].name} account disconnected`);
      await refetchUser(); // Refresh user data to update connections
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : `Failed to disconnect ${PROVIDER_CONFIG[providerToDisconnect].name} account`;
      toast.error(errorMessage);
      log.error('Failed to disconnect OAuth account', { provider: providerToDisconnect, error });
    } finally {
      setLoadingProviders((prev) => {
        const next = new Set(prev);
        next.delete(providerToDisconnect);
        return next;
      });
      setProviderToDisconnect(null);
    }
  };

  const providers: OAuthProvider[] = ['google', 'github'];

  return (
    <div className={className}>
      <div className="mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-2">Connected Accounts</h3>
        <p className="text-sm text-gray-600">
          Link your social accounts for quick sign-in. You can use any connected account to access
          Serelo.
        </p>
      </div>

      <div className="space-y-4">
        {providers.map((provider) => {
          const config = PROVIDER_CONFIG[provider];
          const isLinked = isProviderLinked(provider);
          const isLoading = loadingProviders.has(provider);
          const providerEmail = getProviderEmail(provider);

          return (
            <div
              key={provider}
              className={`
                border-2 rounded-lg p-4 transition-all duration-200
                ${isLinked ? 'border-green-200 bg-green-50' : 'border-gray-200 bg-white'}
              `}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-4">
                  {/* Provider Icon */}
                  <div className={`p-3 rounded-lg ${config.bgColor}`}>
                    <svg
                      className={`w-6 h-6 ${config.color}`}
                      viewBox="0 0 24 24"
                      fill="currentColor"
                      aria-hidden="true"
                    >
                      <path d={config.icon} />
                    </svg>
                  </div>

                  {/* Provider Info */}
                  <div className="flex-1">
                    <h4 className="font-semibold text-gray-900 mb-1">{config.name}</h4>
                    <p className="text-sm text-gray-600 mb-2">{config.description}</p>

                    {/* Connection Status */}
                    {isLinked ? (
                      <div className="flex items-center gap-2 text-sm text-green-700">
                        <CheckCircle className="w-4 h-4" />
                        <span className="font-medium">Connected</span>
                        {providerEmail && (
                          <span className="text-gray-600">• {providerEmail}</span>
                        )}
                      </div>
                    ) : (
                      <div className="flex items-center gap-2 text-sm text-gray-500">
                        <XCircle className="w-4 h-4" />
                        <span>Not connected</span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Action Button */}
                <div>
                  {isLinked ? (
                    <button
                      onClick={() => handleDisconnect(provider)}
                      disabled={isLoading}
                      className="px-4 py-2 text-sm font-medium text-red-600 border-2 border-red-200 rounded-lg hover:bg-red-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed min-h-[40px] min-w-[100px]"
                      aria-label={`Disconnect ${config.name}`}
                    >
                      {isLoading ? (
                        <Loader2 className="w-4 h-4 animate-spin mx-auto" />
                      ) : (
                        'Disconnect'
                      )}
                    </button>
                  ) : (
                    <button
                      onClick={() => handleConnect(provider)}
                      disabled={isLoading}
                      className="px-4 py-2 text-sm font-medium text-blue-600 border-2 border-blue-200 rounded-lg hover:bg-blue-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed min-h-[40px] min-w-[100px]"
                      aria-label={`Connect ${config.name}`}
                    >
                      {isLoading ? (
                        <Loader2 className="w-4 h-4 animate-spin mx-auto" />
                      ) : (
                        'Connect'
                      )}
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Security Notice */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <div className="flex gap-3">
          <AlertCircle className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-blue-900">
            <p className="font-medium mb-1">Security Tip</p>
            <p className="text-blue-700">
              Connecting multiple accounts provides backup access options. You'll still need to
              verify your identity through your OAuth provider when signing in.
            </p>
          </div>
        </div>
      </div>

      {/* Disconnect Confirmation Modal */}
      <ConfirmationModal
        isOpen={showDisconnectConfirm}
        onClose={() => {
          setShowDisconnectConfirm(false);
          setProviderToDisconnect(null);
        }}
        onConfirm={handleConfirmedDisconnect}
        title="Disconnect Account?"
        message={
          providerToDisconnect
            ? `Are you sure you want to disconnect your ${PROVIDER_CONFIG[providerToDisconnect].name} account?`
            : ''
        }
        variant="warning"
        confirmLabel="Disconnect"
        cancelLabel="Cancel"
      />
    </div>
  );
}
