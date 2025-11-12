/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Destination Chooser Modal
 *
 * Allows users to select ONE specific destination to connect from the available
 * LinkedIn/Facebook entities (personal profile, company pages, etc.)
 *
 * Implements the principle: "One Connection Action = One Billable Destination"
 */

import { useState } from 'react';
import { X, User, Building2, CheckCircle } from 'lucide-react';
import { Skeleton } from '../common/Skeleton';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'DestinationChooserModal' });

export interface AvailableDestination {
  id: string;
  name: string;
  type: 'profile' | 'page' | 'group';
  profileImageUrl?: string;
  platform: 'linkedin' | 'facebook';
}

interface DestinationChooserModalProps {
  isOpen: boolean;
  onClose: () => void;
  platform: 'linkedin' | 'facebook';
  destinations: AvailableDestination[];
  onSelect: (destinationId: string) => Promise<void>;
  loading?: boolean;
}

export function DestinationChooserModal({
  isOpen,
  onClose,
  platform,
  destinations,
  onSelect,
  loading = false,
}: DestinationChooserModalProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);

  if (!isOpen) return null;

  const handleConfirm = async () => {
    if (!selectedId) return;

    try {
      setConnecting(true);
      await onSelect(selectedId);
      onClose();
    } catch (error) {
      log.error('Error connecting destination', { error, selectedId });
    } finally {
      setConnecting(false);
    }
  };

  const getIcon = (type: string) => {
    switch (type) {
      case 'profile':
        return <User className="w-5 h-5 text-blue-600" />;
      case 'page':
        return <Building2 className="w-5 h-5 text-purple-600" />;
      default:
        return <User className="w-5 h-5 text-gray-600" />;
    }
  };

  const getTypeLabel = (type: string) => {
    switch (type) {
      case 'profile':
        return 'Personal Profile';
      case 'page':
        return 'Company Page';
      case 'group':
        return 'Group';
      default:
        return type;
    }
  };

  const platformName = platform === 'linkedin' ? 'LinkedIn' : 'Facebook';

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="p-6 border-b border-gray-200 flex justify-between items-center">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">
              Select ONE {platformName} Destination
            </h2>
            <p className="text-sm text-gray-600 mt-1">
              Choose the single account you want to connect to Serelo
            </p>
          </div>
          <button
            onClick={onClose}
            disabled={connecting}
            className="p-2 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100 disabled:opacity-50"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="space-y-4">
              {/* Info message skeleton */}
              <div className="space-y-2 mb-6">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
              </div>

              {/* Destination options skeleton */}
              {Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="border border-gray-200 rounded-lg p-4 flex items-center gap-3">
                  {/* Avatar */}
                  <Skeleton className="h-12 w-12 rounded-full flex-shrink-0" />

                  <div className="flex-1 space-y-2">
                    {/* Name */}
                    <Skeleton className="h-5 w-48" />
                    {/* Type */}
                    <Skeleton className="h-4 w-24" />
                  </div>

                  {/* Radio button */}
                  <Skeleton className="h-5 w-5 rounded-full flex-shrink-0" />
                </div>
              ))}
            </div>
          ) : destinations.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-gray-600">
                No {platformName} destinations found. Please ensure you have granted the necessary permissions.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              <p className="text-sm text-gray-700 mb-4">
                <strong>Important:</strong> Each destination counts as one connected account toward your plan limit.
                You can add more destinations later if your plan allows.
              </p>

              {destinations.map((destination) => (
                <label
                  key={destination.id}
                  className={`flex items-center gap-4 p-4 border-2 rounded-lg cursor-pointer transition-all ${
                    selectedId === destination.id
                      ? 'border-blue-600 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
                  }`}
                >
                  <input
                    type="radio"
                    name="destination"
                    value={destination.id}
                    checked={selectedId === destination.id}
                    onChange={() => setSelectedId(destination.id)}
                    className="w-5 h-5 text-blue-600 focus:ring-blue-500"
                  />

                  {destination.profileImageUrl && (
                    <img
                      src={destination.profileImageUrl}
                      alt={destination.name}
                      className="w-12 h-12 rounded-full object-cover"
                    />
                  )}

                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      {getIcon(destination.type)}
                      <span className="font-medium text-gray-900">
                        {destination.name}
                      </span>
                    </div>
                    <div className="text-sm text-gray-600 mt-1">
                      {getTypeLabel(destination.type)}
                    </div>
                  </div>

                  {selectedId === destination.id && (
                    <CheckCircle className="w-6 h-6 text-blue-600 flex-shrink-0" />
                  )}
                </label>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-6 border-t border-gray-200 flex justify-end gap-3">
          <button
            onClick={onClose}
            disabled={connecting}
            className="px-6 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={handleConfirm}
            disabled={!selectedId || connecting || loading}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {connecting ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                Connecting...
              </>
            ) : (
              'Add Destination'
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
