/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * NeedsInputList Component
 *
 * Displays a list of [NEEDS_INPUT] markers grouped by section.
 * Shows all markers with their locations and reasons.
 */

import { NeedsInputMarker } from './NeedsInputMarker';
import { NeedsInputMarker as MarkerType } from '../../services/postService';

interface NeedsInputListProps {
  markers: MarkerType[];
  onResolve?: (markerIndex: number) => void;
}

export function NeedsInputList({
  markers,
  onResolve,
}: NeedsInputListProps) {
  if (markers.length === 0) {
    return null;
  }

  // Group markers by section
  const markersBySection = markers.reduce((acc, marker, index) => {
    const section = marker.section || 'General';
    if (!acc[section]) {
      acc[section] = [];
    }
    acc[section].push({ marker, index });
    return acc;
  }, {} as Record<string, Array<{ marker: MarkerType; index: number }>>);

  return (
    <div className="bg-white shadow-sm rounded-lg border border-gray-200 p-6">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">
        Content Review Items ({markers.length})
      </h2>

      <div className="space-y-6">
        {Object.entries(markersBySection).map(([section, sectionMarkers]) => (
          <div key={section}>
            <h3 className="text-sm font-medium text-gray-700 mb-3">
              {section}
            </h3>
            <div className="space-y-2 pl-4 border-l-2 border-gray-200">
              {sectionMarkers.map(({ marker, index }) => (
                <div key={index} className="pb-2">
                  <NeedsInputMarker
                    marker={marker}
                    markerIndex={index}
                    onResolve={onResolve}
                    showResolveButton={true}
                  />
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
