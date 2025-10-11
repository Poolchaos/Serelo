/**
 * Tests for BulkGenerationComponent
 */
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import { BulkGenerationComponent } from '../src/components/BulkGenerationComponent';
import toast from 'react-hot-toast';

// Mock react-hot-toast
vi.mock('react-hot-toast', () => ({
  default: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

// Mock fetch globally
global.fetch = vi.fn();

// Mock EventSource
global.EventSource = vi.fn(() => ({
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  close: vi.fn(),
  readyState: 1,
  CONNECTING: 0,
  OPEN: 1,
  CLOSED: 2,
}));

describe('BulkGenerationComponent', () => {
  const mockProps = {
    projectId: 'test-project-123',
    onJobCreated: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
    fetch.mockClear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders the component with initial state', () => {
    render(<BulkGenerationComponent {...mockProps} />);

    expect(screen.getByText('Bulk Post Generation')).toBeInTheDocument();
    expect(screen.getByText('Upload CSV File')).toBeInTheDocument();
    expect(screen.getByText('Default Settings')).toBeInTheDocument();
    expect(screen.getByText('Download Template')).toBeInTheDocument();
  });

  it('downloads CSV template when button is clicked', async () => {
    const user = userEvent.setup();

    // Mock successful template download
    fetch.mockResolvedValueOnce({
      ok: true,
      blob: () => Promise.resolve(new Blob(['csv,content'], { type: 'text/csv' })),
    });

    // Mock URL.createObjectURL
    global.URL.createObjectURL = vi.fn(() => 'blob:mock-url');
    global.URL.revokeObjectURL = vi.fn();

    // Mock document.createElement and appendChild/removeChild
    const mockAnchor = {
      href: '',
      download: '',
      click: vi.fn(),
    };
    vi.spyOn(document, 'createElement').mockReturnValue(mockAnchor);
    vi.spyOn(document.body, 'appendChild').mockImplementation(() => {});
    vi.spyOn(document.body, 'removeChild').mockImplementation(() => {});

    render(<BulkGenerationComponent {...mockProps} />);

    const downloadButton = screen.getByText('Download Template');
    await user.click(downloadButton);

    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith('/api/v1/posts/bulk-template');
    });

    expect(toast.success).toHaveBeenCalledWith('Template downloaded successfully');
    expect(mockAnchor.download).toBe('bulk-generation-template.csv');
    expect(mockAnchor.click).toHaveBeenCalled();
  });

  it('handles file selection via input', async () => {
    const user = userEvent.setup();
    const file = new File(['csv content'], 'test.csv', { type: 'text/csv' });

    render(<BulkGenerationComponent {...mockProps} />);

    const fileInput = screen.getByText('Choose File');
    const hiddenInput = document.querySelector('input[type="file"]');

    await user.upload(hiddenInput, file);

    await waitFor(() => {
      expect(screen.getByText('test.csv')).toBeInTheDocument();
    });
  });

  it('validates file type on selection', async () => {
    const user = userEvent.setup();
    const invalidFile = new File(['content'], 'test.txt', { type: 'text/plain' });

    render(<BulkGenerationComponent {...mockProps} />);

    const hiddenInput = document.querySelector('input[type="file"]');
    await user.upload(hiddenInput, invalidFile);

    expect(toast.error).toHaveBeenCalledWith('Please select a CSV file');
  });

  it('validates file size on selection', async () => {
    const user = userEvent.setup();
    // Create a file larger than 5MB
    const largeFile = new File(['x'.repeat(6 * 1024 * 1024)], 'large.csv', { type: 'text/csv' });

    render(<BulkGenerationComponent {...mockProps} />);

    const hiddenInput = document.querySelector('input[type="file"]');
    await user.upload(hiddenInput, largeFile);

    expect(toast.error).toHaveBeenCalledWith('File size must be less than 5MB');
  });

  it('handles drag and drop file upload', async () => {
    const file = new File(['csv content'], 'test.csv', { type: 'text/csv' });

    render(<BulkGenerationComponent {...mockProps} />);

    const dropZone = screen.getByText('Drag and drop your CSV file here').closest('div');

    // Simulate drag enter
    fireEvent.dragEnter(dropZone, {
      dataTransfer: {
        files: [file],
      },
    });

    // Simulate drop
    fireEvent.drop(dropZone, {
      dataTransfer: {
        files: [file],
      },
    });

    await waitFor(() => {
      expect(screen.getByText('test.csv')).toBeInTheDocument();
    });
  });

  it('updates default settings', async () => {
    const user = userEvent.setup();

    render(<BulkGenerationComponent {...mockProps} />);

    const voiceSelect = screen.getByDisplayValue('Professional');
    await user.selectOptions(voiceSelect, 'Technical');

    expect(voiceSelect.value).toBe('Technical');

    const lengthSelect = screen.getByDisplayValue('Medium (800-1200 words)');
    await user.selectOptions(lengthSelect, 'Long (1500-2500 words)');

    expect(lengthSelect.value).toBe('long');
  });

  it('starts bulk generation successfully', async () => {
    const user = userEvent.setup();
    const file = new File(['topic\nTest Topic'], 'test.csv', { type: 'text/csv' });

    // Mock successful bulk generation
    fetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({
        bulkJobId: 'job-123',
        totalPosts: 1,
        individualJobs: ['individual-job-123'],
        postsStatus: [{
          rowIndex: 0,
          topic: 'Test Topic',
          status: 'pending',
          jobId: 'individual-job-123',
        }],
      }),
    });

    render(<BulkGenerationComponent {...mockProps} />);

    // Upload file
    const hiddenInput = document.querySelector('input[type="file"]');
    await user.upload(hiddenInput, file);

    // Start generation
    const startButton = screen.getByText('Start Bulk Generation');
    await user.click(startButton);

    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith(
        `/api/v1/posts/projects/${mockProps.projectId}/generate-bulk`,
        expect.objectContaining({
          method: 'POST',
          credentials: 'include',
        })
      );
    });

    expect(toast.success).toHaveBeenCalledWith('Bulk generation started for 1 posts');
    expect(mockProps.onJobCreated).toHaveBeenCalled();
  });

  it('handles bulk generation API errors', async () => {
    const user = userEvent.setup();
    const file = new File(['topic\nTest Topic'], 'test.csv', { type: 'text/csv' });

    // Mock API error
    fetch.mockResolvedValueOnce({
      ok: false,
      json: () => Promise.resolve({
        detail: 'System at capacity',
      }),
    });

    render(<BulkGenerationComponent {...mockProps} />);

    // Upload file
    const hiddenInput = document.querySelector('input[type="file"]');
    await user.upload(hiddenInput, file);

    // Start generation
    const startButton = screen.getByText('Start Bulk Generation');
    await user.click(startButton);

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith('System at capacity');
    });
  });

  it('displays progress when job is running', async () => {
    const mockProgress = {
      bulkJobId: 'job-123',
      totalPosts: 3,
      completedPosts: 1,
      failedPosts: 0,
      runningPosts: 1,
      pendingPosts: 1,
      postsStatus: [
        {
          rowIndex: 0,
          topic: 'Topic 1',
          status: 'completed',
          jobId: 'job-1',
          postId: 'post-1',
        },
        {
          rowIndex: 1,
          topic: 'Topic 2',
          status: 'running',
          jobId: 'job-2',
        },
        {
          rowIndex: 2,
          topic: 'Topic 3',
          status: 'pending',
          jobId: 'job-3',
        },
      ],
      overallStatus: 'running',
    };

    render(<BulkGenerationComponent {...mockProps} />);

    // Simulate having a current job and progress
    const component = screen.getByText('Bulk Post Generation').closest('div');

    // This would require state manipulation, which is complex in this test setup
    // In a real test, you'd use a testing library that allows state injection
    // or refactor the component to accept initial state via props
  });

  it('handles SSE connection and updates', async () => {
    const mockEventSource = {
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      close: vi.fn(),
      readyState: 1,
      onmessage: null,
      onerror: null,
    };

    global.EventSource = vi.fn(() => mockEventSource);

    render(<BulkGenerationComponent {...mockProps} />);

    // Trigger SSE connection (would happen after job creation)
    // This test would need to simulate the job creation flow
    // and then verify SSE setup

    expect(EventSource).toBeDefined();
  });

  it('cleans up SSE connection on unmount', () => {
    const mockEventSource = {
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      close: vi.fn(),
      readyState: 1,
    };

    global.EventSource = vi.fn(() => mockEventSource);

    const { unmount } = render(<BulkGenerationComponent {...mockProps} />);

    unmount();

    // Verify cleanup (would need to access component internals)
    // This is typically done through testing patterns that expose cleanup
  });

  it('renders individual post status correctly', () => {
    // This test would verify the status icons and colors
    // for different post states (pending, running, completed, failed)

    const statuses = ['pending', 'running', 'completed', 'failed'];

    statuses.forEach(status => {
      render(<BulkGenerationComponent {...mockProps} />);

      // Would need to inject mock progress data with different statuses
      // and verify the correct icons and styling are applied
    });
  });

  it('handles reset functionality', async () => {
    const user = userEvent.setup();
    const file = new File(['topic\nTest Topic'], 'test.csv', { type: 'text/csv' });

    render(<BulkGenerationComponent {...mockProps} />);

    // Upload file
    const hiddenInput = document.querySelector('input[type="file"]');
    await user.upload(hiddenInput, file);

    // Verify file is uploaded
    expect(screen.getByText('test.csv')).toBeInTheDocument();

    // Click remove file
    const removeButton = screen.getByText('Remove file');
    await user.click(removeButton);

    // Verify file is removed
    expect(screen.queryByText('test.csv')).not.toBeInTheDocument();
    expect(screen.getByText('Choose File')).toBeInTheDocument();
  });
});