/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * Unit tests for MagicEditToolbar component
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { MagicEditToolbar } from './MagicEditToolbar';
import { authService } from '../../services/authService';
import type { TextSelection } from '../../hooks/useTextSelection';

// Mock authService
vi.mock('../../services/authService', () => ({
  authService: {
    getAccessToken: vi.fn(() => 'mock-token'),
  },
}));

// Mock fetch
global.fetch = vi.fn();

// Mock createPortal to render inline instead of to body
vi.mock('react-dom', () => ({
  createPortal: (element: React.ReactNode) => element,
}));

describe('MagicEditToolbar', () => {
  const mockSelection: TextSelection = {
    text: 'Test selected text',
    startOffset: 0,
    endOffset: 18,
  };

  const mockProps = {
    selection: mockSelection,
    postId: 'test-post-id',
    bodyMd: 'Test selected text in document',
    onEditComplete: vi.fn(),
    onDismiss: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('should render toolbar when selection exists', () => {
      render(<MagicEditToolbar {...mockProps} />);

      expect(screen.getByText('Magic Edit')).toBeInTheDocument();
      expect(screen.getByText('Professional')).toBeInTheDocument();
    });

    it('should not render when selection is null', () => {
      const { container } = render(
        <MagicEditToolbar {...mockProps} selection={null} />
      );

      expect(container.firstChild).toBeNull();
    });

    it('should display selected text preview', () => {
      render(<MagicEditToolbar {...mockProps} />);

      expect(screen.getByText(/Test selected text/)).toBeInTheDocument();
    });

    it('should show all action buttons', () => {
      render(<MagicEditToolbar {...mockProps} />);

      expect(screen.getByText('Rewrite')).toBeInTheDocument();
      expect(screen.getByText('Expand')).toBeInTheDocument();
      expect(screen.getByText('Shorten')).toBeInTheDocument();
      expect(screen.getByText('Simplify')).toBeInTheDocument();
      expect(screen.getByText('Custom Command...')).toBeInTheDocument();
    });

    it('should display word and character count', () => {
      render(<MagicEditToolbar {...mockProps} />);

      // "Test selected text" = 3 words, 18 characters
      expect(screen.getByText(/3 words • 18 characters/)).toBeInTheDocument();
    });
  });

  describe('Action Buttons', () => {
    it('should call API when Rewrite is clicked', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"start"}\n\n'));
          controller.enqueue(new TextEncoder().encode('data: {"type":"chunk","content":"Improved text"}\n\n'));
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"Improved text"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      const rewriteButton = screen.getByText('Rewrite');
      fireEvent.click(rewriteButton);

      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalledWith(
          '/api/v1/posts/test-post-id/edit-selection',
          expect.objectContaining({
            method: 'POST',
            headers: expect.objectContaining({
              'Authorization': 'Bearer mock-token',
            }),
            body: expect.stringContaining('"action":"rewrite"'),
          })
        );
      });
    });

    it('should show streaming text during generation', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"chunk","content":"Streaming "}\n\n'));
          controller.enqueue(new TextEncoder().encode('data: {"type":"chunk","content":"text here"}\n\n'));
          setTimeout(() => controller.close(), 100);
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        expect(screen.getByText(/Streaming text here/)).toBeInTheDocument();
      });
    });

    it('should disable buttons during streaming', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          // Keep stream open
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        const expandButton = screen.getByText('Expand').closest('button');
        expect(expandButton).toBeDisabled();
      });
    });
  });

  describe('Preview Mode', () => {
    it('should enter preview mode after generation completes', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"Generated text here"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        expect(screen.getByText('Original:')).toBeInTheDocument();
        expect(screen.getByText('Suggested:')).toBeInTheDocument();
        expect(screen.getByText('Accept')).toBeInTheDocument();
        expect(screen.getByText('Regenerate')).toBeInTheDocument();
      });
    });

    it('should hide selected text preview in preview mode', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"New text"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      // Initially shows selected text
      expect(screen.getByText(/Selected text:/)).toBeInTheDocument();

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        // Should not show "Selected text:" label in preview mode
        expect(screen.queryByText(/Selected text:/)).not.toBeInTheDocument();
      });
    });

    it('should show Accept and Regenerate buttons in footer', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"New text"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        const acceptButton = screen.getByText('Accept');
        const regenerateButton = screen.getByText('Regenerate');

        expect(acceptButton).toBeInTheDocument();
        expect(regenerateButton).toBeInTheDocument();
      });
    });
  });

  describe('Accept Functionality', () => {
    it('should call apply-edit endpoint when Accept is clicked', async () => {
      // Mock generation
      const generateResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"New improved text"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any)
        .mockResolvedValueOnce({
          ok: true,
          body: generateResponse,
        })
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ success: true, versionNum: 1 }),
        });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        expect(screen.getByText('Accept')).toBeInTheDocument();
      });

      fireEvent.click(screen.getByText('Accept'));

      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalledWith(
          '/api/v1/posts/test-post-id/apply-edit',
          expect.objectContaining({
            method: 'POST',
            body: expect.stringContaining('"newText":"New improved text"'),
          })
        );
      });
    });

    it('should call onEditComplete after successful apply', async () => {
      const generateResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"Applied text"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any)
        .mockResolvedValueOnce({
          ok: true,
          body: generateResponse,
        })
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ success: true, versionNum: 2 }),
        });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => screen.getByText('Accept'));

      fireEvent.click(screen.getByText('Accept'));

      await waitFor(() => {
        expect(mockProps.onEditComplete).toHaveBeenCalledWith(
          'Applied text',
          2,
          expect.objectContaining({
            startOffset: 0,
            endOffset: 18,
          })
        );
      });
    });

    it('should call onDismiss after successful apply', async () => {
      const generateResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"Text"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any)
        .mockResolvedValueOnce({
          ok: true,
          body: generateResponse,
        })
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({ success: true, versionNum: 1 }),
        });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));
      await waitFor(() => screen.getByText('Accept'));
      fireEvent.click(screen.getByText('Accept'));

      await waitFor(() => {
        expect(mockProps.onDismiss).toHaveBeenCalled();
      });
    });
  });

  describe('Regenerate Functionality', () => {
    it('should regenerate when Regenerate is clicked', async () => {
      const generateResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"First generation"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: generateResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => screen.getByText('Regenerate'));

      fireEvent.click(screen.getByText('Regenerate'));

      await waitFor(() => {
        // Should call API twice (original + regenerate)
        expect(global.fetch).toHaveBeenCalledTimes(2);
      });
    });
  });

  describe('Error Handling', () => {
    it('should display error message on API failure', async () => {
      (global.fetch as any).mockResolvedValue({
        ok: false,
        status: 429,
        json: async () => ({ detail: 'Monthly post limit reached' }),
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        expect(screen.getByText(/Monthly post limit reached/)).toBeInTheDocument();
      });
    });

    it('should handle network errors gracefully', async () => {
      (global.fetch as any).mockRejectedValue(new Error('Network error'));

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Rewrite'));

      await waitFor(() => {
        expect(screen.getByText(/Edit failed/)).toBeInTheDocument();
      });
    });
  });

  describe('Close Button', () => {
    it('should call onDismiss when close button is clicked', () => {
      render(<MagicEditToolbar {...mockProps} />);

      const closeButton = screen.getByLabelText('Close');
      fireEvent.click(closeButton);

      expect(mockProps.onDismiss).toHaveBeenCalled();
    });
  });

  describe('Tone Selection', () => {
    it('should show tone dropdown when clicked', () => {
      render(<MagicEditToolbar {...mockProps} />);

      const toneButton = screen.getByText('Professional');
      fireEvent.click(toneButton);

      expect(screen.getByText('Casual')).toBeInTheDocument();
      expect(screen.getByText('Witty')).toBeInTheDocument();
      expect(screen.getByText('Technical')).toBeInTheDocument();
    });

    it('should change tone when option selected', async () => {
      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Professional'));
      fireEvent.click(screen.getByText('Casual'));

      await waitFor(() => {
        expect(screen.queryByText('Witty')).not.toBeInTheDocument();
      });
    });
  });

  describe('Custom Command', () => {
    it('should show custom input when Custom Command is clicked', () => {
      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Custom Command...'));

      expect(screen.getByPlaceholderText(/Add more examples/)).toBeInTheDocument();
    });

    it('should send custom instruction in API request', async () => {
      const mockResponse = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"type":"done","newText":"Custom result"}\n\n'));
          controller.close();
        },
      });

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockResponse,
      });

      render(<MagicEditToolbar {...mockProps} />);

      fireEvent.click(screen.getByText('Custom Command...'));

      const input = screen.getByPlaceholderText(/Add more examples/);
      fireEvent.change(input, { target: { value: 'Make it more technical' } });

      fireEvent.click(screen.getByText('Apply'));

      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalledWith(
          expect.any(String),
          expect.objectContaining({
            body: expect.stringContaining('"customInstruction":"Make it more technical"'),
          })
        );
      });
    });
  });
});
