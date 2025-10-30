/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import {
  Wand2,
  Maximize2,
  Minimize2,
  Lightbulb,
  Loader2,
  X,
  ChevronDown,
} from 'lucide-react';
import type { TextSelection } from '../../hooks/useTextSelection';

interface MagicEditToolbarProps {
  selection: TextSelection | null;
  postId: string;
  onEditComplete: (newText: string, versionNum: number) => void;
  onDismiss: () => void;
}

type Action = 'rewrite' | 'expand' | 'shorten' | 'simplify' | 'custom';
type Tone = 'professional' | 'casual' | 'witty' | 'technical';

/**
 * Magic Edit Toolbar
 *
 * Floating toolbar that appears above selected text.
 * Provides quick actions and custom command input with SSE streaming.
 */
export function MagicEditToolbar({
  selection,
  postId,
  onEditComplete,
  onDismiss,
}: MagicEditToolbarProps) {
  const [position, setPosition] = useState<{ top: number; left: number } | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamedText, setStreamedText] = useState('');
  const [showCustomInput, setShowCustomInput] = useState(false);
  const [customInstruction, setCustomInstruction] = useState('');
  const [selectedTone, setSelectedTone] = useState<Tone>('professional');
  const [showToneDropdown, setShowToneDropdown] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Calculate toolbar position
  useEffect(() => {
    if (!selection?.boundingRect) {
      setPosition(null);
      return;
    }

    const rect = selection.boundingRect;
    const scrollY = window.scrollY;
    const scrollX = window.scrollX;

    // Position toolbar above selection with 8px gap
    const top = rect.top + scrollY - 60;
    const left = rect.left + scrollX + rect.width / 2 - 200; // Center toolbar (400px width / 2)

    setPosition({ top, left });
  }, [selection]);

  // Reset state when selection changes
  useEffect(() => {
    setIsStreaming(false);
    setStreamedText('');
    setShowCustomInput(false);
    setCustomInstruction('');
    setError(null);
  }, [selection]);

  const handleAction = async (action: Action) => {
    if (!selection || isStreaming) return;

    setIsStreaming(true);
    setStreamedText('');
    setError(null);

    try {
      const response = await fetch(`/api/v1/posts/${postId}/edit-selection`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
        body: JSON.stringify({
          selectionText: selection.text,
          startOffset: selection.startOffset,
          endOffset: selection.endOffset,
          action,
          customInstruction: action === 'custom' ? customInstruction : undefined,
          tone: selectedTone,
        }),
      });

      if (!response.ok) {
        throw new Error(`Failed to edit: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('No response body');
      }

      const decoder = new TextDecoder();
      let accumulated = '';
      let versionNum = 0;

      // eslint-disable-next-line no-constant-condition
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = JSON.parse(line.slice(6));

            if (data.type === 'chunk') {
              accumulated += data.content;
              setStreamedText(accumulated);
            } else if (data.type === 'done') {
              versionNum = data.versionNum;
              onEditComplete(data.newText, versionNum);
            } else if (data.type === 'error') {
              throw new Error(data.message);
            }
          }
        }
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Edit failed';
      setError(message);
      console.error('Magic Edit error:', err);
    } finally {
      setIsStreaming(false);
    }
  };

  const handleCustomAction = () => {
    if (!customInstruction.trim()) return;
    handleAction('custom');
  };

  if (!selection || !position) return null;

  const toneLabels: Record<Tone, string> = {
    professional: 'Professional',
    casual: 'Casual',
    witty: 'Witty',
    technical: 'Technical',
  };

  const toolbar = (
    <div
      className="fixed z-50 bg-white rounded-lg shadow-2xl border border-gray-200 p-3"
      style={{
        top: `${position.top}px`,
        left: `${position.left}px`,
        width: '400px',
      }}
      onMouseDown={(e) => e.stopPropagation()} // Prevent losing selection
      aria-label="Magic Edit Toolbar"
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-3 pb-2 border-b border-gray-100">
        <div className="flex items-center gap-2">
          <Wand2 className="w-4 h-4 text-blue-600" />
          <span className="text-sm font-semibold text-gray-900">Magic Edit</span>
        </div>
        <div className="flex items-center gap-2">
          {/* Tone Dropdown */}
          <div className="relative">
            <button
              onClick={() => setShowToneDropdown(!showToneDropdown)}
              className="flex items-center gap-1 px-2 py-1 text-xs font-medium text-gray-700 hover:bg-gray-100 rounded transition-colors"
              disabled={isStreaming}
            >
              {toneLabels[selectedTone]}
              <ChevronDown className="w-3 h-3" />
            </button>
            {showToneDropdown && (
              <div className="absolute top-full right-0 mt-1 bg-white rounded-lg shadow-lg border border-gray-200 py-1 min-w-[120px] z-10">
                {(Object.keys(toneLabels) as Tone[]).map((tone) => (
                  <button
                    key={tone}
                    onClick={() => {
                      setSelectedTone(tone);
                      setShowToneDropdown(false);
                    }}
                    className={`w-full text-left px-3 py-2 text-sm hover:bg-gray-50 transition-colors ${
                      selectedTone === tone ? 'text-blue-600 font-medium' : 'text-gray-700'
                    }`}
                  >
                    {toneLabels[tone]}
                  </button>
                ))}
              </div>
            )}
          </div>
          <button
            onClick={onDismiss}
            className="p-1 text-gray-400 hover:text-gray-600 rounded hover:bg-gray-100 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Streaming Display */}
      {isStreaming && streamedText && (
        <div className="mb-3 p-3 bg-blue-50 border border-blue-100 rounded-lg max-h-32 overflow-y-auto">
          <p className="text-sm text-gray-800 whitespace-pre-wrap">{streamedText}</p>
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="mb-3 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Actions */}
      {!showCustomInput ? (
        <div className="grid grid-cols-2 gap-2">
          <button
            onClick={() => handleAction('rewrite')}
            disabled={isStreaming}
            className="flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-gray-700 hover:text-blue-600 border border-gray-200 rounded-lg hover:border-blue-300 hover:bg-blue-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isStreaming ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
            Rewrite
          </button>
          <button
            onClick={() => handleAction('expand')}
            disabled={isStreaming}
            className="flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-gray-700 hover:text-green-600 border border-gray-200 rounded-lg hover:border-green-300 hover:bg-green-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Maximize2 className="w-4 h-4" />
            Expand
          </button>
          <button
            onClick={() => handleAction('shorten')}
            disabled={isStreaming}
            className="flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-gray-700 hover:text-orange-600 border border-gray-200 rounded-lg hover:border-orange-300 hover:bg-orange-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Minimize2 className="w-4 h-4" />
            Shorten
          </button>
          <button
            onClick={() => handleAction('simplify')}
            disabled={isStreaming}
            className="flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-gray-700 hover:text-purple-600 border border-gray-200 rounded-lg hover:border-purple-300 hover:bg-purple-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Lightbulb className="w-4 h-4" />
            Simplify
          </button>
          <button
            onClick={() => setShowCustomInput(true)}
            disabled={isStreaming}
            className="col-span-2 px-3 py-2 text-sm font-medium text-blue-600 border border-blue-200 rounded-lg hover:bg-blue-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Custom Command...
          </button>
        </div>
      ) : (
        <div className="space-y-2">
          <input
            type="text"
            value={customInstruction}
            onChange={(e) => setCustomInstruction(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleCustomAction();
              if (e.key === 'Escape') setShowCustomInput(false);
            }}
            placeholder="e.g., Add more examples..."
            className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            autoFocus
            disabled={isStreaming}
          />
          <div className="flex gap-2">
            <button
              onClick={handleCustomAction}
              disabled={!customInstruction.trim() || isStreaming}
              className="flex-1 px-3 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {isStreaming ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Apply'}
            </button>
            <button
              onClick={() => setShowCustomInput(false)}
              disabled={isStreaming}
              className="px-3 py-2 text-sm font-medium text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Selection Info */}
      <div className="mt-3 pt-2 border-t border-gray-100">
        <p className="text-xs text-gray-500">
          {selection.text.split(' ').length} words • {selection.text.length} characters
        </p>
      </div>
    </div>
  );

  return createPortal(toolbar, document.body);
}
