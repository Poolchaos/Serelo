/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, useRef } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import jsPDF from 'jspdf';
import { Document, Paragraph, TextRun, HeadingLevel, Packer } from 'docx';
import {
  Copy,
  Check,
  Download,
  ChevronDown,
  FileText,
  Globe,
  FileCode,
  Code2,
  ArrowLeft,
  FileType,
  FileSpreadsheet,
  Send,
  History,
  RefreshCw,
} from 'lucide-react';
import { postService, Post } from '../services/postService';
import PublisherModal, { PublishData } from '../components/social/PublisherModal';
import PublishToWordPressModal from '../components/wordpress/PublishToWordPressModal';
import { createScheduledPost } from '../services/scheduledPostService';
import { SEOAnalysisPanel } from '../components/seo/SEOAnalysisPanel';
import { PremiumSEOAuditButton } from '../components/seo/PremiumSEOAuditButton';
import { SEOMetadataEditor } from '../components/seo/SEOMetadataEditor';
import { MagicEditToolbar } from '../components/posts/MagicEditToolbar';
import { VersionHistoryPanel } from '../components/posts/VersionHistoryPanel';
import { NeedsInputBanner } from '../components/posts/NeedsInputBanner';
import { NeedsInputList } from '../components/posts/NeedsInputList';
import { BriefFirstBanner } from '../components/posts/BriefFirstBanner';
import { GenerationConfigDisplay } from '../components/posts/GenerationConfigDisplay';
import { RegeneratePostModal } from '../components/posts/RegeneratePostModal';
import { LinkHealthPanel } from '../components/posts/LinkHealthPanel';
import { BrokenLinkIndicator } from '../components/posts/BrokenLinkIndicator';
import { PostLinkHealth, LinkValidationResult } from '../services/linkService';
import { useTextSelection } from '../hooks/useTextSelection';
import { useFeatureAccess, Feature } from '../hooks/useFeatureAccess';
import { useUserPlan } from '../hooks/useUserPlan';
import { UpgradePrompt } from '../components/common/UpgradePrompt';
import { GenerationLoader } from '../components/common/GenerationLoader';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'PostDetailPage' });

export function PostDetailPage() {
  const { postId } = useParams<{ postId: string }>();
  const navigate = useNavigate();
  const canRegenerate = useFeatureAccess(Feature.POST_REGENERATION);
  const { subscription } = useUserPlan();
  const [post, setPost] = useState<Post | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const [viewMode, setViewMode] = useState<'rendered' | 'markdown'>('rendered');
  const [showPublisherModal, setShowPublisherModal] = useState(false);
  const [showWordPressModal, setShowWordPressModal] = useState(false);
  const [showVersionHistory, setShowVersionHistory] = useState(false);
  const [showRegenerateModal, setShowRegenerateModal] = useState(false);
  const [currentVersionNum, setCurrentVersionNum] = useState<number | undefined>();

  // Regeneration state
  const [regenerating, setRegenerating] = useState(false);
  const [regenerationProgress, setRegenerationProgress] = useState(0);
  const [regenerationMessage, setRegenerationMessage] = useState('');
  const [regenerationStartTime, setRegenerationStartTime] = useState<Date | null>(null);

  // Link health state
  const [linkHealth, setLinkHealth] = useState<PostLinkHealth | null>(null);

  // Magic Edit integration
  const contentRef = useRef<HTMLDivElement>(null);
  const selection = useTextSelection(contentRef);

  log.debug('Component render, selection state', {
    hasSelection: !!selection,
    selectionPreview: selection?.text.substring(0, 30)
  });

  // Debug: Log when selection changes
  useEffect(() => {
    log.debug('Selection changed', {
      hasSelection: !!selection,
      selectionPreview: selection?.text.substring(0, 50)
    });
  }, [selection]);

  useEffect(() => {
    if (postId) {
      loadPost();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [postId]);

  const loadPost = async () => {
    if (!postId) return;

    try {
      setLoading(true);
      setError('');
      const data = await postService.getPost(postId);

      // Clean up markdown content: remove code fences if present
      if (data.bodyMd) {
        // Remove ```markdown at start and ``` at end of each section
        data.bodyMd = data.bodyMd
          .replace(/```markdown\n/g, '')
          .replace(/\n```\n/g, '\n\n')
          .replace(/\n```$/g, '')
          .replace(/^```markdown\n/g, '')
          .trim();
      }

      setPost(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load post');
    } finally {
      setLoading(false);
    }
  };

  // Magic Edit handlers
  const handleEditComplete = async (
    _newText: string,
    versionNum: number,
    replacementInfo: { startOffset: number; endOffset: number }
  ) => {
    toast.success('Content updated!');
    setCurrentVersionNum(versionNum);

    // Reload post to get updated content
    await loadPost();

    // Clear selection
    window.getSelection()?.removeAllRanges();

    // Scroll to and highlight the replaced text
    setTimeout(() => {
      highlightReplacedText(replacementInfo.startOffset, replacementInfo.endOffset);
    }, 100); // Small delay to ensure content is rendered
  };

  const handleVersionRestore = async (newVersionNum: number) => {
    toast.success(`Restored to version ${newVersionNum}`);
    setCurrentVersionNum(newVersionNum);
    await loadPost();
    setShowVersionHistory(false);
  };

  const handleDismissToolbar = () => {
    log.debug('handleDismissToolbar called');
    const selection = window.getSelection();
    log.debug('Current selection', { selectionPreview: selection?.toString().substring(0, 30) });
    selection?.removeAllRanges();
    log.debug('Selection cleared');

    // Force a small delay to ensure selection is cleared and detected
    setTimeout(() => {
      log.debug('Forcing selection check after delay');
      const sel = window.getSelection();
      log.debug('Selection after delay', { selection: sel?.toString() });
    }, 10);
  };

  const highlightReplacedText = (startOffset: number, endOffset: number) => {
    const container = contentRef.current;
    if (!container) {
      log.debug('No container ref for highlighting');
      return;
    }

    try {
      // Find the text nodes and create a range for the replaced text
      const range = document.createRange();
      const walker = document.createTreeWalker(
        container,
        NodeFilter.SHOW_TEXT,
        null
      );

      let charCount = 0;
      let startNode: Node | null = null;
      let startNodeOffset = 0;
      let endNode: Node | null = null;
      let endNodeOffset = 0;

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

        // Scroll into view smoothly
        const rects = range.getClientRects();
        if (rects.length > 0) {
          const firstRect = rects[0];
          const scrollY = window.scrollY || window.pageYOffset;
          const targetY = firstRect.top + scrollY - window.innerHeight / 3; // Position 1/3 from top

          window.scrollTo({
            top: Math.max(0, targetY),
            behavior: 'smooth'
          });
        }

        // Create visual highlight by wrapping in a span with animation
        const span = document.createElement('span');
        span.className = 'magic-edit-highlight';
        span.style.cssText = `
          background: linear-gradient(120deg, #84fab0 0%, #8fd3f4 100%);
          animation: magic-edit-pulse 2s ease-in-out;
          transition: background 0.3s ease;
          padding: 2px 0;
          border-radius: 2px;
        `;

        // Add keyframe animation
        if (!document.getElementById('magic-edit-animation')) {
          const style = document.createElement('style');
          style.id = 'magic-edit-animation';
          style.textContent = `
            @keyframes magic-edit-pulse {
              0%, 100% { background: transparent; }
              10%, 90% { background: linear-gradient(120deg, #84fab0 0%, #8fd3f4 100%); }
              50% { background: linear-gradient(120deg, #ffeaa7 0%, #fab1a0 100%); }
            }
          `;
          document.head.appendChild(style);
        }

        try {
          range.surroundContents(span);

          // Remove highlight after animation completes
          setTimeout(() => {
            const parent = span.parentNode;
            if (parent) {
              while (span.firstChild) {
                parent.insertBefore(span.firstChild, span);
              }
              parent.removeChild(span);
            }
          }, 2500);

          log.debug('Highlighted replaced text', { startOffset, endOffset });
        } catch (error) {
          // If surroundContents fails (crossing element boundaries), fall back to selection
          log.debug('Using selection fallback for highlighting');
          const selection = window.getSelection();
          if (selection) {
            selection.removeAllRanges();
            selection.addRange(range);

            setTimeout(() => {
              selection.removeAllRanges();
            }, 2000);
          }
        }
      } else {
        log.debug('Could not find text nodes for highlight');
      }
    } catch (error) {
      log.error('Error highlighting text', { error });
    }
  };

  const handleCopyContent = () => {
    if (post && post.bodyMd) {
      navigator.clipboard.writeText(post.bodyMd);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleDownloadMarkdown = () => {
    if (post && post.bodyMd) {
      const blob = new Blob([post.bodyMd], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${post.slug || 'post'}.md`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  };

  const handleDownloadHTML = () => {
    if (post && post.bodyMd) {
      // Convert markdown to basic HTML
      const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>${post.title || 'Untitled Post'}</title>
    <meta name="description" content="${post.metaDescription || ''}">
    ${post.keywords ? `<meta name="keywords" content="${post.keywords.join(', ')}">` : ''}
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 2rem;
            color: #333;
        }
        h1, h2, h3 { margin-top: 2rem; margin-bottom: 1rem; }
        h1 { font-size: 2.5rem; }
        h2 { font-size: 2rem; }
        h3 { font-size: 1.5rem; }
        p { margin-bottom: 1rem; }
        code { background: #f4f4f4; padding: 0.2rem 0.4rem; border-radius: 3px; }
        pre { background: #f4f4f4; padding: 1rem; border-radius: 5px; overflow-x: auto; }
    </style>
</head>
<body>
    <article>
        <h1>${post.title || 'Untitled Post'}</h1>
        <div class="content">
${post.bodyMd.split('\n').map(line => {
  if (line.startsWith('# ')) return `<h1>${line.substring(2)}</h1>`;
  if (line.startsWith('## ')) return `<h2>${line.substring(3)}</h2>`;
  if (line.startsWith('### ')) return `<h3>${line.substring(4)}</h3>`;
  if (line.trim() === '') return '<br>';
  return `<p>${line}</p>`;
}).join('\n')}
        </div>
    </article>
</body>
</html>`;

      const blob = new Blob([htmlContent], { type: 'text/html' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${post.slug || 'post'}.html`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  };

  const handleDownloadTXT = () => {
    if (post && post.bodyMd) {
      // Strip markdown formatting for plain text
      const plainText = post.bodyMd
        .replace(/^#{1,6}\s+/gm, '') // Remove markdown headers
        .replace(/\*\*/g, '') // Remove bold
        .replace(/\*/g, '') // Remove italic
        .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1') // Remove links, keep text
        .replace(/`/g, ''); // Remove code backticks

      const blob = new Blob([plainText], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${post.slug || 'post'}.txt`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  };

  const handleCopyHTML = () => {
    if (post && post.bodyMd) {
      // Simple markdown to HTML conversion for copying
      const htmlContent = post.bodyMd
        .split('\n')
        .map(line => {
          if (line.startsWith('# ')) return `<h1>${line.substring(2)}</h1>`;
          if (line.startsWith('## ')) return `<h2>${line.substring(3)}</h2>`;
          if (line.startsWith('### ')) return `<h3>${line.substring(4)}</h3>`;
          if (line.trim() === '') return '';
          return `<p>${line}</p>`;
        })
        .join('\n');

      navigator.clipboard.writeText(htmlContent);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleDownloadPDF = () => {
    if (!post || !post.bodyMd) return;

    const doc = new jsPDF();
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const margin = 20;
    const maxLineWidth = pageWidth - (margin * 2);
    let yPosition = margin;

    // Helper function to add text with word wrapping
    const addText = (text: string, fontSize: number, fontStyle: 'normal' | 'bold' = 'normal', lineHeight: number = 7) => {
      doc.setFontSize(fontSize);
      doc.setFont('helvetica', fontStyle);

      const lines = doc.splitTextToSize(text, maxLineWidth);

      for (const line of lines) {
        // Check if we need a new page
        if (yPosition + lineHeight > pageHeight - margin) {
          doc.addPage();
          yPosition = margin;
        }

        doc.text(line, margin, yPosition);
        yPosition += lineHeight;
      }
    };

    // Add title
    addText(post.title || 'Untitled Post', 20, 'bold', 10);
    yPosition += 5;

    // Add metadata
    doc.setFontSize(10);
    doc.setTextColor(100, 100, 100);
    doc.text(`Created: ${new Date(post.createdAt).toLocaleDateString()}`, margin, yPosition);
    yPosition += 6;

    if (post.wordCount > 0) {
      doc.text(`Word Count: ${post.wordCount}`, margin, yPosition);
      yPosition += 6;
    }

    if (post.metaDescription) {
      doc.text('Description:', margin, yPosition);
      yPosition += 5;
      doc.setTextColor(80, 80, 80);
      addText(post.metaDescription, 9, 'normal', 5);
      yPosition += 5;
    }

    // Add separator
    yPosition += 5;
    doc.setDrawColor(200, 200, 200);
    doc.line(margin, yPosition, pageWidth - margin, yPosition);
    yPosition += 10;

    // Reset text color for content
    doc.setTextColor(0, 0, 0);

    // Process markdown content
    const lines = post.bodyMd.split('\n');

    for (const line of lines) {
      if (line.trim() === '') {
        yPosition += 4;
        continue;
      }

      // Headers
      if (line.startsWith('### ')) {
        yPosition += 5;
        addText(line.substring(4), 14, 'bold', 8);
        yPosition += 2;
      } else if (line.startsWith('## ')) {
        yPosition += 7;
        addText(line.substring(3), 16, 'bold', 9);
        yPosition += 3;
      } else if (line.startsWith('# ')) {
        yPosition += 10;
        addText(line.substring(2), 18, 'bold', 10);
        yPosition += 5;
      } else {
        // Regular paragraph text
        // Strip markdown formatting for PDF
        const cleanText = line
          .replace(/\*\*([^*]+)\*\*/g, '$1') // Remove bold
          .replace(/\*([^*]+)\*/g, '$1') // Remove italic
          .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1') // Remove links, keep text
          .replace(/`([^`]+)`/g, '$1'); // Remove code backticks

        addText(cleanText, 11, 'normal', 6);
      }
    }

    // Save the PDF
    doc.save(`${post.slug || 'post'}.pdf`);
  };

  const handleDownloadDOCX = async () => {
    if (!post || !post.bodyMd) return;

    const children: Paragraph[] = [];

    // Add title
    children.push(
      new Paragraph({
        text: post.title || 'Untitled Post',
        heading: HeadingLevel.HEADING_1,
        spacing: { after: 200 }
      })
    );

    // Add metadata
    const metadataText = [
      `Created: ${new Date(post.createdAt).toLocaleDateString()}`,
      post.wordCount > 0 ? `Word Count: ${post.wordCount}` : null,
    ].filter(Boolean).join(' | ');

    children.push(
      new Paragraph({
        children: [
          new TextRun({
            text: metadataText,
            size: 20,
            color: '666666'
          })
        ],
        spacing: { after: 100 }
      })
    );

    // Add meta description if exists
    if (post.metaDescription) {
      children.push(
        new Paragraph({
          children: [
            new TextRun({
              text: 'Description: ',
              bold: true,
              size: 22
            }),
            new TextRun({
              text: post.metaDescription,
              size: 22,
              color: '555555'
            })
          ],
          spacing: { after: 200 }
        })
      );
    }

    // Add separator (empty paragraph with border)
    children.push(
      new Paragraph({
        text: '',
        spacing: { after: 200 },
        border: {
          bottom: {
            color: 'CCCCCC',
            space: 1,
            style: 'single',
            size: 6
          }
        }
      })
    );

    // Process markdown content
    const lines = post.bodyMd.split('\n');

    for (const line of lines) {
      if (line.trim() === '') {
        children.push(new Paragraph({ text: '' }));
        continue;
      }

      // Headers
      if (line.startsWith('### ')) {
        children.push(
          new Paragraph({
            text: line.substring(4),
            heading: HeadingLevel.HEADING_3,
            spacing: { before: 200, after: 100 }
          })
        );
      } else if (line.startsWith('## ')) {
        children.push(
          new Paragraph({
            text: line.substring(3),
            heading: HeadingLevel.HEADING_2,
            spacing: { before: 300, after: 150 }
          })
        );
      } else if (line.startsWith('# ')) {
        children.push(
          new Paragraph({
            text: line.substring(2),
            heading: HeadingLevel.HEADING_1,
            spacing: { before: 400, after: 200 }
          })
        );
      } else {
        // Regular paragraph - handle bold and italic markdown
        const textRuns: TextRun[] = [];
        let remainingText = line;

        // Simple parser for bold (**text**) and italic (*text*)
        while (remainingText.length > 0) {
          const boldMatch = remainingText.match(/\*\*([^*]+)\*\*/);
          const italicMatch = remainingText.match(/(?<!\*)\*(?!\*)([^*]+)\*(?!\*)/);
          const linkMatch = remainingText.match(/\[([^\]]+)\]\([^)]+\)/);
          const codeMatch = remainingText.match(/`([^`]+)`/);

          // Find the earliest match
          const matches = [
            { type: 'bold', match: boldMatch, index: boldMatch?.index ?? Infinity },
            { type: 'italic', match: italicMatch, index: italicMatch?.index ?? Infinity },
            { type: 'link', match: linkMatch, index: linkMatch?.index ?? Infinity },
            { type: 'code', match: codeMatch, index: codeMatch?.index ?? Infinity }
          ];

          const earliest = matches.reduce((prev, curr) =>
            curr.index < prev.index ? curr : prev
          );

          if (earliest.index === Infinity) {
            // No more special formatting
            if (remainingText.length > 0) {
              textRuns.push(new TextRun({ text: remainingText }));
            }
            break;
          }

          // Add text before the match
          if (earliest.index > 0) {
            textRuns.push(new TextRun({ text: remainingText.substring(0, earliest.index) }));
          }

          // Add formatted text
          if (earliest.type === 'bold' && earliest.match) {
            textRuns.push(new TextRun({ text: earliest.match[1], bold: true }));
            remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
          } else if (earliest.type === 'italic' && earliest.match) {
            textRuns.push(new TextRun({ text: earliest.match[1], italics: true }));
            remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
          } else if (earliest.type === 'link' && earliest.match) {
            textRuns.push(new TextRun({ text: earliest.match[1], color: '0000FF', underline: {} }));
            remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
          } else if (earliest.type === 'code' && earliest.match) {
            textRuns.push(new TextRun({
              text: earliest.match[1],
              font: 'Courier New',
              shading: { fill: 'F4F4F4' }
            }));
            remainingText = remainingText.substring(earliest.index + earliest.match[0].length);
          }
        }

        children.push(
          new Paragraph({
            children: textRuns.length > 0 ? textRuns : [new TextRun({ text: line })],
            spacing: { after: 120 }
          })
        );
      }
    }

    // Create document
    const doc = new Document({
      sections: [{
        properties: {},
        children: children
      }]
    });

    // Generate and download
    const blob = await Packer.toBlob(doc);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${post.slug || 'post'}.docx`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handlePublish = async (publishData: PublishData) => {
    try {
      // Create scheduled post
      await createScheduledPost({
        content: publishData.content,
        postId: postId,
        profileId: publishData.profileId,
        accountIds: publishData.accountIds,
        scheduledFor: publishData.scheduledFor || new Date().toISOString(),
      });

      if (publishData.publishNow) {
        toast.success('Publishing to selected accounts...');
        // Navigate to calendar to see status
        setTimeout(() => {
          navigate('/calendar');
        }, 1500);
      } else {
        toast.success('Post scheduled successfully!');
        // Navigate to calendar
        setTimeout(() => {
          navigate('/calendar');
        }, 1500);
      }
    } catch (error) {
      log.error('Error publishing post', { error });
      throw error; // Let PublisherModal handle the error display
    }
  };

  const handleResolveMarker = async (markerIndex: number) => {
    if (!postId) return;

    try {
      const updatedPost = await postService.resolveNeedsInputMarker(postId, markerIndex);
      setPost(updatedPost);
      toast.success('Marker resolved successfully');
    } catch (error) {
      log.error('Error resolving marker', { error, markerIndex });
      toast.error('Failed to resolve marker');
    }
  };

  const handleRegenerate = async (modifiedConfig: Partial<Post['generationConfig']>) => {
    if (!postId) return;

    try {
      setRegenerating(true);
      setRegenerationStartTime(new Date());
      setRegenerationProgress(0);
      setRegenerationMessage('Starting regeneration...');

      const { jobId, postId: newPostId } = await postService.regeneratePost(postId, modifiedConfig);

      setRegenerationMessage('Regenerating post with new settings...');

      // Poll for completion with progress updates (5 minute timeout)
      await postService.pollJobStatus(
        jobId,
        (progress) => {
          const percentage = progress * 100;
          setRegenerationProgress(percentage);

          // Generate message based on progress
          if (percentage < 20) {
            setRegenerationMessage('Analyzing content...');
          } else if (percentage < 50) {
            setRegenerationMessage('Generating new version...');
          } else if (percentage < 80) {
            setRegenerationMessage('Refining output...');
          } else {
            setRegenerationMessage('Finalizing post...');
          }
        },
        150, // maxAttempts: 150 attempts × 2s = 5 minutes
        2000 // intervalMs: 2 seconds
      );

      setRegenerationMessage('Regeneration complete! Redirecting...');
      setRegenerationProgress(100);
      toast.success('Post regenerated successfully!');

      // Navigate to the new post
      setTimeout(() => {
        navigate(`/posts/${newPostId}`);
        // Reset state
        setRegenerating(false);
        setRegenerationProgress(0);
        setRegenerationMessage('');
        setRegenerationStartTime(null);
      }, 1000);
    } catch (error) {
      log.error('Error regenerating post', { error });
      toast.error('Failed to regenerate post');
      setRegenerating(false);
      setRegenerationProgress(0);
      setRegenerationMessage('');
      setRegenerationStartTime(null);
      throw error;
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-neutral-50 dark:bg-neutral-900 flex items-center justify-center">
        <p className="text-neutral-600 dark:text-neutral-400">Loading post...</p>
      </div>
    );
  }

  if (error || !post) {
    return (
      <div className="min-h-screen bg-neutral-50 dark:bg-neutral-900 flex items-center justify-center">
        <div className="text-center">
          <p className="error-text mb-4">{error || 'Post not found'}</p>
          <Link to="/dashboard" className="btn btn-primary flex items-center justify-center gap-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-neutral-50 dark:bg-neutral-900">
      {/* Navigation Bar */}
      <nav className="bg-white dark:bg-neutral-800 shadow-sm border-b border-neutral-200 dark:border-neutral-700">
        <div className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8">
          <div className="flex justify-between h-14 sm:h-16">
            <div className="flex items-center min-w-0">
              <Link to={`/projects/${post.projectId}`} className="text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300 mr-2 sm:mr-4 flex items-center gap-1 sm:gap-2 flex-shrink-0">
                <ArrowLeft className="w-4 h-4" />
                <span className="hidden sm:inline">Back to Project</span>
                <span className="sm:hidden text-sm">Back</span>
              </Link>
              <h1 className="text-base sm:text-xl font-bold text-neutral-900 dark:text-white truncate">Post Details</h1>
            </div>
            <div className="flex items-center gap-1 sm:gap-2 md:gap-3">
              {/* View Mode Toggle - Hidden on mobile and tablet */}
              <div className="hidden lg:flex rounded-lg border border-neutral-300 dark:border-neutral-600 overflow-hidden">
                <button
                  onClick={() => setViewMode('rendered')}
                  className={`px-3 py-1.5 text-sm font-medium transition-colors ${
                    viewMode === 'rendered'
                      ? 'bg-primary-600 text-white dark:bg-primary-500'
                      : 'bg-white dark:bg-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-50 dark:hover:bg-neutral-600'
                  }`}
                >
                  Rendered
                </button>
                <button
                  onClick={() => setViewMode('markdown')}
                  className={`px-3 py-1.5 text-sm font-medium transition-colors ${
                    viewMode === 'markdown'
                      ? 'bg-primary-600 text-white dark:bg-primary-500'
                      : 'bg-white dark:bg-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-50 dark:hover:bg-neutral-600'
                  }`}
                >
                  Markdown
                </button>
              </div>

              {/* Publish Button */}
              <button
                onClick={() => setShowPublisherModal(true)}
                className="btn btn-primary flex items-center gap-1.5 text-sm px-2.5 py-1.5 sm:px-3 sm:py-2"
                title="Publish to social media"
              >
                <Send className="w-4 h-4" />
                <span className="hidden md:inline">Publish</span>
              </button>

              {/* WordPress Publish Button */}
              <button
                onClick={() => setShowWordPressModal(true)}
                className="btn btn-secondary flex items-center gap-1.5 text-sm px-2.5 py-1.5 sm:px-3 sm:py-2"
                title="Publish to WordPress"
                data-testid="wordpress-publish-button"
              >
                <Globe className="w-4 h-4" />
                <span className="hidden md:inline">WordPress</span>
              </button>

              {/* Regenerate Button - Shows upgrade prompt for FREE users */}
              {post.generationConfig && (
                <button
                  onClick={() => setShowRegenerateModal(true)}
                  className="hidden lg:flex btn btn-secondary items-center gap-1.5 text-sm px-3 py-2"
                  title="Regenerate with modified settings"
                >
                  <RefreshCw className="w-4 h-4" />
                  Regenerate
                </button>
              )}

              {/* Version History Button - Shows upgrade prompt for FREE users */}
              <button
                data-testid="versions-button"
                onClick={() => setShowVersionHistory(true)}
                className="hidden sm:flex btn btn-secondary items-center gap-1.5 text-sm px-2.5 py-1.5 sm:px-3 sm:py-2"
                title="View version history"
                aria-label="View version history"
              >
                <History className="w-4 h-4" />
                <span className="hidden md:inline">Versions</span>
              </button>

              {/* Export Dropdown */}
              <div className="relative group">
                <button className="btn btn-primary flex items-center gap-1.5 text-sm px-2.5 py-1.5 sm:px-3 sm:py-2">
                  <Download className="w-4 h-4" />
                  <span className="hidden sm:inline">Export</span>
                  <ChevronDown className="w-3 h-3 sm:w-4 sm:h-4" />
                </button>

                {/* Dropdown Menu */}
                <div className="absolute right-0 mt-2 w-56 bg-white dark:bg-neutral-800 rounded-lg shadow-lg border border-neutral-200 dark:border-neutral-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-10">
                  <div className="py-2">
                    <button
                      onClick={handleDownloadMarkdown}
                      className="w-full text-left px-4 py-2 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-3"
                    >
                      <FileText className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
                      <div>
                        <div className="font-medium text-neutral-900 dark:text-white">Markdown (.md)</div>
                        <div className="text-xs text-neutral-500 dark:text-neutral-400">GitHub, Dev.to, etc.</div>
                      </div>
                    </button>

                    <button
                      onClick={handleDownloadHTML}
                      className="w-full text-left px-4 py-2 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-3"
                    >
                      <Globe className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
                      <div>
                        <div className="font-medium text-neutral-900 dark:text-white">HTML (.html)</div>
                        <div className="text-xs text-neutral-500 dark:text-neutral-400">Standalone webpage</div>
                      </div>
                    </button>

                    <button
                      onClick={handleDownloadTXT}
                      className="w-full text-left px-4 py-2 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-3"
                    >
                      <FileCode className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
                      <div>
                        <div className="font-medium text-neutral-900 dark:text-white">Plain Text (.txt)</div>
                        <div className="text-xs text-neutral-500 dark:text-neutral-400">No formatting</div>
                      </div>
                    </button>

                    <div className="border-t border-neutral-200 dark:border-neutral-700 my-2"></div>

                    <button
                      onClick={handleCopyHTML}
                      className="w-full text-left px-4 py-2 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-3"
                    >
                      <Code2 className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
                      <div>
                        <div className="font-medium text-neutral-900 dark:text-white">Copy as HTML</div>
                        <div className="text-xs text-neutral-500 dark:text-neutral-400">For rich editors</div>
                      </div>
                    </button>

                    <div className="border-t border-neutral-200 dark:border-neutral-700 my-2"></div>

                    <button
                      onClick={handleDownloadPDF}
                      className="w-full text-left px-4 py-2 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-3"
                    >
                      <FileType className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
                      <div>
                        <div className="font-medium text-neutral-900 dark:text-white">PDF (.pdf)</div>
                        <div className="text-xs text-neutral-500 dark:text-neutral-400">Portable document</div>
                      </div>
                    </button>

                    <button
                      onClick={handleDownloadDOCX}
                      className="w-full text-left px-4 py-2 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-3"
                    >
                      <FileSpreadsheet className="w-5 h-5 text-neutral-600 dark:text-neutral-400" />
                      <div>
                        <div className="font-medium text-neutral-900 dark:text-white">Word (.docx)</div>
                        <div className="text-xs text-neutral-500 dark:text-neutral-400">Microsoft Word</div>
                      </div>
                    </button>

                    <div className="border-t border-neutral-200 dark:border-neutral-700 my-2"></div>

                    <div className="px-4 py-2">
                      <div className="text-xs text-neutral-400 dark:text-neutral-500 mb-1">Coming Soon:</div>
                      <div className="text-xs text-neutral-500 dark:text-neutral-400 space-y-1">
                        <div>• Publish to WordPress</div>
                        <div>• Cross-post to Medium</div>
                        <div>• Share to LinkedIn</div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-5xl mx-auto py-8 sm:px-6 lg:px-8">
        <div className="px-4 sm:px-0 space-y-8">
          {/* Post Title and Metadata */}
          <div className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700 p-8">
            <h1 className="text-4xl font-bold text-neutral-900 dark:text-white mb-6 leading-tight">
              {post.title || 'Untitled Post'}
            </h1>

            {/* Metadata */}
            <div className="flex flex-wrap gap-3 mb-6">
              <span className="px-3 py-1.5 bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 rounded-full text-sm font-medium">
                {post.status}
              </span>
              <span className="px-3 py-1.5 bg-neutral-100 dark:bg-neutral-700 text-neutral-700 dark:text-neutral-300 rounded-full text-sm font-medium">
                {new Date(post.createdAt).toLocaleDateString('en-US', {
                  year: 'numeric',
                  month: 'long',
                  day: 'numeric'
                })}
              </span>
              {post.wordCount > 0 && (
                <span className="px-3 py-1.5 bg-success-100 dark:bg-success-900/30 text-success-700 dark:text-success-300 rounded-full text-sm font-medium">
                  {post.wordCount.toLocaleString()} words · {Math.ceil(post.wordCount / 200)} min read
                </span>
              )}
            </div>

            {/* Meta Description */}
            {post.metaDescription && (
              <div className="mb-6 p-4 bg-info-50 dark:bg-info-900/20 border-l-4 border-info-500 dark:border-info-400 rounded">
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-2 text-sm uppercase tracking-wide">
                  Meta Description
                </h3>
                <p className="text-neutral-700 dark:text-neutral-300 leading-relaxed">{post.metaDescription}</p>
              </div>
            )}

            {/* Keywords */}
            {post.keywords && post.keywords.length > 0 && (
              <div>
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-3 text-sm uppercase tracking-wide">
                  Keywords
                </h3>
                <div className="flex flex-wrap gap-2">
                  {post.keywords.map((keyword, index) => (
                    <span
                      key={index}
                      className="px-3 py-1 bg-neutral-100 dark:bg-neutral-700 text-neutral-700 dark:text-neutral-300 rounded-full text-sm font-medium hover:bg-neutral-200 dark:hover:bg-neutral-600 transition-colors"
                    >
                      {keyword}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* SEO Metadata Editor */}
          <SEOMetadataEditor
            postId={post.id}
            postTitle={post.title || ''}
            currentMetadata={post.seoMetadata}
            onUpdate={loadPost}
          />

          {/* Brief-First Banner (S3-01: Show when content not source-grounded) */}
          {post.sourceGrounded === false && (
            <BriefFirstBanner topic={post.generationConfig?.topic} />
          )}

          {/* Needs Input Banner (Sprint 2: Source-grounded generation) */}
          {post.needsInput && post.needsInput.length > 0 && (
            <NeedsInputBanner
              markers={post.needsInput}
              postStatus={post.status}
              sourceTokensUsed={post.sourceTokensUsed}
              sourceTruncated={post.sourceTruncated}
            />
          )}

          {/* Generation Config Display (Post Regeneration Phase 1) */}
          {post.generationConfig && (
            <GenerationConfigDisplay config={post.generationConfig} />
          )}

          {/* Post Content */}
          <div
            ref={contentRef}
            data-testid="post-content"
            className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700 p-8 md:p-12 relative"
          >
            {/* Copy Button - Top Right Corner */}
            <button
              onClick={handleCopyContent}
              className="absolute top-4 right-4 flex items-center gap-2 px-3 py-2 bg-white dark:bg-neutral-700 border border-neutral-300 dark:border-neutral-600 rounded-md hover:bg-neutral-50 dark:hover:bg-neutral-600 transition-colors shadow-sm"
              title="Copy content as markdown"
            >
              {copied ? (
                <>
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400" />
                  <span className="text-sm font-medium text-green-600 dark:text-green-400">Copied!</span>
                </>
              ) : (
                <>
                  <Copy className="w-4 h-4 text-neutral-600 dark:text-neutral-400" />
                  <span className="text-sm font-medium text-neutral-700 dark:text-neutral-300">Copy</span>
                </>
              )}
            </button>

            {viewMode === 'rendered' ? (
              <div className="prose prose-slate dark:prose-invert max-w-none">
                <ReactMarkdown
                  components={{
                    h1: ({ children }) => (
                      <h1 className="text-3xl font-bold mt-8 mb-4 text-neutral-900 dark:text-white border-b border-neutral-200 dark:border-neutral-700 pb-2">
                        {children}
                      </h1>
                    ),
                    h2: ({ children }) => (
                      <h2 className="text-2xl font-bold mt-8 mb-4 text-neutral-900 dark:text-white">
                        {children}
                      </h2>
                    ),
                    h3: ({ children }) => (
                      <h3 className="text-xl font-semibold mt-6 mb-3 text-neutral-800 dark:text-neutral-200">
                        {children}
                      </h3>
                    ),
                    h4: ({ children }) => (
                      <h4 className="text-lg font-semibold mt-4 mb-2 text-neutral-800 dark:text-neutral-200">
                        {children}
                      </h4>
                    ),
                    p: ({ children }) => (
                      <p className="mb-4 text-neutral-700 dark:text-neutral-300 leading-relaxed text-lg">
                        {children}
                      </p>
                    ),
                    ul: ({ children }) => (
                      <ul className="list-disc pl-6 mb-6 space-y-2 text-neutral-700 dark:text-neutral-300 text-lg">
                        {children}
                      </ul>
                    ),
                    ol: ({ children }) => (
                      <ol className="list-decimal pl-6 mb-6 space-y-2 text-neutral-700 dark:text-neutral-300 text-lg">
                        {children}
                      </ol>
                    ),
                    li: ({ children }) => (
                      <li className="leading-relaxed">{children}</li>
                    ),
                    strong: ({ children }) => (
                      <strong className="font-semibold text-neutral-900 dark:text-white">{children}</strong>
                    ),
                    em: ({ children }) => (
                      <em className="italic text-neutral-800 dark:text-neutral-200">{children}</em>
                    ),
                    code: ({ children, className }) => {
                      // Inline code only (no className means inline)
                      if (!className) {
                        return (
                          <code className="bg-primary-50 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 px-2 py-0.5 rounded text-base font-mono">
                            {children}
                          </code>
                        );
                      }
                      // This is part of a code block, render without styling (pre handles it)
                      return <code className={className}>{children}</code>;
                    },
                    pre: ({ children }) => (
                      <pre className="bg-neutral-50 dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 p-4 rounded-lg my-6 overflow-x-auto">
                        <code className="text-sm text-neutral-800 dark:text-neutral-200 font-mono block">
                          {children}
                        </code>
                      </pre>
                    ),
                    blockquote: ({ children }) => (
                      <blockquote className="border-l-4 border-primary-500 dark:border-primary-400 bg-primary-50 dark:bg-primary-900/20 pl-4 pr-4 py-3 my-6 italic text-neutral-700 dark:text-neutral-300">
                        {children}
                      </blockquote>
                    ),
                    a: ({ href, children }) => {
                      // Check if this link is broken
                      const brokenLink = linkHealth?.validationResults?.find(
                        (r: LinkValidationResult) => r.url === href && !r.valid
                      );
                      const isBroken = !!brokenLink;

                      return (
                        <span className="inline">
                          <a
                            href={href}
                            className={`font-medium underline ${
                              isBroken
                                ? 'text-red-600 dark:text-red-400 decoration-wavy decoration-red-500'
                                : 'text-primary-600 dark:text-primary-400 hover:text-primary-800 dark:hover:text-primary-300'
                            }`}
                            target="_blank"
                            rel="noopener noreferrer"
                            aria-invalid={isBroken || undefined}
                            aria-describedby={isBroken ? `link-error-${href?.replace(/[^a-zA-Z0-9]/g, '-')}` : undefined}
                          >
                            {children}
                          </a>
                          {isBroken && (
                            <BrokenLinkIndicator
                              url={href || ''}
                              error={brokenLink?.errorMessage}
                              statusCode={brokenLink?.statusCode}
                              id={`link-error-${href?.replace(/[^a-zA-Z0-9]/g, '-')}`}
                            />
                          )}
                        </span>
                      );
                    },
                    hr: () => (
                      <hr className="my-8 border-t border-neutral-300 dark:border-neutral-700" />
                    ),
                  }}
                >
                  {post.bodyMd || 'No content available'}
                </ReactMarkdown>
              </div>
            ) : (
              <div className="bg-neutral-50 dark:bg-neutral-900 p-6 rounded-lg border border-neutral-200 dark:border-neutral-700">
                <pre className="text-sm text-neutral-800 dark:text-neutral-200 whitespace-pre-wrap font-mono leading-relaxed">
                  {post.bodyMd || 'No content available'}
                </pre>
              </div>
            )}
          </div>

          {/* Needs Input Markers List (Sprint 2: Source-grounded generation) */}
          {post.needsInput && post.needsInput.length > 0 && (
            <NeedsInputList
              markers={post.needsInput}
              onResolve={handleResolveMarker}
            />
          )}

          {/* SEO Analysis Section */}
          <div className="space-y-4">
            <SEOAnalysisPanel
              postId={postId!}
              initialAnalysis={null}
            />

            <PremiumSEOAuditButton
              postId={postId!}
              onUpgradeClick={() => navigate('/billing')}
            />
          </div>

          {/* Link Health Panel */}
          <LinkHealthPanel
            postId={postId!}
            onHealthChange={setLinkHealth}
          />
        </div>
      </main>

      {/* Publisher Modal */}
      <PublisherModal
        isOpen={showPublisherModal}
        onClose={() => setShowPublisherModal(false)}
        content={post.bodyMd || ''}
        postTitle={post.title || undefined}
        onPublish={handlePublish}
      />

      {/* WordPress Publish Modal */}
      <PublishToWordPressModal
        isOpen={showWordPressModal}
        onClose={() => setShowWordPressModal(false)}
        postId={postId!}
        postTitle={post.title || 'Untitled Post'}
        onSuccess={() => {
          toast.success('Published to WordPress successfully!');
        }}
      />

      {/* Magic Edit Toolbar */}
      {postId && post && (
        <MagicEditToolbar
          selection={selection}
          postId={postId}
          bodyMd={post.bodyMd || ''}
          onEditComplete={handleEditComplete}
          onDismiss={handleDismissToolbar}
        />
      )}

      {/* Version History Panel/Upgrade Prompt */}
      {postId && (
        canRegenerate ? (
          <VersionHistoryPanel
            postId={postId}
            currentVersion={currentVersionNum}
            onRestore={handleVersionRestore}
            isOpen={showVersionHistory}
            onClose={() => setShowVersionHistory(false)}
          />
        ) : (
          showVersionHistory && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={() => setShowVersionHistory(false)}>
              <div className="relative max-w-4xl w-full" onClick={(e) => e.stopPropagation()}>
                <button
                  onClick={() => setShowVersionHistory(false)}
                  className="absolute -top-2 -right-2 z-10 p-2 rounded-full bg-white dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 shadow-lg transition-colors"
                  aria-label="Close"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
                <UpgradePrompt
                  featureName="Version History"
                  description="Track all changes to your posts and restore previous versions with full version control."
                  features={[
                    'View complete version history',
                    'See all edits and modifications',
                    'Restore previous versions',
                    'Compare different versions',
                    'Track content evolution',
                  ]}
                  requiredPlan="Starter"
                  currentPlan={subscription?.plan_type || 'free'}
                />
              </div>
            </div>
          )
        )
      )}

      {/* Regenerate Post Modal/Upgrade Prompt */}
      {post.generationConfig && (
        canRegenerate ? (
          <RegeneratePostModal
            isOpen={showRegenerateModal}
            onClose={() => setShowRegenerateModal(false)}
            onRegenerate={handleRegenerate}
            originalConfig={post.generationConfig}
          />
        ) : (
          showRegenerateModal && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={() => setShowRegenerateModal(false)}>
              <div className="relative max-w-4xl w-full" onClick={(e) => e.stopPropagation()}>
                <button
                  onClick={() => setShowRegenerateModal(false)}
                  className="absolute -top-2 -right-2 z-10 p-2 rounded-full bg-white dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 shadow-lg transition-colors"
                  aria-label="Close"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
                <UpgradePrompt
                  featureName="Post Regeneration"
                  description="Regenerate posts with modified settings to create variations and improve your content."
                  features={[
                    'Regenerate posts with different topics',
                    'Adjust voice, tone, and style',
                    'Modify word count and channel',
                    'Update custom instructions',
                    'Create multiple variations',
                  ]}
                  requiredPlan="Starter"
                  currentPlan={subscription?.plan_type || 'free'}
                />
              </div>
            </div>
          )
        )
      )}

      {/* Regeneration Loader */}
      <GenerationLoader
        isOpen={regenerating}
        progress={regenerationProgress}
        message={regenerationMessage}
        startTime={regenerationStartTime}
        onCancel={() => {
          setRegenerating(false);
          setRegenerationProgress(0);
          setRegenerationMessage('');
          setRegenerationStartTime(null);
          toast('Regeneration cancelled', { icon: 'ℹ️' });
        }}
        title="Regenerating Post"
        subtitle="Creating a new version with your updated settings"
      />
    </div>
  );
}
