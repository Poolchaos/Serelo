/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, RefObject } from 'react';

export interface TextSelection {
  text: string;
  startOffset: number;
  endOffset: number;
  boundingRect: DOMRect | null;
}

/**
 * Hook to track text selection within a specific container
 *
 * Calculates character offsets relative to container's text content
 * and provides bounding rectangle for toolbar positioning.
 *
 * @param containerRef - Ref to the container element (e.g., article div)
 * @param onSelectionChange - Optional callback when selection changes
 */
export function useTextSelection(
  containerRef: RefObject<HTMLElement>,
  onSelectionChange?: (selection: TextSelection | null) => void
) {
  const [selection, setSelection] = useState<TextSelection | null>(null);

  useEffect(() => {
    console.log('[useTextSelection] Setting up listeners');

    const handleSelectionChange = (event?: Event) => {
      console.log('[useTextSelection] handleSelectionChange fired', event?.type);

      // Ignore keyboard events with modifier keys (Ctrl+C, Ctrl+V, etc.) or specific keys
      if (event instanceof KeyboardEvent) {
        // Ignore if any modifier is pressed (Ctrl, Cmd, Alt, Shift)
        if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) {
          console.log('[useTextSelection] Ignoring keyboard event with modifier keys:', event.key);
          return;
        }

        // Ignore PrintScreen and other system keys
        const ignoredKeys = ['PrintScreen', 'F12', 'F5', 'F11'];
        if (ignoredKeys.includes(event.key)) {
          console.log('[useTextSelection] Ignoring system key:', event.key);
          return;
        }
      }

      // Get fresh container reference
      const currentContainer = containerRef.current;
      if (!currentContainer) {
        console.log('[useTextSelection] No container available yet');
        return;
      }

      const sel = window.getSelection();

      // Check if we have a selection
      if (!sel || sel.isCollapsed || sel.rangeCount === 0) {
        console.log('[useTextSelection] Selection cleared (collapsed or no ranges)');
        setSelection(null);
        onSelectionChange?.(null);
        return;
      }

      const range = sel.getRangeAt(0);
      const commonAncestor = range.commonAncestorContainer;

      // Check if selection is within our container
      if (!currentContainer.contains(commonAncestor)) {
        console.log('[useTextSelection] Selection not in container');
        setSelection(null);
        onSelectionChange?.(null);
        return;
      }

      const selectedText = sel.toString().trim();

      // Ignore selections that are too short or too long
      if (selectedText.length < 3 || selectedText.length > 5000) {
        console.log(`[useTextSelection] Text too short/long: ${selectedText.length} chars`);
        setSelection(null);
        onSelectionChange?.(null);
        return;
      }

      console.log(`[useTextSelection] ✅ Valid selection: "${selectedText.substring(0, 50)}..."`);

      // Calculate character offsets relative to container
      const { startOffset, endOffset } = calculateOffsets(currentContainer, range);

      console.log(`[useTextSelection] Offsets: start=${startOffset}, end=${endOffset}`);

      // Debug: Show context around the selection in container
      const containerText = currentContainer.textContent || '';
      const contextBefore = containerText.substring(Math.max(0, startOffset - 50), startOffset);
      const selectionText = containerText.substring(startOffset, endOffset);
      const contextAfter = containerText.substring(endOffset, Math.min(containerText.length, endOffset + 50));
      console.log('[useTextSelection] Context check:', {
        before: `...${contextBefore}`,
        selection: selectionText.substring(0, 50),
        after: `${contextAfter}...`,
        selectionLength: selectionText.length,
        matches: selectionText === selectedText.trim()
      });

      // Get bounding rectangle for toolbar positioning
      const rect = range.getBoundingClientRect();

      console.log(`[useTextSelection] Position: top=${rect.top}, left=${rect.left}, width=${rect.width}, height=${rect.height}`);

      const newSelection: TextSelection = {
        text: selectedText,
        startOffset,
        endOffset,
        boundingRect: rect,
      };

      console.log(`[useTextSelection] Setting selection state with:`, newSelection);
      setSelection(newSelection);
      onSelectionChange?.(newSelection);
      console.log(`[useTextSelection] setSelection called, state should update`);
    };

    // Only listen to mouseup - fires once when user completes selection
    // Removed selectionchange - it fires continuously during drag causing issues
    document.addEventListener('mouseup', handleSelectionChange);
    document.addEventListener('keyup', handleSelectionChange);

    return () => {
      document.removeEventListener('mouseup', handleSelectionChange);
      document.removeEventListener('keyup', handleSelectionChange);
    };
  }, [containerRef, onSelectionChange]);

  console.log('[useTextSelection] Returning selection:', selection ? `"${selection.text.substring(0, 30)}..."` : 'null');
  return selection;
}

/**
 * Calculate character offsets relative to container's text content
 */
function calculateOffsets(
  container: HTMLElement,
  range: Range
): { startOffset: number; endOffset: number } {
  // Create a range from container start to selection start
  const preRange = document.createRange();
  preRange.selectNodeContents(container);
  preRange.setEnd(range.startContainer, range.startOffset);

  const startOffset = preRange.toString().length;

  // Create a range from container start to selection end
  const fullRange = document.createRange();
  fullRange.selectNodeContents(container);
  fullRange.setEnd(range.endContainer, range.endOffset);

  const endOffset = fullRange.toString().length;

  console.log(`[calculateOffsets] Container text length: ${container.textContent?.length}`);
  console.log(`[calculateOffsets] Pre-selection text: "${preRange.toString().substring(0, 50)}..."`);
  console.log(`[calculateOffsets] Full text to end: "${fullRange.toString().substring(0, 50)}..."`);
  console.log(`[calculateOffsets] Calculated: start=${startOffset}, end=${endOffset}`);

  return { startOffset, endOffset };
}

/**
 * Hook to programmatically set selection (useful for restoring after edits)
 */
export function useSetSelection(containerRef: RefObject<HTMLElement>) {
  const setSelectionByOffsets = (startOffset: number, endOffset: number) => {
    const container = containerRef.current;
    if (!container) return;

    try {
      const range = createRangeFromOffsets(container, startOffset, endOffset);
      const selection = window.getSelection();

      if (selection && range) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    } catch (error) {
      console.error('Failed to set selection:', error);
    }
  };

  return setSelectionByOffsets;
}

/**
 * Create a Range from character offsets
 */
function createRangeFromOffsets(
  container: HTMLElement,
  startOffset: number,
  endOffset: number
): Range | null {
  const range = document.createRange();
  let charCount = 0;
  let startNode: Node | null = null;
  let startNodeOffset = 0;
  let endNode: Node | null = null;
  let endNodeOffset = 0;

  const walker = document.createTreeWalker(
    container,
    NodeFilter.SHOW_TEXT,
    null
  );

  let node: Node | null = walker.nextNode();

  while (node) {
    const nodeLength = node.textContent?.length || 0;

    if (!startNode && charCount + nodeLength >= startOffset) {
      startNode = node;
      startNodeOffset = startOffset - charCount;
    }

    if (!endNode && charCount + nodeLength >= endOffset) {
      endNode = node;
      endNodeOffset = endOffset - charCount;
      break;
    }

    charCount += nodeLength;
    node = walker.nextNode();
  }

  if (startNode && endNode) {
    range.setStart(startNode, startNodeOffset);
    range.setEnd(endNode, endNodeOffset);
    return range;
  }

  return null;
}
