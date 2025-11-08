/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * NeedsInputBanner Component
 *
 * Warning banner displayed at top of post when [NEEDS_INPUT] markers are detected.
 * Shows count of unresolved markers and provides context about source-grounded generation.
 */

import { AlertTriangle, Info } from 'lucide-react';
import { NeedsInputMarker } from '../../services/postService';

interface NeedsInputBannerProps {
  markers: NeedsInputMarker[];
  postStatus: string;
  sourceTokensUsed?: number;
  sourceTruncated?: boolean;
}

export function NeedsInputBanner({
  markers,
  postStatus,
  sourceTokensUsed,
  sourceTruncated,
}: NeedsInputBannerProps) {
  // Only show if there are unresolved markers
  const unresolvedMarkers = markers.filter(m => !m.resolved);

  if (unresolvedMarkers.length === 0) {
    return null;
  }

  const unresolvedCount = unresolvedMarkers.length;
  const totalCount = markers.length;
  const resolvedCount = totalCount - unresolvedCount;

  return (
    <div className="mb-6 border-l-4 border-yellow-500 bg-yellow-50 p-4 rounded-r-lg">
      <div className="flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-semibold text-yellow-900">
            Needs Input: {unresolvedCount} {unresolvedCount === 1 ? 'area' : 'areas'} require additional information
          </h3>
          <p className="text-sm text-yellow-800 mt-1">
            The AI detected insufficient source data in {unresolvedCount === 1 ? 'this section' : 'these sections'}.
            Review the highlighted markers below and add relevant information to your sources,
            or mark as resolved if the content is acceptable.
          </p>

          {resolvedCount > 0 && (
            <p className="text-xs text-yellow-700 mt-2">
              {resolvedCount} {resolvedCount === 1 ? 'marker' : 'markers'} already resolved
            </p>
          )}

          {/* Source Context Info */}
          {(sourceTokensUsed !== undefined || sourceTruncated !== undefined) && (
            <div className="flex items-center gap-2 mt-3 text-xs text-yellow-700">
              <Info className="w-4 h-4 flex-shrink-0" />
              <span>
                {sourceTokensUsed !== undefined && `Used ${sourceTokensUsed} tokens from sources`}
                {sourceTruncated && ' (truncated to fit context limit)'}
              </span>
            </div>
          )}

          {/* Status Badge */}
          {postStatus === 'review' && (
            <div className="inline-flex items-center gap-1 px-2 py-1 mt-3 bg-yellow-100 border border-yellow-300 rounded text-xs font-medium text-yellow-800">
              <AlertTriangle className="w-3 h-3" />
              Post in Review Status
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
