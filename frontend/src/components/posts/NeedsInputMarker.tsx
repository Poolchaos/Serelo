/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * NeedsInputMarker Component
 *
 * Displays inline markers when AI detects insufficient source data.
 * Shows section location, reason, and resolve action.
 */

import { AlertCircle, CheckCircle, X } from 'lucide-react';
import { NeedsInputMarker as MarkerType } from '../../services/postService';

interface NeedsInputMarkerProps {
  marker: MarkerType;
  markerIndex: number;
  onResolve?: (markerIndex: number) => void;
  showResolveButton?: boolean;
}

export function NeedsInputMarker({
  marker,
  markerIndex,
  onResolve,
  showResolveButton = true,
}: NeedsInputMarkerProps) {
  const handleResolve = () => {
    if (onResolve) {
      onResolve(markerIndex);
    }
  };

  if (marker.resolved) {
    return (
      <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-green-50 border border-green-200 rounded-md text-sm">
        <CheckCircle className="w-4 h-4 text-green-600 flex-shrink-0" />
        <span className="text-green-700">
          Resolved: {marker.reason}
        </span>
      </div>
    );
  }

  return (
    <div className="inline-flex items-center gap-2 px-3 py-2 bg-yellow-50 border border-yellow-300 rounded-md text-sm">
      <AlertCircle className="w-4 h-4 text-yellow-600 flex-shrink-0" />
      <div className="flex-1 min-w-0">
        <div className="text-yellow-800 font-medium">
          {marker.section ? `In "${marker.section}"` : 'Needs Input'}
        </div>
        <div className="text-yellow-700 text-xs mt-0.5">
          {marker.reason}
        </div>
      </div>
      {showResolveButton && onResolve && (
        <button
          onClick={handleResolve}
          className="flex-shrink-0 p-1 hover:bg-yellow-100 rounded transition-colors"
          title="Mark as resolved"
          aria-label="Mark as resolved"
        >
          <X className="w-4 h-4 text-yellow-600" />
        </button>
      )}
    </div>
  );
}
