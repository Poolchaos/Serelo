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
    const container = containerRef.current;
    if (!container) return;

    const handleSelectionChange = () => {
      const sel = window.getSelection();
      
      // Check if we have a selection
      if (!sel || sel.isCollapsed || sel.rangeCount === 0) {
        setSelection(null);
        onSelectionChange?.(null);
        return;
      }

      const range = sel.getRangeAt(0);
      
      // Check if selection is within our container
      if (!container.contains(range.commonAncestorContainer)) {
        setSelection(null);
        onSelectionChange?.(null);
        return;
      }

      const selectedText = sel.toString().trim();
      
      // Ignore selections that are too short or too long
      if (selectedText.length < 3 || selectedText.length > 5000) {
        setSelection(null);
        onSelectionChange?.(null);
        return;
      }

      // Calculate character offsets relative to container
      const { startOffset, endOffset } = calculateOffsets(container, range);
      
      // Get bounding rectangle for toolbar positioning
      const rect = range.getBoundingClientRect();

      const newSelection: TextSelection = {
        text: selectedText,
        startOffset,
        endOffset,
        boundingRect: rect,
      };

      setSelection(newSelection);
      onSelectionChange?.(newSelection);
    };

    // Listen to mouseup and keyup for selection changes
    document.addEventListener('mouseup', handleSelectionChange);
    document.addEventListener('keyup', handleSelectionChange);
    document.addEventListener('selectionchange', handleSelectionChange);

    return () => {
      document.removeEventListener('mouseup', handleSelectionChange);
      document.removeEventListener('keyup', handleSelectionChange);
      document.removeEventListener('selectionchange', handleSelectionChange);
    };
  }, [containerRef, onSelectionChange]);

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
