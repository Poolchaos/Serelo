/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

import { useState, useEffect, useRef } from 'react';
import {
  Link2,
  CheckCircle,
  XCircle,
  RefreshCw,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  AlertTriangle,
} from 'lucide-react';
import { linkService, PostLinkHealth, LinkValidationResult } from '../../services/linkService';
import toast from 'react-hot-toast';

interface LinkHealthPanelProps {
  postId: string;
  onHealthChange?: (health: PostLinkHealth) => void;
}

/**
 * Accessible panel showing link validation status for a post.
 *
 * Features:
 * - Summary badge with valid/broken counts
 * - Expandable list of broken links
 * - "Validate Now" button
 * - ARIA live region for status updates
 * - Keyboard navigation
 */
export function LinkHealthPanel({ postId, onHealthChange }: LinkHealthPanelProps) {
  const [health, setHealth] = useState<PostLinkHealth | null>(null);
  const [loading, setLoading] = useState(false);
  const [validating, setValidating] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string>('');

  const panelRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  // Load cached health on mount
  useEffect(() => {
    loadCachedHealth();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [postId]);

  const loadCachedHealth = async () => {
    setLoading(true);
    try {
      const data = await linkService.getPostLinkHealth(postId);
      setHealth(data);
      onHealthChange?.(data);
    } catch  {
      // No cached health - that's okay
      setHealth(null);
    } finally {
      setLoading(false);
    }
  };

  const handleValidate = async (forceRecheck: boolean = false) => {
    setValidating(true);
    setStatusMessage(`Validating links${forceRecheck ? ' (full recheck)' : ''}...`);

    try {
      const data = await linkService.validatePostLinks(postId, forceRecheck);
      setHealth(data);
      onHealthChange?.(data);

      if (data.brokenLinks > 0) {
        setStatusMessage(`Validation complete. ${data.brokenLinks} broken link${data.brokenLinks > 1 ? 's' : ''} found.`);
        toast.error(`${data.brokenLinks} broken link${data.brokenLinks > 1 ? 's' : ''} found`);
        setExpanded(true);
      } else {
        setStatusMessage(`Validation complete. All ${data.validLinks} links are valid.`);
        toast.success('All links are valid');
      }
    } catch  {
      setStatusMessage('Link validation failed. Please try again.');
      toast.error('Failed to validate links');
    } finally {
      setValidating(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent, index: number) => {
    const items = listRef.current?.querySelectorAll('[role="listitem"]');
    if (!items) return;

    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        (items[Math.min(index + 1, items.length - 1)] as HTMLElement)?.focus();
        break;
      case 'ArrowUp':
        e.preventDefault();
        (items[Math.max(index - 1, 0)] as HTMLElement)?.focus();
        break;
      case 'Home':
        e.preventDefault();
        (items[0] as HTMLElement)?.focus();
        break;
      case 'End':
        e.preventDefault();
        (items[items.length - 1] as HTMLElement)?.focus();
        break;
    }
  };

  const toggleExpanded = () => {
    setExpanded(!expanded);
    // Focus first item when expanding
    if (!expanded && listRef.current) {
      setTimeout(() => {
        const firstItem = listRef.current?.querySelector('[role="listitem"]');
        (firstItem as HTMLElement)?.focus();
      }, 100);
    }
  };

  // Get health status indicator
  const getStatusIndicator = () => {
    if (!health || health.notValidatedYet) {
      return { icon: Link2, color: 'text-neutral-400', bg: 'bg-neutral-100 dark:bg-neutral-700' };
    }
    if (health.brokenLinks > 0) {
      return { icon: XCircle, color: 'text-red-600 dark:text-red-400', bg: 'bg-red-50 dark:bg-red-900/20' };
    }
    return { icon: CheckCircle, color: 'text-green-600 dark:text-green-400', bg: 'bg-green-50 dark:bg-green-900/20' };
  };

  const status = getStatusIndicator();
  const StatusIcon = status.icon;
  const brokenLinks = health?.validationResults?.filter(r => !r.valid) || [];

  if (loading) {
    return (
      <div
        className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700 p-4"
        role="region"
        aria-label="Link Health"
        aria-busy="true"
      >
        <div className="flex items-center gap-2 text-neutral-500 dark:text-neutral-400">
          <RefreshCw className="w-4 h-4 animate-spin" aria-hidden="true" />
          <span>Loading link health...</span>
        </div>
      </div>
    );
  }

  return (
    <div
      ref={panelRef}
      className={`bg-white dark:bg-neutral-800 shadow-sm rounded-lg border ${
        health?.brokenLinks ? 'border-red-300 dark:border-red-700' : 'border-neutral-200 dark:border-neutral-700'
      } overflow-hidden`}
      role="region"
      aria-label="Link Health"
    >
      {/* Status announcements for screen readers */}
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className="sr-only"
      >
        {statusMessage}
      </div>

      {/* Header */}
      <div className="p-4">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Link2 className="w-5 h-5 text-neutral-600 dark:text-neutral-400" aria-hidden="true" />
            <h3 className="font-semibold text-neutral-900 dark:text-white">Link Health</h3>
          </div>
          <button
            onClick={() => handleValidate(false)}
            disabled={validating}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-primary-600 dark:text-primary-400 hover:bg-primary-50 dark:hover:bg-primary-900/20 rounded-md transition-colors disabled:opacity-50"
            aria-label={validating ? 'Validating links' : 'Validate links'}
          >
            <RefreshCw className={`w-4 h-4 ${validating ? 'animate-spin' : ''}`} aria-hidden="true" />
            {validating ? 'Validating...' : 'Validate'}
          </button>
        </div>

        {/* Summary Badge */}
        <div className={`flex items-center gap-3 p-3 rounded-lg ${status.bg}`}>
          <StatusIcon className={`w-5 h-5 ${status.color}`} aria-hidden="true" />

          {!health || health.notValidatedYet ? (
            <span className="text-sm text-neutral-600 dark:text-neutral-400">
              Links not validated yet
            </span>
          ) : (
            <div className="flex-1 flex items-center justify-between">
              <div className="flex items-center gap-4">
                <span className="text-sm">
                  <span className="font-medium text-green-700 dark:text-green-400">{health.validLinks}</span>
                  <span className="text-neutral-600 dark:text-neutral-400"> valid</span>
                </span>
                {health.brokenLinks > 0 && (
                  <span className="text-sm">
                    <span className="font-medium text-red-700 dark:text-red-400">{health.brokenLinks}</span>
                    <span className="text-neutral-600 dark:text-neutral-400"> broken</span>
                  </span>
                )}
              </div>
              <span className="text-xs text-neutral-500 dark:text-neutral-400">
                {health.totalLinks} total
              </span>
            </div>
          )}
        </div>

        {/* Expand/Collapse for broken links */}
        {health && health.brokenLinks > 0 && (
          <button
            onClick={toggleExpanded}
            className="w-full mt-3 flex items-center justify-between p-2 text-sm text-neutral-700 dark:text-neutral-300 hover:bg-neutral-50 dark:hover:bg-neutral-700/50 rounded-md transition-colors"
            aria-expanded={expanded}
            aria-controls="broken-links-list"
          >
            <span className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-500" aria-hidden="true" />
              View {health.brokenLinks} broken link{health.brokenLinks > 1 ? 's' : ''}
            </span>
            {expanded ? (
              <ChevronUp className="w-4 h-4" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4" aria-hidden="true" />
            )}
          </button>
        )}
      </div>

      {/* Broken Links List */}
      {expanded && brokenLinks.length > 0 && (
        <div
          id="broken-links-list"
          className="border-t border-neutral-200 dark:border-neutral-700 max-h-64 overflow-y-auto"
        >
          <ul
            ref={listRef}
            className="divide-y divide-neutral-100 dark:divide-neutral-700"
            role="list"
            aria-label="Broken links"
          >
            {brokenLinks.map((link, index) => (
              <li
                key={`${link.url}-${index}`}
                role="listitem"
                tabIndex={0}
                className="p-3 hover:bg-neutral-50 dark:hover:bg-neutral-700/50 focus:bg-neutral-50 dark:focus:bg-neutral-700/50 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-primary-500"
                onKeyDown={(e) => handleKeyDown(e, index)}
              >
                <BrokenLinkItem link={link} />
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Last validated timestamp */}
      {health?.lastValidated && (
        <div className="px-4 py-2 bg-neutral-50 dark:bg-neutral-900/50 border-t border-neutral-200 dark:border-neutral-700">
          <span className="text-xs text-neutral-500 dark:text-neutral-400">
            Last checked: {new Date(health.lastValidated).toLocaleString()}
          </span>
        </div>
      )}
    </div>
  );
}

/**
 * Individual broken link item with error details
 */
function BrokenLinkItem({ link }: { link: LinkValidationResult }) {
  return (
    <div className="space-y-1">
      <div className="flex items-start gap-2">
        <XCircle className="w-4 h-4 text-red-500 mt-0.5 flex-shrink-0" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <a
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-neutral-900 dark:text-white hover:text-primary-600 dark:hover:text-primary-400 break-all flex items-center gap-1"
            aria-describedby={`error-${link.position}`}
          >
            {link.url}
            <ExternalLink className="w-3 h-3 flex-shrink-0" aria-hidden="true" />
          </a>
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-0.5">
            Anchor: "{link.anchorText}"
          </p>
        </div>
      </div>
      <p
        id={`error-${link.position}`}
        className="text-xs text-red-600 dark:text-red-400 ml-6"
      >
        {link.errorMessage || `HTTP ${link.statusCode}`}
      </p>
    </div>
  );
}

export default LinkHealthPanel;
