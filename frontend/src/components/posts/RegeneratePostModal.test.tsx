/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { RegeneratePostModal } from './RegeneratePostModal';
import { GenerationConfig } from '../../services/postService';

// Mock useUserPlan hook
vi.mock('../../hooks/useUserPlan', () => ({
  useUserPlan: () => ({
    subscription: { plan_type: 'pro' },
    usage: null,
    refetch: vi.fn(),
  }),
}));

describe('RegeneratePostModal', () => {
  const mockOriginalConfig: GenerationConfig = {
    topic: 'Original Topic',
    sourceIds: ['source1', 'source2'],
    voice: 'Professional',
    customInstructions: 'Be concise',
    targetLength: 'feature',
    targetWordCount: 800,
    channel: 'blog',
    includeImagePlaceholder: true,
    linkAttachment: 'https://example.com',
  };

  const mockOnClose = vi.fn();
  const mockOnRegenerate = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders modal when open', () => {
    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    expect(screen.getByText('Regenerate Post')).toBeInTheDocument();
    expect(screen.getByText(/modify any settings below/i)).toBeInTheDocument();
  });

  it('does not render when closed', () => {
    render(
      <RegeneratePostModal
        isOpen={false}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    expect(screen.queryByText('Regenerate Post')).not.toBeInTheDocument();
  });

  it('pre-populates form with original config', () => {
    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Check text inputs
    const topicInput = screen.getByLabelText(/topic/i) as HTMLInputElement;
    expect(topicInput.value).toBe('Original Topic');

    const wordCountInput = screen.getByLabelText(/word count/i) as HTMLInputElement;
    expect(wordCountInput.value).toBe('800');

    const customInstructionsInput = screen.getByLabelText(/additional instructions/i) as HTMLTextAreaElement;
    expect(customInstructionsInput.value).toBe('Be concise');

    const linkInput = screen.getByLabelText(/link attachment/i) as HTMLInputElement;
    expect(linkInput.value).toBe('https://example.com');

    // Check checkbox
    const imageCheckbox = screen.getByLabelText(/include image placeholder/i) as HTMLInputElement;
    expect(imageCheckbox.checked).toBe(true);
  });

  it('allows editing all form fields', async () => {
    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Edit topic
    const topicInput = screen.getByLabelText(/topic/i) as HTMLInputElement;
    fireEvent.change(topicInput, { target: { value: 'New Topic' } });
    expect(topicInput.value).toBe('New Topic');

    // Edit word count
    const wordCountInput = screen.getByLabelText(/word count/i) as HTMLInputElement;
    fireEvent.change(wordCountInput, { target: { value: '1500' } });
    expect(wordCountInput.value).toBe('1500');

    // Edit custom instructions
    const customInstructionsInput = screen.getByLabelText(/additional instructions/i) as HTMLTextAreaElement;
    fireEvent.change(customInstructionsInput, { target: { value: 'New instructions' } });
    expect(customInstructionsInput.value).toBe('New instructions');

    // Toggle image placeholder
    const imageCheckbox = screen.getByLabelText(/include image placeholder/i) as HTMLInputElement;
    fireEvent.click(imageCheckbox);
    expect(imageCheckbox.checked).toBe(false);
  });

  it('calls onClose when cancel button clicked', () => {
    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    const cancelButton = screen.getByRole('button', { name: /cancel/i });
    fireEvent.click(cancelButton);

    expect(mockOnClose).toHaveBeenCalledTimes(1);
  });

  it('calls onClose when X button clicked', () => {
    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    const closeButton = screen.getByRole('button', { name: '' }); // X button has no aria-label
    fireEvent.click(closeButton);

    expect(mockOnClose).toHaveBeenCalledTimes(1);
  });

  it('submits only changed fields', async () => {
    mockOnRegenerate.mockResolvedValue(undefined);

    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Only change topic
    const topicInput = screen.getByLabelText(/topic/i) as HTMLInputElement;
    fireEvent.change(topicInput, { target: { value: 'Modified Topic' } });

    // Submit form
    const submitButton = screen.getByRole('button', { name: /regenerate/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(mockOnRegenerate).toHaveBeenCalledTimes(1);
      expect(mockOnRegenerate).toHaveBeenCalledWith({
        topic: 'Modified Topic',
      });
    });
  });

  it('submits multiple changed fields', async () => {
    mockOnRegenerate.mockResolvedValue(undefined);

    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Change multiple fields
    const topicInput = screen.getByLabelText(/topic/i) as HTMLInputElement;
    fireEvent.change(topicInput, { target: { value: 'New Topic' } });

    const wordCountInput = screen.getByLabelText(/word count/i) as HTMLInputElement;
    fireEvent.change(wordCountInput, { target: { value: '2000' } });

    const imageCheckbox = screen.getByLabelText(/include image placeholder/i) as HTMLInputElement;
    fireEvent.click(imageCheckbox); // Toggle from true to false

    // Submit form
    const submitButton = screen.getByRole('button', { name: /regenerate/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(mockOnRegenerate).toHaveBeenCalledWith({
        topic: 'New Topic',
        targetWordCount: 2000,
        includeImagePlaceholder: false,
      });
    });
  });

  it('closes modal after successful regeneration', async () => {
    mockOnRegenerate.mockResolvedValue(undefined);

    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Submit without changes
    const submitButton = screen.getByRole('button', { name: /regenerate/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(mockOnRegenerate).toHaveBeenCalledTimes(1);
      expect(mockOnClose).toHaveBeenCalledTimes(1);
    });
  });

  it('shows loading state during regeneration', async () => {
    mockOnRegenerate.mockImplementation(
      () => new Promise((resolve) => setTimeout(resolve, 100))
    );

    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    const submitButton = screen.getByRole('button', { name: /regenerate/i });
    fireEvent.click(submitButton);

    // Button should show loading state
    await waitFor(() => {
      expect(screen.getByText(/regenerating/i)).toBeInTheDocument();
    });

    // Wait for completion
    await waitFor(() => {
      expect(mockOnClose).toHaveBeenCalled();
    });
  });

  it('handles regeneration errors gracefully', async () => {
    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    mockOnRegenerate.mockRejectedValue(new Error('Regeneration failed'));

    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    const submitButton = screen.getByRole('button', { name: /regenerate/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      expect(mockOnRegenerate).toHaveBeenCalledTimes(1);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    // Modal should NOT close on error
    expect(mockOnClose).not.toHaveBeenCalled();

    consoleErrorSpy.mockRestore();
  });

  it('resets form when modal reopens with same config', () => {
    const { rerender } = render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Change topic
    const topicInput = screen.getByLabelText(/topic/i) as HTMLInputElement;
    fireEvent.change(topicInput, { target: { value: 'Changed' } });
    expect(topicInput.value).toBe('Changed');

    // Close modal
    rerender(
      <RegeneratePostModal
        isOpen={false}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Reopen modal
    rerender(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={mockOriginalConfig}
      />
    );

    // Form should reset to original
    const resetTopicInput = screen.getByLabelText(/topic/i) as HTMLInputElement;
    expect(resetTopicInput.value).toBe('Original Topic');
  });

  it('handles empty optional fields correctly', () => {
    const minimalConfig: GenerationConfig = {
      topic: 'Minimal Topic',
      sourceIds: [],
      voice: 'Professional',
      targetLength: 'feature',
      channel: 'blog',
      includeImagePlaceholder: false,
    };

    render(
      <RegeneratePostModal
        isOpen={true}
        onClose={mockOnClose}
        onRegenerate={mockOnRegenerate}
        originalConfig={minimalConfig}
      />
    );

    // Check empty fields render correctly
    const customInstructionsInput = screen.getByLabelText(/additional instructions/i) as HTMLTextAreaElement;
    expect(customInstructionsInput.value).toBe('');

    const linkInput = screen.getByLabelText(/link attachment/i) as HTMLInputElement;
    expect(linkInput.value).toBe('');

    const imageCheckbox = screen.getByLabelText(/include image placeholder/i) as HTMLInputElement;
    expect(imageCheckbox.checked).toBe(false);
  });
});
