/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { History, RotateCcw, Clock, Loader2, X, ChevronRight } from 'lucide-react';
import { format, formatDistanceToNow } from 'date-fns';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'VersionHistoryPanel' });

interface PostVersion {
  versionNum: number;
  title?: string;
  bodyMd?: string;
  seoMetadata?: Record<string, unknown>;
  changedFields: string[];
  createdAt: string;
  createdBy?: string;
}

interface VersionHistoryPanelProps {
  postId: string;
  currentVersion?: number;
  onRestore: (versionNum: number) => void;
  isOpen: boolean;
  onClose: () => void;
}

/**
 * Version History Panel
 *
 * Sidebar panel showing last 10 versions with restore capability.
 * Displays timestamps, changed fields, and version preview.
 */
export function VersionHistoryPanel({
  postId,
  currentVersion,
  onRestore,
  isOpen,
  onClose,
}: VersionHistoryPanelProps) {
  const [versions, setVersions] = useState<PostVersion[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedVersion, setSelectedVersion] = useState<PostVersion | null>(null);
  const [restoring, setRestoring] = useState(false);

  const loadVersions = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`/api/v1/posts/${postId}/versions`, {
        credentials: 'include',
      });

      if (!response.ok) {
        throw new Error('Failed to load versions');
      }

      const data = await response.json();
      setVersions(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load versions';
      setError(message);
      log.error('Failed to load version history', { postId, error: err });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      loadVersions();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen, postId]);

  const handleRestore = async (versionNum: number) => {
    if (restoring || !confirm(`Restore to version ${versionNum}? This will create a new version.`)) {
      return;
    }

    setRestoring(true);
    setError(null);

    try {
      const response = await fetch(`/api/v1/posts/${postId}/restore-version/${versionNum}`, {
        method: 'POST',
        credentials: 'include',
      });

      if (!response.ok) {
        throw new Error('Failed to restore version');
      }

      const result = await response.json();
      onRestore(result.newVersionNum);
      await loadVersions();
      setSelectedVersion(null);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to restore version';
      setError(message);
      log.error('Failed to restore version', { postId, versionNum, error: err });
    } finally {
      setRestoring(false);
    }
  };

  const getChangedFieldsLabel = (fields: string[]) => {
    if (fields.length === 0) return 'No changes';
    if (fields.includes('bodyMd')) return 'Content edited';
    if (fields.includes('title')) return 'Title updated';
    return fields.join(', ');
  };

  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black bg-opacity-25 z-40"
        onClick={onClose}
      />

      {/* Sidebar Panel */}
      <div className="fixed top-0 right-0 h-full w-96 bg-white shadow-2xl z-50 flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <div className="flex items-center gap-2">
            <History className="w-5 h-5 text-blue-600" />
            <h2 className="text-lg font-semibold text-gray-900">Version History</h2>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto">
          {loading ? (
            <div className="flex items-center justify-center p-12">
              <Loader2 className="w-8 h-8 text-blue-600 animate-spin" />
            </div>
          ) : error ? (
            <div className="p-6">
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <p className="text-sm text-red-800">{error}</p>
              </div>
            </div>
          ) : versions.length === 0 ? (
            <div className="flex flex-col items-center justify-center p-12 text-center">
              <History className="w-12 h-12 text-gray-300 mb-3" />
              <p className="text-gray-600 font-medium">No version history yet</p>
              <p className="text-sm text-gray-500 mt-1">
                Versions are created when you use Magic Edit
              </p>
            </div>
          ) : (
            <div className="p-4 space-y-2">
              {versions.slice().reverse().map((version) => {
                const isSelected = selectedVersion?.versionNum === version.versionNum;
                const isCurrent = version.versionNum === currentVersion;

                return (
                  <div
                    key={version.versionNum}
                    className={`border rounded-lg p-4 transition-all cursor-pointer ${
                      isSelected
                        ? 'border-blue-500 bg-blue-50'
                        : isCurrent
                        ? 'border-green-500 bg-green-50'
                        : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
                    }`}
                    onClick={() => setSelectedVersion(isSelected ? null : version)}
                  >
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <Clock className="w-4 h-4 text-gray-400" />
                        <span className="text-sm font-semibold text-gray-900">
                          Version {version.versionNum}
                          {isCurrent && (
                            <span className="ml-2 text-xs font-medium text-green-600">(Current)</span>
                          )}
                        </span>
                      </div>
                      {!isCurrent && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleRestore(version.versionNum);
                          }}
                          disabled={restoring}
                          className="p-1 text-blue-600 hover:bg-blue-100 rounded transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                          title="Restore this version"
                        >
                          {restoring ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                          ) : (
                            <RotateCcw className="w-4 h-4" />
                          )}
                        </button>
                      )}
                    </div>

                    <p className="text-xs text-gray-500 mb-2">
                      {formatDistanceToNow(new Date(version.createdAt), { addSuffix: true })}
                    </p>

                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-gray-600">
                        {getChangedFieldsLabel(version.changedFields)}
                      </span>
                      <ChevronRight
                        className={`w-4 h-4 text-gray-400 transition-transform ${
                          isSelected ? 'rotate-90' : ''
                        }`}
                      />
                    </div>

                    {/* Preview */}
                    {isSelected && version.bodyMd && (
                      <div className="mt-3 pt-3 border-t border-gray-200">
                        <p className="text-xs font-medium text-gray-700 mb-2">Preview:</p>
                        <div className="bg-white rounded p-3 max-h-48 overflow-y-auto">
                          <p className="text-xs text-gray-600 whitespace-pre-wrap line-clamp-6">
                            {version.bodyMd.slice(0, 300)}
                            {version.bodyMd.length > 300 && '...'}
                          </p>
                        </div>
                        {version.title && (
                          <p className="text-xs text-gray-500 mt-2">
                            <span className="font-medium">Title:</span> {version.title}
                          </p>
                        )}
                        <p className="text-xs text-gray-500 mt-1">
                          <span className="font-medium">Created:</span>{' '}
                          {format(new Date(version.createdAt), 'MMM d, yyyy h:mm a')}
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-gray-200 bg-gray-50">
          <p className="text-xs text-gray-600 text-center">
            Last {versions.length} of {versions.length === 10 ? '10+' : versions.length} versions shown
          </p>
        </div>
      </div>
    </>
  );
}
