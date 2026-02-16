/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, useRef } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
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
import { PostActionSidebar } from '../components/posts/PostActionSidebar';
import { PostContentViewer } from '../components/posts/PostContentViewer';
import { PostTitleCard } from '../components/posts/PostTitleCard';
import { PostLinkHealth } from '../services/linkService';
import { useTextSelection } from '../hooks/useTextSelection';
import { useFeatureAccess, Feature } from '../hooks/useFeatureAccess';
import { useUserPlan } from '../hooks/useUserPlan';
import { UpgradePrompt } from '../components/common/UpgradePrompt';
import { GenerationLoader } from '../components/common/GenerationLoader';
import { Layout } from '../components/layout/Layout';
import {
  copyContent,
  copyPlainText,
  downloadMarkdown,
  downloadHTML,
  downloadTXT,
  copyHTML,
  downloadPDF,
  downloadDOCX,
} from '../utils/postExportUtils';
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
    if (post && copyContent(post)) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleDownloadMarkdown = () => { if (post) downloadMarkdown(post); };
  const handleDownloadHTML = () => { if (post) downloadHTML(post); };
  const handleDownloadTXT = () => { if (post) downloadTXT(post); };

  const handleCopyPlainText = () => {
    if (post && copyPlainText(post)) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleCopyHTML = () => {
    if (post && copyHTML(post)) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleDownloadPDF = () => { if (post) downloadPDF(post); };
  const handleDownloadDOCX = async () => { if (post) await downloadDOCX(post); };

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
      <Layout showBreadcrumbs={false}>
        <div className="flex items-center justify-center py-32">
          <p className="text-neutral-600 dark:text-neutral-400">Loading post...</p>
        </div>
      </Layout>
    );
  }

  if (error || !post) {
    return (
      <Layout showBreadcrumbs={false}>
        <div className="flex items-center justify-center py-32">
          <div className="text-center">
            <p className="error-text mb-4">{error || 'Post not found'}</p>
            <Link to="/dashboard" className="btn btn-primary flex items-center justify-center gap-2">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout
      showBreadcrumbs
      customBreadcrumbs={[
        { label: 'Dashboard', path: '/dashboard' },
        { label: 'Project', path: `/projects/${post.projectId}` },
        { label: post.title || 'Post', current: true },
      ]}
    >
      <div className="flex gap-8">
        {/* Main content */}
        <div className="flex-1 min-w-0 space-y-8">
          {/* Mobile action bar (visible below lg) */}
          <div className="lg:hidden flex flex-wrap items-center gap-2">
            <button onClick={() => setShowPublisherModal(true)} className="btn btn-primary text-sm px-3 py-1.5">Social Media</button>
            <button onClick={() => setShowWordPressModal(true)} className="btn btn-secondary text-sm px-3 py-1.5" data-testid="wordpress-publish-button">WordPress</button>
            <button onClick={() => setShowVersionHistory(true)} className="btn btn-secondary text-sm px-3 py-1.5" data-testid="versions-button">Versions</button>
            {post.generationConfig && (
              <button onClick={() => setShowRegenerateModal(true)} className="btn btn-secondary text-sm px-3 py-1.5">Regenerate</button>
            )}
          </div>

          <PostTitleCard post={post} />

          <SEOMetadataEditor
            postId={post.id}
            postTitle={post.title || ''}
            currentMetadata={post.seoMetadata}
            onUpdate={loadPost}
          />

          {post.sourceGrounded === false && (
            <BriefFirstBanner topic={post.generationConfig?.topic} />
          )}

          {post.needsInput && post.needsInput.length > 0 && (
            <NeedsInputBanner
              markers={post.needsInput}
              postStatus={post.status}
              sourceTokensUsed={post.sourceTokensUsed}
              sourceTruncated={post.sourceTruncated}
            />
          )}

          {post.generationConfig && (
            <GenerationConfigDisplay config={post.generationConfig} />
          )}

          <PostContentViewer
            bodyMd={post.bodyMd || ''}
            viewMode={viewMode}
            onViewModeChange={setViewMode}
            copied={copied}
            onCopyMarkdown={handleCopyContent}
            onCopyPlainText={handleCopyPlainText}
            onCopyHTML={handleCopyHTML}
            contentRef={contentRef as React.RefObject<HTMLDivElement>}
            linkHealth={linkHealth}
          />

          {post.needsInput && post.needsInput.length > 0 && (
            <NeedsInputList markers={post.needsInput} onResolve={handleResolveMarker} />
          )}

          <div className="space-y-4">
            <SEOAnalysisPanel postId={postId!} initialAnalysis={null} />
            <PremiumSEOAuditButton postId={postId!} onUpgradeClick={() => navigate('/billing')} />
          </div>

          <LinkHealthPanel postId={postId!} onHealthChange={setLinkHealth} />
        </div>

        {/* Right sidebar — actions */}
        <PostActionSidebar
          post={post}
          onPublish={() => setShowPublisherModal(true)}
          onWordPress={() => setShowWordPressModal(true)}
          onRegenerate={() => setShowRegenerateModal(true)}
          onVersionHistory={() => setShowVersionHistory(true)}
          onDownloadMarkdown={handleDownloadMarkdown}
          onDownloadHTML={handleDownloadHTML}
          onDownloadTXT={handleDownloadTXT}
          onCopyHTML={handleCopyHTML}
          onDownloadPDF={handleDownloadPDF}
          onDownloadDOCX={handleDownloadDOCX}
        />
      </div>

      {/* ── Modals / Overlays ── */}
      <PublisherModal
        isOpen={showPublisherModal}
        onClose={() => setShowPublisherModal(false)}
        content={post.bodyMd || ''}
        postTitle={post.title || undefined}
        onPublish={handlePublish}
      />

      <PublishToWordPressModal
        isOpen={showWordPressModal}
        onClose={() => setShowWordPressModal(false)}
        postId={postId!}
        postTitle={post.title || 'Untitled Post'}
        onSuccess={() => toast.success('Published to WordPress successfully!')}
      />

      {postId && post && (
        <MagicEditToolbar
          selection={selection}
          postId={postId}
          bodyMd={post.bodyMd || ''}
          onEditComplete={handleEditComplete}
          onDismiss={handleDismissToolbar}
        />
      )}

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
    </Layout>
  );
}
