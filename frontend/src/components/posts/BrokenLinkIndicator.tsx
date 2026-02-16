/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

import { useState, useRef, useEffect } from 'react';
import { AlertTriangle } from 'lucide-react';

interface BrokenLinkIndicatorProps {
  url: string;
  error?: string | null;
  statusCode?: number | null;
  id: string;
}

/**
 * Accessible inline indicator for broken links in rendered content.
 *
 * Displays a warning icon with tooltip showing error details.
 * Uses both hover and focus states for tooltip visibility.
 * Provides accessible error description via aria-describedby.
 */
export function BrokenLinkIndicator({ url, error, statusCode, id }: BrokenLinkIndicatorProps) {
  const [showTooltip, setShowTooltip] = useState(false);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);

  // Close tooltip on escape or click outside
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && showTooltip) {
        setShowTooltip(false);
        buttonRef.current?.focus();
      }
    };

    const handleClickOutside = (e: MouseEvent) => {
      if (
        showTooltip &&
        tooltipRef.current &&
        !tooltipRef.current.contains(e.target as Node) &&
        buttonRef.current &&
        !buttonRef.current.contains(e.target as Node)
      ) {
        setShowTooltip(false);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('mousedown', handleClickOutside);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [showTooltip]);

  const errorMessage = error || (statusCode ? `HTTP ${statusCode}` : 'Link validation failed');

  return (
    <span className="relative inline-flex items-center ml-1">
      {/* Screen reader only error description */}
      <span id={id} className="sr-only">
        Broken link: {errorMessage}
      </span>

      {/* Warning icon button */}
      <button
        ref={buttonRef}
        type="button"
        className="inline-flex items-center justify-center w-4 h-4 text-red-500 hover:text-red-600 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-1 rounded-sm"
        onClick={() => setShowTooltip(!showTooltip)}
        onMouseEnter={() => setShowTooltip(true)}
        onMouseLeave={() => setShowTooltip(false)}
        onFocus={() => setShowTooltip(true)}
        onBlur={() => setShowTooltip(false)}
        aria-label={`Broken link warning: ${errorMessage}`}
        aria-expanded={showTooltip}
        aria-haspopup="true"
      >
        <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" />
      </button>

      {/* Tooltip */}
      {showTooltip && (
        <div
          ref={tooltipRef}
          role="tooltip"
          className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 z-50 min-w-[200px] max-w-[300px]"
        >
          <div className="bg-neutral-900 dark:bg-neutral-800 text-white text-xs rounded-lg shadow-lg p-3 border border-neutral-700">
            <div className="flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400 flex-shrink-0 mt-0.5" aria-hidden="true" />
              <div className="space-y-1">
                <p className="font-medium text-red-300">Broken Link</p>
                <p className="text-neutral-300 break-all">{url}</p>
                <p className="text-red-400">{errorMessage}</p>
              </div>
            </div>
          </div>
          {/* Tooltip arrow */}
          <div className="absolute left-1/2 -translate-x-1/2 -bottom-1.5">
            <div className="w-3 h-3 bg-neutral-900 dark:bg-neutral-800 rotate-45 border-r border-b border-neutral-700" />
          </div>
        </div>
      )}
    </span>
  );
}

export default BrokenLinkIndicator;
