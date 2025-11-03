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
  Check,
  RefreshCw,
} from 'lucide-react';
import type { TextSelection } from '../../hooks/useTextSelection';
import { authService } from '../../services/authService';

interface MagicEditToolbarProps {
  selection: TextSelection | null;
  postId: string;
  bodyMd: string; // Raw Markdown content for offset calculation
  onEditComplete: (newText: string, versionNum: number, replacementInfo: { startOffset: number; endOffset: number }) => void;
  onDismiss: () => void;
}

type Action = 'rewrite' | 'expand' | 'shorten' | 'simplify' | 'custom';
type Tone = 'professional' | 'casual' | 'witty' | 'technical';

/**
 * Strip markdown formatting to get plain text for matching.
 * Must match the same transformations used in the walking algorithm.
 */
function stripMarkdownFormatting(text: string): string {
  return text
    // Remove bold/italic
    .replace(/(\*\*|__)(.*?)\1/g, '$2')  // **bold** or __bold__
    .replace(/(\*|_)(.*?)\1/g, '$2')      // *italic* or _italic_
    // Remove links but keep text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')  // [text](url)
    // Remove inline code
    .replace(/`([^`]+)`/g, '$1')
    // Remove headings (# at start of line followed by space)
    .replace(/^#+\s+/gm, '')
    // Remove list markers (1. or - or * at start of line with space)
    .replace(/^(\d+\.|-|\*)\s+/gm, '')
    ;
}

/**
 * Find text in markdown and return both plaintext and markdown offsets.
 * Uses a more robust algorithm that handles multi-character markdown sequences.
 */
function findTextInMarkdown(
  bodyMd: string,
  selectedText: string
): { mdStart: number; mdEnd: number; plainStart: number; plainEnd: number } | null {
  const plainMd = stripMarkdownFormatting(bodyMd);
  const searchText = selectedText.trim();
  const plainIndex = plainMd.indexOf(searchText);

  console.log('[findTextInMarkdown] Searching for:', searchText.substring(0, 100));
  console.log('[findTextInMarkdown] In bodyMd:', bodyMd.substring(0, 200));
  console.log('[findTextInMarkdown] Stripped plainMd:', plainMd.substring(0, 200));
  console.log('[findTextInMarkdown] Found at plainIndex:', plainIndex);

  if (plainIndex === -1) {
    console.error('[findTextInMarkdown] Text not found in stripped markdown');
    return null;
  }

  // Walk through markdown, tracking what gets included in plaintext
  let plainPos = 0;
  let mdStart = -1;
  let mdEnd = -1;
  let i = 0;

  while (i < bodyMd.length) {
    const remaining = bodyMd.substring(i);
    let skipped = false;

    // Check for multi-character markdown patterns
    // Bold: ** or __
    if (remaining.startsWith('**') || remaining.startsWith('__')) {
      i += 2;
      skipped = true;
    }
    // Link start: [
    else if (remaining.match(/^\[([^\]]+)\]\([^)]+\)/)) {
      const match = remaining.match(/^\[([^\]]+)\]\([^)]+\)/)!;
      const linkText = match[1];
      // Skip the [ part
      i += 1;
      // The link text itself is NOT skipped
      for (let j = 0; j < linkText.length; j++) {
        if (plainPos === plainIndex && mdStart === -1) {
          mdStart = i;
        }
        if (plainPos === plainIndex + searchText.length && mdEnd === -1) {
          mdEnd = i;
          break;
        }
        i++;
        plainPos++;
      }
      // Skip the ](url) part
      const remaining2 = bodyMd.substring(i);
      const urlEnd = remaining2.indexOf(')');
      if (urlEnd !== -1) {
        i += urlEnd + 1;
      }
      skipped = true;
    }
    // Single * or _ (italic)
    else if (bodyMd[i] === '*' || bodyMd[i] === '_') {
      i += 1;
      skipped = true;
    }
    // Inline code backticks
    else if (bodyMd[i] === '`') {
      i += 1;
      skipped = true;
    }
    // Heading marker at start of line
    else if (bodyMd[i] === '#' && (i === 0 || bodyMd[i - 1] === '\n')) {
      // Skip all # and the space after
      while (i < bodyMd.length && bodyMd[i] === '#') {
        i++;
      }
      if (i < bodyMd.length && bodyMd[i] === ' ') {
        i++;
      }
      skipped = true;
    }
    // List markers at start of line (1. or - or *)
    else if ((i === 0 || bodyMd[i - 1] === '\n') && remaining.match(/^(\d+\.|-|\*)\s+/)) {
      const match = remaining.match(/^(\d+\.|-|\*)\s+/)!;
      i += match[0].length;
      skipped = true;
    }

    if (!skipped) {
      // This character is included in plaintext
      if (plainPos === plainIndex && mdStart === -1) {
        mdStart = i;
      }
      if (plainPos === plainIndex + searchText.length && mdEnd === -1) {
        mdEnd = i;
        break;
      }
      i++;
      plainPos++;
    }
  }

  // Handle case where we reached end of string
  if (plainPos === plainIndex + searchText.length && mdEnd === -1) {
    mdEnd = i;
  }

  if (mdStart === -1 || mdEnd === -1) {
    console.error('[findTextInMarkdown] Failed to map positions');
    console.error('[findTextInMarkdown] mdStart:', mdStart, 'mdEnd:', mdEnd);
    return null;
  }

  const result = {
    mdStart,
    mdEnd,
    plainStart: plainIndex,
    plainEnd: plainIndex + searchText.length
  };

  console.log('[findTextInMarkdown] Mapped offsets:', result);
  console.log('[findTextInMarkdown] MD text at offsets:', bodyMd.substring(mdStart, mdEnd));

  return result;
}

/**
 * Magic Edit Toolbar
 *
 * Floating toolbar that appears above selected text.
 * Provides quick actions and custom command input with SSE streaming.
 */
export function MagicEditToolbar({
  selection,
  postId,
  bodyMd,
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
  const [isDismissed, setIsDismissed] = useState(false);
  const [highlightRects, setHighlightRects] = useState<DOMRect[]>([]);
  const [previewMode, setPreviewMode] = useState(false);
  const [generatedText, setGeneratedText] = useState('');
  const [lastAction, setLastAction] = useState<Action | null>(null);
  const [replacementInfo, setReplacementInfo] = useState<{ startOffset: number; endOffset: number; versionNum: number } | null>(null);

  // Debug: Log when component receives new selection
  useEffect(() => {
    console.log('[MagicEditToolbar] Component received selection:', selection ? `"${selection.text.substring(0, 50)}..."` : 'null');
  }, [selection]);

  // Capture highlight rectangles immediately when selection detected
  useEffect(() => {
    if (!selection) {
      setHighlightRects([]);
      return;
    }

    // Capture the selection rectangles IMMEDIATELY before they're cleared
    // Use the boundingRect from the selection object if available
    if (selection.boundingRect) {
      // Create a synthetic rect array from the bounding rect
      const rect = selection.boundingRect;
      const rectArray = [{
        top: rect.top,
        left: rect.left,
        width: rect.width,
        height: rect.height,
        x: rect.x,
        y: rect.y,
        right: rect.right,
        bottom: rect.bottom,
      } as DOMRect];
      setHighlightRects(rectArray);
      console.log('[MagicEditToolbar] Captured highlight rectangle from selection object:', rectArray);
      return;
    }

    // Fallback: Try to capture from current window selection
    try {
      const windowSelection = window.getSelection();
      if (windowSelection && windowSelection.rangeCount > 0) {
        const range = windowSelection.getRangeAt(0);
        const rects = range.getClientRects();

        if (rects.length === 0) {
          console.warn('[MagicEditToolbar] No client rects from range, using bounding rect fallback');
          // Fallback to the overall bounding rect if getClientRects returns nothing
          const boundingRect = range.getBoundingClientRect();
          if (boundingRect.width > 0 && boundingRect.height > 0) {
            setHighlightRects([boundingRect as DOMRect]);
            console.log('[MagicEditToolbar] Using bounding rect as fallback:', boundingRect);
            return;
          }
        }

        // Convert DOMRectList to array and store
        const rectArray = Array.from(rects).map(rect => ({
          top: rect.top,
          left: rect.left,
          width: rect.width,
          height: rect.height,
          x: rect.x,
          y: rect.y,
          right: rect.right,
          bottom: rect.bottom,
        } as DOMRect));
        setHighlightRects(rectArray);
        console.log('[MagicEditToolbar] Captured', rectArray.length, 'highlight rectangles:', rectArray);
      }
    } catch (error) {
      console.error('[MagicEditToolbar] Error capturing highlight rects:', error);
    }
  }, [selection]);

  // Show toolbar after delay (using CSS centering, no position calculation needed)
  useEffect(() => {
    if (!selection) {
      console.log('[MagicEditToolbar] No selection');
      setPosition(null);
      return;
    }

    console.log('[MagicEditToolbar] Selection received, will show toolbar in 300ms');

    // Add 300ms delay so user can see their selection before toolbar appears
    const timer = setTimeout(() => {
      console.log('[MagicEditToolbar] Showing toolbar now');
      // Set position to a non-null value to trigger visibility
      // Actual centering is handled by CSS transform in the render
      setPosition({ top: 0, left: 0 }); // Dummy position, CSS handles actual centering
    }, 300);

    return () => clearTimeout(timer);
  }, [selection]);

  // Reset state when selection changes
  useEffect(() => {
    setIsStreaming(false);
    setStreamedText('');
    setShowCustomInput(false);
    setCustomInstruction('');
    setError(null);
    setIsDismissed(false); // Reset dismissed state when new selection appears
  }, [selection]);

  const handleAction = async (action: Action) => {
    console.log('[MagicEditToolbar] handleAction called:', action);
    if (!selection || isStreaming) {
      console.log('[MagicEditToolbar] Blocked - no selection or already streaming');
      return;
    }

    // Recalculate offsets against raw Markdown instead of rendered HTML
    // Use robust markdown-aware text finder
    const selectedText = selection.text.trim();
    const result = findTextInMarkdown(bodyMd, selectedText);

    if (!result) {
      console.error('[MagicEditToolbar] Selected text not found in bodyMd');
      console.error('[MagicEditToolbar] Selected text:', selectedText.substring(0, 100));
      console.error('[MagicEditToolbar] BodyMd preview:', bodyMd.substring(0, 200));
      setError('Could not locate selected text in document. Please try selecting again.');
      return;
    }

    const markdownStartOffset = result.mdStart;
    const markdownEndOffset = result.mdEnd;

    console.log('[MagicEditToolbar] Offset mapping:', {
      htmlOffsets: { start: selection.startOffset, end: selection.endOffset },
      markdownOffsets: { start: markdownStartOffset, end: markdownEndOffset },
      plainOffsets: { start: result.plainStart, end: result.plainEnd },
      selectedText: selectedText.substring(0, 50) + '...',
      foundInMd: bodyMd.substring(markdownStartOffset, markdownEndOffset).substring(0, 50) + '...'
    });

    setIsStreaming(true);
    setStreamedText('');
    setError(null);

    console.log('[MagicEditToolbar] Making API request to edit-selection');
    console.log('[MagicEditToolbar] Selection details:', {
      text: selection.text.substring(0, 100) + '...',
      startOffset: markdownStartOffset,
      endOffset: markdownEndOffset,
      length: selection.text.length,
    });

    try {
      // Get auth token
      const token = authService.getAccessToken();
      if (!token) {
        throw new Error('Not authenticated. Please log in again.');
      }

      const requestBody = {
        selectionText: selection.text,
        startOffset: markdownStartOffset,
        endOffset: markdownEndOffset,
        action,
        customInstruction: action === 'custom' ? customInstruction : undefined,
        tone: selectedTone,
      };

      console.log('[MagicEditToolbar] Request body:', JSON.stringify(requestBody, null, 2));

      const response = await fetch(`/api/v1/posts/${postId}/edit-selection`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        credentials: 'include',
        body: JSON.stringify(requestBody),
      });

      console.log('[MagicEditToolbar] Response status:', response.status);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: response.statusText }));

        // Handle quota exceeded error specially
        if (response.status === 429) {
          setError('Monthly post limit reached. Upgrade your plan or wait for quota reset.');
        } else {
          setError(errorData.detail || `Failed to edit: ${response.statusText}`);
        }

        throw new Error(errorData.detail || `Failed to edit: ${response.statusText}`);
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
              // Enter preview mode instead of auto-replacing
              setGeneratedText(data.newText);
              setReplacementInfo({
                startOffset: markdownStartOffset,
                endOffset: markdownEndOffset,
                versionNum
              });
              setPreviewMode(true);
              setLastAction(action);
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

  const handleAccept = async () => {
    if (!replacementInfo) return;

    try {
      // Get auth token
      const token = authService.getAccessToken();
      if (!token) {
        throw new Error('Not authenticated. Please log in again.');
      }

      // Call backend to apply the edit
      const response = await fetch(`/api/v1/posts/${postId}/apply-edit`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        credentials: 'include',
        body: JSON.stringify({
          newText: generatedText,
          startOffset: replacementInfo.startOffset,
          endOffset: replacementInfo.endOffset,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(errorData.detail || 'Failed to apply edit');
      }

      const result = await response.json();

      // Clear highlights before updating UI
      setHighlightRects([]);

      // Call parent's onEditComplete to update UI
      onEditComplete(generatedText, result.versionNum, {
        startOffset: replacementInfo.startOffset,
        endOffset: replacementInfo.endOffset,
      });

      // Close the toolbar after successful replacement
      setIsDismissed(true);
      onDismiss();

      // Toolbar will be dismissed by parent
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to apply edit';
      setError(message);
      console.error('Apply edit error:', err);
    }
  };

  const handleRegenerate = () => {
    if (!lastAction) return;
    // Reset preview mode and regenerate
    setPreviewMode(false);
    setGeneratedText('');
    setStreamedText('');
    setReplacementInfo(null);
    // Trigger the same action again
    handleAction(lastAction);
  };

  // Don't show toolbar if no selection, no position calculated, or manually dismissed
  if (!selection || !position || isDismissed) return null;

  const toneLabels: Record<Tone, string> = {
    professional: 'Professional',
    casual: 'Casual',
    witty: 'Witty',
    technical: 'Technical',
  };

  // Render highlight overlays for selected text (works across element boundaries)
  const highlightOverlays = highlightRects.length > 0 ? (
    <>
      {(() => {
        console.log('[MagicEditToolbar] Rendering', highlightRects.length, 'highlight overlays');
        return highlightRects.map((rect, index) => {
          // Use fixed positioning with viewport coordinates (no scroll offset needed)
          const style = {
            position: 'fixed' as const,
            top: `${rect.top}px`,
            left: `${rect.left}px`,
            width: `${rect.width}px`,
            height: `${rect.height}px`,
            backgroundColor: 'rgba(59, 130, 246, 0.3)',
            pointerEvents: 'none' as const,
            zIndex: 9998, // Below toolbar (9999) but above content
            borderRadius: '2px',
            border: '1px solid rgba(59, 130, 246, 0.5)',
          };
          console.log(`[MagicEditToolbar] Highlight ${index}:`, style);
          return (
            <div
              key={`highlight-${index}`}
              style={style}
            />
          );
        });
      })()}
    </>
  ) : null;

  const toolbar = (
    <div
      className="fixed bg-white rounded-lg shadow-2xl border border-gray-200 select-none flex flex-col"
      style={{
        top: '50%',
        left: '50%',
        transform: 'translate(-50%, -50%)',
        width: '400px',
        maxHeight: '80vh',
        zIndex: 9999,
        userSelect: 'none',
        pointerEvents: 'all', // Ensure toolbar can receive clicks
      }}
      onMouseDown={(e) => {
        e.preventDefault();
        e.stopPropagation();
      }}
      onMouseUp={(e) => e.stopPropagation()}
      onClick={(e) => e.stopPropagation()}
      aria-label="Magic Edit Toolbar"
    >
      {/* Header - Fixed */}
      <div className="flex-shrink-0 flex items-center justify-between p-3 pb-2 border-b border-gray-100">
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
            onClick={(e) => {
              console.log('[MagicEditToolbar] Close button clicked');
              e.preventDefault();
              e.stopPropagation();
              setIsDismissed(true); // Hide toolbar immediately
              onDismiss(); // Clear selection (will cause toolbar to stay hidden)
            }}
            onMouseDown={(e) => {
              console.log('[MagicEditToolbar] Close button mouse down');
              e.preventDefault();
              e.stopPropagation();
            }}
            className="p-1 text-gray-400 hover:text-gray-600 rounded hover:bg-gray-100 transition-colors flex-shrink-0"
            aria-label="Close"
            type="button"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Scrollable Content Area */}
      <div className="flex-1 overflow-y-auto p-3">
        {/* Selected Text Preview - Hide in preview mode since Original shows the same */}
        {!previewMode && (
          <div className="mb-3 p-2 bg-gray-50 border border-gray-200 rounded-lg">
            <p className="text-xs text-gray-500 mb-1">Selected text:</p>
            <p className="text-sm text-gray-800 italic line-clamp-3">
              "{selection.text.length > 150 ? selection.text.substring(0, 150) + '...' : selection.text}"
            </p>
          </div>
        )}

      {/* Streaming Display */}
      {isStreaming && streamedText && (
        <div className="mb-3 p-3 bg-blue-50 border border-blue-100 rounded-lg max-h-32 overflow-y-auto">
          <p className="text-sm text-gray-800 whitespace-pre-wrap">{streamedText}</p>
        </div>
      )}

      {/* Preview Mode - Show Generated Text with Accept/Regenerate */}
      {previewMode && generatedText && (
        <div className="mb-3 space-y-3">
          {/* Original Text */}
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-xs text-red-600 font-semibold mb-2">Original:</p>
            <p className="text-sm text-gray-800 whitespace-pre-wrap">{selection.text}</p>
          </div>

          {/* Generated Text */}
          <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
            <p className="text-xs text-green-600 font-semibold mb-2">Suggested:</p>
            <p className="text-sm text-gray-800 whitespace-pre-wrap">{generatedText}</p>
          </div>
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="mb-3 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Actions - Hide when in preview mode */}
      {!previewMode && !showCustomInput ? (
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
      ) : !previewMode ? (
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
      ) : null}
      </div>
      {/* End Scrollable Content */}

      {/* Footer - Fixed */}
      <div className="flex-shrink-0 p-3 pt-2 border-t border-gray-100 bg-white rounded-b-lg">
        {/* Preview Mode Footer - Accept/Regenerate */}
        {previewMode ? (
          <div className="flex gap-2 mb-2">
            <button
              onClick={handleAccept}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium text-white bg-green-600 rounded-lg hover:bg-green-700 transition-colors"
            >
              <Check className="w-4 h-4" />
              Accept
            </button>
            <button
              onClick={handleRegenerate}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              Regenerate
            </button>
          </div>
        ) : null}

        {/* Word/Character Count */}
        <p className="text-xs text-gray-500 text-center">
          {selection.text.split(' ').length} words • {selection.text.length} characters
        </p>
      </div>
    </div>
  );

  return createPortal(
    <>
      {highlightOverlays}
      {toolbar}
    </>,
    document.body
  );
}
