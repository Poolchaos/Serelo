/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * Unit tests for GenerationConfigDisplay component
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { GenerationConfigDisplay } from './GenerationConfigDisplay';
import type { GenerationConfig } from '../../services/postService';

describe('GenerationConfigDisplay', () => {
  const mockConfig: GenerationConfig = {
    topic: 'AI-Powered Content Generation Best Practices',
    sourceIds: ['source-1', 'source-2', 'source-3'],
    voice: 'Professional',
    targetLength: 'feature',
    customInstructions: 'Focus on practical examples and case studies',
    targetWordCount: 2000,
    channel: 'blog',
    includeImagePlaceholder: true,
    linkAttachment: 'https://example.com/article',
    linkingConfig: {
      enableInternalLinking: true,
      enableExternalLinking: false,
      internalLinksPerK: { min: 2, max: 4 },
      externalLinksPerK: { min: 0, max: 0 },
    },
  };

  describe('Rendering', () => {
    it('should render collapsed by default', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      expect(screen.getByText('Generation Parameters')).toBeInTheDocument();
      expect(screen.queryByText('Topic')).not.toBeInTheDocument();
    });

    it('should expand when clicked', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button', { name: /Generation Parameters/i });
      fireEvent.click(button);

      expect(screen.getByText('Topic')).toBeInTheDocument();
      expect(screen.getByText(mockConfig.topic)).toBeInTheDocument();
    });

    it('should show all config fields when expanded', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      // Check all fields are displayed
      expect(screen.getByText('Topic')).toBeInTheDocument();
      expect(screen.getByText('Voice')).toBeInTheDocument();
      expect(screen.getByText('Channel')).toBeInTheDocument();
      expect(screen.getByText('Target Length')).toBeInTheDocument();
      expect(screen.getByText('Target Word Count')).toBeInTheDocument();
      expect(screen.getByText('Image Placeholder')).toBeInTheDocument();
      expect(screen.getByText('Link Attachment')).toBeInTheDocument();
      expect(screen.getByText('Sources')).toBeInTheDocument();
      expect(screen.getByText('Custom Instructions')).toBeInTheDocument();
      expect(screen.getByText('Linking Configuration')).toBeInTheDocument();
    });

    it('should format word count with commas', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.getByText('2,000 words')).toBeInTheDocument();
    });

    it('should capitalize channel name', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.getByText('Blog')).toBeInTheDocument();
    });

    it('should show source count', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.getByText('3 sources used')).toBeInTheDocument();
    });

    it('should render link attachment as clickable link', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const link = screen.getByRole('link', { name: mockConfig.linkAttachment });
      expect(link).toHaveAttribute('href', mockConfig.linkAttachment);
      expect(link).toHaveAttribute('target', '_blank');
      expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    });

    it('should show image placeholder status', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.getByText('Enabled')).toBeInTheDocument();
    });

    it('should show linking config details', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.getByText(/Internal Linking:/)).toBeInTheDocument();
      expect(screen.getByText(/External Linking:/)).toBeInTheDocument();
    });
  });

  describe('Optional Fields', () => {
    it('should not show channel if not provided', () => {
      const configWithoutChannel: GenerationConfig = {
        ...mockConfig,
        channel: undefined,
      };

      render(<GenerationConfigDisplay config={configWithoutChannel} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.queryByText('Channel')).not.toBeInTheDocument();
    });

    it('should not show target word count if not provided', () => {
      const configWithoutWordCount: GenerationConfig = {
        ...mockConfig,
        targetWordCount: undefined,
      };

      render(<GenerationConfigDisplay config={configWithoutWordCount} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.queryByText('Target Word Count')).not.toBeInTheDocument();
    });

    it('should not show link attachment if not provided', () => {
      const configWithoutLink: GenerationConfig = {
        ...mockConfig,
        linkAttachment: undefined,
      };

      render(<GenerationConfigDisplay config={configWithoutLink} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.queryByText('Link Attachment')).not.toBeInTheDocument();
    });

    it('should not show custom instructions if not provided', () => {
      const configWithoutInstructions: GenerationConfig = {
        ...mockConfig,
        customInstructions: undefined,
      };

      render(<GenerationConfigDisplay config={configWithoutInstructions} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.queryByText('Custom Instructions')).not.toBeInTheDocument();
    });

    it('should not show linking config if not provided', () => {
      const configWithoutLinking: GenerationConfig = {
        ...mockConfig,
        linkingConfig: undefined,
      };

      render(<GenerationConfigDisplay config={configWithoutLinking} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.queryByText('Linking Configuration')).not.toBeInTheDocument();
    });

    it('should show singular "source" when only one source', () => {
      const configWithOneSource: GenerationConfig = {
        ...mockConfig,
        sourceIds: ['source-1'],
      };

      render(<GenerationConfigDisplay config={configWithOneSource} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.getByText('1 source used')).toBeInTheDocument();
    });

    it('should not show sources section if no sources', () => {
      const configWithoutSources: GenerationConfig = {
        ...mockConfig,
        sourceIds: [],
      };

      render(<GenerationConfigDisplay config={configWithoutSources} />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      expect(screen.queryByText(/source/i)).not.toBeInTheDocument();
    });
  });

  describe('Interaction', () => {
    it('should toggle expansion state when clicked', () => {
      render(<GenerationConfigDisplay config={mockConfig} />);

      const button = screen.getByRole('button');

      // Initially collapsed
      expect(screen.queryByText('Topic')).not.toBeInTheDocument();

      // Click to expand
      fireEvent.click(button);
      expect(screen.getByText('Topic')).toBeInTheDocument();

      // Click to collapse
      fireEvent.click(button);
      expect(screen.queryByText('Topic')).not.toBeInTheDocument();
    });
  });
});
