/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Sparkles, Loader2, Table, Archive, ArrowLeft, Link2, Lightbulb, Lock } from 'lucide-react';
import { projectService, Project } from '../services/projectService';
import { sourceService, Source } from '../services/sourceService';
import { postService, Post } from '../services/postService';
import { linkService } from '../services/linkService';
import { jobService } from '../services/jobService';
import { useEventSource } from '../hooks/useEventSource';
import { useUserPlan } from '../hooks/useUserPlan';
import { SourcesList } from '../components/sources/SourcesList';
import { PostsList } from '../components/posts/PostsList';
import { GenerationProgress } from '../components/generation/GenerationProgress';
import { LinkingConfigForm } from '../components/generation/LinkingConfigForm';
import { Skeleton } from '../components/common/Skeleton';
import { getVoiceOptions, VoicePreset } from '../config/voices';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'ProjectDetailPage' });

/**
 * Validates user input for topic and custom instructions
 * Checks for common corruption patterns and invalid characters
 */
function validateInput(value: string, fieldName: string): { isValid: boolean; error?: string } {
  const trimmed = value.trim();

  // Check for error message patterns
  if (
    trimmed.includes('Generation failed:') ||
    trimmed.includes('Invalid format specifier') ||
    trimmed.includes('Error:') ||
    trimmed.startsWith('Traceback')
  ) {
    return {
      isValid: false,
      error: `${fieldName} contains an error message. Please enter a valid ${fieldName.toLowerCase()}.`,
    };
  }

  // Check for excessive special characters (likely corruption)
  const specialCharsRatio = (trimmed.match(/[^a-zA-Z0-9\s\-:,.'!?]/g) || []).length / trimmed.length;
  if (specialCharsRatio > 0.3) {
    return {
      isValid: false,
      error: `${fieldName} contains too many special characters. Please simplify your input.`,
    };
  }

  // Check for excessive line breaks
  const lineBreaks = (trimmed.match(/\n/g) || []).length;
  if (fieldName === 'Topic' && lineBreaks > 2) {
    return {
      isValid: false,
      error: 'Topic should be concise (max 2 lines). Please shorten your topic.',
    };
  }

  // Check length limits
  if (fieldName === 'Topic' && trimmed.length > 200) {
    return {
      isValid: false,
      error: 'Topic is too long (max 200 characters). Please shorten your topic.',
    };
  }

  if (fieldName === 'Additional Instructions' && trimmed.length > 2000) {
    return {
      isValid: false,
      error: 'Additional Instructions are too long (max 2000 characters). Please shorten your instructions.',
    };
  }

  return { isValid: true };
}

export function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>();

  const progressRef = useRef<HTMLDivElement>(null);

  const [project, setProject] = useState<Project | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [posts, setPosts] = useState<Post[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [selectedSources, setSelectedSources] = useState<string[]>([]);

  // Tab state: 'posts' | 'generate' | 'sources' | 'advanced'
  const [activeTab, setActiveTab] = useState<'posts' | 'generate' | 'sources' | 'advanced'>('posts');

  // Brief-first form fields
  const [topic, setTopic] = useState('');
  const [customInstructions, setCustomInstructions] = useState('');
  const [voice, setVoice] = useState<string>(VoicePreset.PROFESSIONAL);
  const [targetLength, setTargetLength] = useState<'snippet' | 'feature' | 'deep-dive' | 'pillar'>('feature');

  // Linking configuration
  const [linkingConfig, setLinkingConfig] = useState({
    enableInternalLinking: true,
    enableExternalLinking: true,
    internalLinksPerK: { min: 2, max: 4 },
    externalLinksPerK: { min: 1, max: 2 },
  });

  // Real-time SSE updates
  const { lastEvent } = useEventSource();

  // Usage tracking - refetch after post generation
  const { subscription, refetch: refetchUserPlan } = useUserPlan();
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [progressMessage, setProgressMessage] = useState('');
  const [generationStartTime, setGenerationStartTime] = useState<Date | null>(null);

  // Internal links count
  const [internalLinksCount, setInternalLinksCount] = useState(0);

  useEffect(() => {
    if (projectId) {
      loadProjectData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  // Fetch internal links count (only for paid plans - Links feature requires Starter+)
  useEffect(() => {
    if (!projectId) return;

    // Internal Link Management is a Starter+ feature - skip API call for free users
    const hasPaidPlan = subscription && ['starter', 'pro', 'business', 'enterprise'].includes(subscription.plan_type);
    if (!hasPaidPlan) {
      setInternalLinksCount(0);
      return;
    }

    const fetchLinksCount = async () => {
      try {
        const response = await linkService.getLinks(projectId, { page: 1, pageSize: 1 });
        setInternalLinksCount(response.total);
      } catch (error) {
        log.error('Failed to fetch internal links count', { error, projectId });
        setInternalLinksCount(0);
      }
    };

    fetchLinksCount();
  }, [projectId, subscription]);

  // Listen for SSE events for active job
  useEffect(() => {
    if (!lastEvent || !activeJobId) return;

    // Only process events for our active job
    if (lastEvent.jobId !== activeJobId) return;

    log.debug('SSE Event received', { eventType: lastEvent.type, event: lastEvent });

    if (lastEvent.type === 'job_update') {
      // Update progress bar
      setProgress((lastEvent.progress || 0) * 100);
      setProgressMessage(lastEvent.message || '');
    } else if (lastEvent.type === 'job_complete') {
      // Fetch the completed post
      if (lastEvent.postId) {
        postService.getPost(lastEvent.postId)
          .then(post => {
            setPosts(prev => [post, ...prev]); // Add to top of list
            setActiveJobId(null);
            setGenerating(false);
            setProgress(0);
            setProgressMessage('');
            setGenerationStartTime(null);
            toast.success('Post generated successfully!');

            // Refetch usage data to update counters
            refetchUserPlan().catch(err => {
              log.error('Failed to refetch usage', { error: err });
            });
          })
          .catch(err => {
            log.error('Failed to fetch completed post', { error: err, postId: lastEvent.postId });
            toast.error('Post generated but failed to load. Please refresh the page.');
            setActiveJobId(null);
            setGenerating(false);

            // Still refetch usage even if post fetch fails
            refetchUserPlan().catch(err => {
              log.error('Failed to refetch usage', { error: err });
            });
          });
      }
    } else if (lastEvent.type === 'job_failed') {
      // Handle generation failure
      toast.error(`Generation failed: ${lastEvent.error || 'Unknown error'}`);
      setActiveJobId(null);
      setGenerating(false);
      setProgress(0);
      setProgressMessage('');
      setGenerationStartTime(null);
    }
  }, [lastEvent, activeJobId, refetchUserPlan]);

  const loadProjectData = async () => {
    if (!projectId) return;

    try {
      setLoading(true);
      setError('');

      const [projectData, sourcesData, postsData, activeJobs] = await Promise.all([
        projectService.getProject(projectId),
        sourceService.getSources(projectId),
        postService.getPosts(projectId),
        jobService.getActiveJobs(projectId),
      ]);

      setProject(projectData);
      setSources(sourcesData);
      // Sort posts by creation date DESC (newest first)
      setPosts(postsData.sort((a, b) =>
        new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
      ));

      // Check for active generation jobs and restore state
      const activeGenerationJob = activeJobs.find(
        job => job.jobType === 'POST_GENERATION' && (job.status === 'RUNNING' || job.status === 'PENDING' || job.status === 'QUEUED_FOR_PROCESSING')
      );

      if (activeGenerationJob) {
        log.debug('Found active job on load', { jobId: activeGenerationJob.id });
        setActiveJobId(activeGenerationJob.id);
        setGenerating(true);
        setProgress(activeGenerationJob.progress * 100);

        // Get the last log message for progress text
        const lastLog = activeGenerationJob.logs[activeGenerationJob.logs.length - 1];
        setProgressMessage(lastLog || 'Generation in progress...');

        toast.success('Resuming post generation tracking', { duration: 2000 });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load project');
      log.error('Error loading data', { error: err });
    } finally {
      setLoading(false);
    }
  };

  // Auto-scroll to progress indicator when generation starts
  useEffect(() => {
    if (generating && progressRef.current) {
      // Use requestAnimationFrame to ensure DOM has updated
      requestAnimationFrame(() => {
        progressRef.current?.scrollIntoView({
          behavior: 'smooth',
          block: 'center'
        });
      });
    }
  }, [generating]);

  const handleGeneratePost = async () => {
    if (!projectId) return;

    // Validate topic is provided
    if (!topic.trim()) {
      toast.error('Please enter a topic for your post');
      return;
    }

    // Validate topic for corruption/invalid patterns
    const topicValidation = validateInput(topic, 'Topic');
    if (!topicValidation.isValid) {
      toast.error(topicValidation.error || 'Invalid topic');
      return;
    }

    // Validate custom instructions if provided
    if (customInstructions.trim()) {
      const instructionsValidation = validateInput(customInstructions, 'Additional Instructions');
      if (!instructionsValidation.isValid) {
        toast.error(instructionsValidation.error || 'Invalid additional instructions');
        return;
      }
    }

    try {
      setGenerating(true);
      setProgress(0);
      setProgressMessage('Starting generation...');
      setGenerationStartTime(new Date());

      const response = await postService.generatePost({
        projectId,
        topic: topic.trim(),
        sourceIds: selectedSources.length > 0 ? selectedSources : undefined,
        voice,
        customInstructions: customInstructions.trim() || undefined,
        targetLength,
        linkingConfig,
      });

      // Track job ID for SSE event matching
      setActiveJobId(response.jobId);

      // Reset form
      setSelectedSources([]);
      setTopic('');
      setCustomInstructions('');

      // No polling - SSE events will update progress and completion!
      log.debug('Post generation started', { jobId: response.jobId });

    } catch (err: unknown) {
      // Handle 409 — an existing generation is already in progress
      const axiosErr = err as { response?: { status?: number; data?: { detail?: { jobId?: string } } } };
      if (axiosErr?.response?.status === 409 && axiosErr.response.data?.detail?.jobId) {
        const existingJobId = axiosErr.response.data.detail.jobId;
        setActiveJobId(existingJobId);
        setProgress(0);
        setProgressMessage('Resuming existing generation...');
        toast.success('A generation is already in progress — resuming tracking', { duration: 3000 });
      } else {
        toast.error(err instanceof Error ? err.message : 'Failed to generate post');
        setGenerating(false);
        setProgress(0);
        setProgressMessage('');
        setGenerationStartTime(null);
      }
    }
  };

  const handleCancelGeneration = async () => {
    if (!activeJobId) return;

    try {
      // Cancel the job via API
      await jobService.cancelJob(activeJobId);

      toast.success('Generation cancelled successfully');
      setGenerating(false);
      setProgress(0);
      setProgressMessage('');
      setGenerationStartTime(null);
      setActiveJobId(null);

      // Refresh project data to show updated status
      loadProjectData();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to cancel generation');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        {/* Navigation Bar Skeleton */}
        <nav className="bg-white dark:bg-gray-800 shadow-sm">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between h-16 items-center">
              <div className="flex items-center gap-4">
                <Skeleton className="h-4 w-20" />
                <Skeleton className="h-6 w-48" />
              </div>
            </div>
          </div>
        </nav>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left Column - Generation Form Skeleton */}
            <div className="lg:col-span-2 space-y-6">
              <div className="card">
                <div className="space-y-4">
                  <Skeleton className="h-6 w-32" />
                  <Skeleton className="h-10 w-full" />
                  <Skeleton className="h-24 w-full" />
                  <Skeleton className="h-12 w-full" />
                </div>
              </div>

              {/* Sources Skeleton */}
              <div className="card">
                <div className="space-y-4">
                  <Skeleton className="h-6 w-40" />
                  <div className="space-y-2">
                    {[1, 2, 3].map((i) => (
                      <Skeleton key={i} className="h-16 w-full" />
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* Right Column - Posts Skeleton */}
            <div className="space-y-6">
              <div className="card">
                <div className="space-y-4">
                  <Skeleton className="h-6 w-32" />
                  <div className="space-y-3">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="space-y-2">
                        <Skeleton className="h-5 w-3/4" />
                        <Skeleton className="h-4 w-1/2" />
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <p className="error-text mb-4">{error || 'Project not found'}</p>
          <Link to="/dashboard" className="btn btn-primary flex items-center justify-center gap-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  const handleExportCSV = () => {
    if (posts.length === 0) {
      toast.error('No posts to export');
      return;
    }

    // CSV headers
    const headers = [
      'Title',
      'Slug',
      'Status',
      'Word Count',
      'Created Date',
      'Meta Description',
      'Keywords'
    ];

    // CSV rows
    const rows = posts.map(post => [
      `"${(post.title || '').replace(/"/g, '""')}"`, // Escape quotes
      `"${(post.slug || '').replace(/"/g, '""')}"`,
      post.status || 'draft',
      post.wordCount || 0,
      new Date(post.createdAt).toLocaleDateString(),
      `"${(post.metaDescription || '').replace(/"/g, '""')}"`,
      `"${(post.keywords || []).join(', ').replace(/"/g, '""')}"`
    ]);

    // Combine headers and rows
    const csvContent = [
      headers.join(','),
      ...rows.map(row => row.join(','))
    ].join('\n');

    // Create and download CSV
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${project.name.replace(/[^a-z0-9]/gi, '_')}_posts_metadata.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    toast.success('CSV exported successfully!');
  };

  const handleExportZIP = async (format: 'markdown' | 'html' = 'markdown') => {
    if (!projectId || posts.length === 0) {
      toast.error('No posts to export');
      return;
    }

    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        toast.error('Please log in to export');
        return;
      }

      toast.loading('Preparing ZIP export...', { id: 'zip-export' });

      // ALPHA-01: Use relative URL — proxied in dev, direct in prod
      const apiBase = import.meta.env.VITE_API_URL || '';
      const response = await fetch(
        `${apiBase}/api/v1/posts/projects/${projectId}/export?format=${format}`,
        {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error('Export failed');
      }

      // Get the blob from response
      const blob = await response.blob();

      // Create download link
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${project.name.replace(/[^a-z0-9]/gi, '_')}_posts.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      toast.success('ZIP exported successfully!', { id: 'zip-export' });
    } catch (error) {
      log.error('ZIP export error', { error, projectId });
      toast.error('Failed to export ZIP', { id: 'zip-export' });
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Navigation Bar */}
      <nav className="bg-white dark:bg-gray-800 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <Link to="/dashboard" className="text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 mr-4 flex items-center gap-2">
                <ArrowLeft className="w-4 h-4" />
                Back
              </Link>
              <h1 className="heading-3">{project.name}</h1>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 py-6 sm:px-0 space-y-6">
          {/* Project Info */}
          <div className="card">
            <h2 className="text-lg font-bold text-gray-900 mb-2">Project Description</h2>
            <p className="text-gray-600">{project.description || 'No description'}</p>
          </div>

          {/* Tab Navigation */}
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700">
            <div className="border-b border-gray-200 dark:border-gray-700">
              <nav className="flex -mb-px">
                <button
                  onClick={() => setActiveTab('posts')}
                  className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'posts'
                      ? 'border-primary-500 text-primary-600 dark:border-primary-400 dark:text-primary-400'
                      : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <Archive className="w-4 h-4" />
                    Posts ({posts.length})
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('generate')}
                  className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'generate'
                      ? 'border-primary-500 text-primary-600 dark:border-primary-400 dark:text-primary-400'
                      : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-4 h-4" />
                    Generate
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('sources')}
                  className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'sources'
                      ? 'border-primary-500 text-primary-600 dark:border-primary-400 dark:text-primary-400'
                      : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <Archive className="w-4 h-4" />
                    Sources ({sources.length})
                  </div>
                </button>
                <button
                  onClick={() => setActiveTab('advanced')}
                  className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'advanced'
                      ? 'border-primary-500 text-primary-600 dark:border-primary-400 dark:text-primary-400'
                      : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <Table className="w-4 h-4" />
                    Advanced
                  </div>
                </button>
              </nav>
            </div>

            {/* Tab Content */}
            <div className="p-6">
              {/* Posts Tab */}
              {activeTab === 'posts' && (
                <div className="space-y-4">
                  {posts.length === 0 ? (
                    <div className="text-center py-12">
                      <Archive className="w-16 h-16 mx-auto text-gray-400 mb-4" />
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">No posts yet</h3>
                      <p className="text-gray-600 mb-6">Generate your first post to get started</p>
                      <button
                        onClick={() => setActiveTab('generate')}
                        className="btn btn-primary inline-flex items-center gap-2"
                      >
                        <Sparkles className="w-4 h-4" />
                        Generate Post
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="flex justify-between items-center mb-4">
                        <h3 className="text-lg font-semibold text-gray-900">Generated Posts</h3>
                        <button
                          onClick={() => setActiveTab('generate')}
                          className="btn btn-primary inline-flex items-center gap-2"
                        >
                          <Sparkles className="w-4 h-4" />
                          Generate New Post
                        </button>
                      </div>
                      <PostsList
                        posts={posts}
                        onPostsChange={setPosts}
                        onExportCSV={handleExportCSV}
                        onExportZIP={handleExportZIP}
                      />
                    </>
                  )}
                </div>
              )}

              {/* Generate Tab */}
              {activeTab === 'generate' && (
                <div className="space-y-6">
          {/* Generate Post Section - Primary Focus */}
          <div className="border-2 border-info-200 dark:border-info-700 bg-info-50 dark:bg-info-900/20 rounded-lg p-6">
            <h2 className="heading-3 mb-4">Generate Post</h2>

            {/* Topic Input - Required */}
            <div className="mb-4">
              <label htmlFor="topic" className="block text-sm font-semibold text-gray-900 dark:text-gray-100 mb-2">
                What do you want to write about? <span className="text-error-500 dark:text-error-400">*</span>
              </label>
              <input
                id="topic"
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="E.g., 'The benefits of AI in healthcare' or 'How to optimize your workflow'"
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 dark:bg-gray-800 dark:text-gray-100"
                maxLength={200}
              />
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{topic.length}/200 characters</p>
            </div>

            {/* Voice Selection */}
            <div className="mb-4">
              <label htmlFor="voice" className="block text-sm font-semibold text-gray-900 mb-2">
                Voice / Tone
              </label>
              <select
                id="voice"
                value={voice}
                onChange={(e) => {
                  const selectedVoice = e.target.value;
                  const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                  const voiceOptions = getVoiceOptions(userPlan);
                  const option = voiceOptions.find(v => v.value === selectedVoice);

                  if (option?.locked) {
                    toast.error(`${option.label} voice requires ${option.planRequired} plan or higher. Upgrade to unlock.`);
                    return;
                  }

                  setVoice(selectedVoice);
                }}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                {(() => {
                  const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                  return getVoiceOptions(userPlan).map((option) => (
                    <option
                      key={option.value}
                      value={option.value}
                      disabled={option.locked}
                    >
                      {option.locked && '[Locked] '}
                      {option.icon} {option.label} - {option.description}
                    </option>
                  ));
                })()}
              </select>
              {(() => {
                const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                const hasLockedVoices = getVoiceOptions(userPlan).some(v => v.locked);
                return hasLockedVoices && (
                  <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                    <Lock className="w-3 h-3" />
                    Some voices require Starter plan or higher. <a href="/settings/billing" className="text-blue-600 hover:underline">Upgrade now</a>
                  </p>
                );
              })()}
            </div>

            {/* Target Length */}
            <div className="mb-4">
              <label htmlFor="targetLength" className="block text-sm font-semibold text-gray-900 mb-2">
                Target Length
              </label>
              <select
                id="targetLength"
                value={targetLength}
                onChange={(e) => setTargetLength(e.target.value as 'snippet' | 'feature' | 'deep-dive' | 'pillar')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="snippet">Snippet (300-500 words) - Quick insight, ~2-3 min read</option>
                <option value="feature">Feature (800-1200 words) - Standard article, ~4-6 min read</option>
                <option value="deep-dive">Deep Dive (1500-2000 words) - Comprehensive guide, ~8-10 min read</option>
                <option value="pillar">Pillar (2500+ words) - Evergreen content, ~12+ min read</option>
              </select>
            </div>

            {/* Custom Instructions - Optional */}
            <div className="mb-4">
              <label htmlFor="customInstructions" className="block text-sm font-semibold text-gray-900 mb-2">
                Additional Instructions (Optional)
              </label>
              <textarea
                id="customInstructions"
                value={customInstructions}
                onChange={(e) => setCustomInstructions(e.target.value)}
                placeholder="E.g., 'Focus on practical examples' or 'Include statistics from recent studies'"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                rows={3}
                maxLength={2000}
              />
              <p className="text-xs text-gray-500 mt-1">{customInstructions.length}/2000 characters</p>
            </div>

            {/* Source Selection Hint */}
            {sources.length > 0 && (
              <div className="mb-4 p-4 bg-info-100 dark:bg-info-900/20 border border-info-200 dark:border-info-700 rounded-lg">
                <p className="text-sm text-info-800 dark:text-info-200 flex items-start gap-2">
                  <Lightbulb className="w-4 h-4 flex-shrink-0 mt-0.5" />
                  <span><strong>Tip:</strong> Switch to the <button onClick={() => setActiveTab('sources')} className="underline font-semibold">Sources tab</button> to select files for grounding your content.
                  {selectedSources.length > 0 && ` (${selectedSources.length} selected)`}</span>
                </p>
              </div>
            )}

            {/* Linking Configuration */}
            <div className="mb-4 p-4 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg">
              <LinkingConfigForm
                config={linkingConfig}
                onChange={setLinkingConfig}
                disabled={generating}
                availablePostsCount={internalLinksCount}
                hasExternalLinks={false}
              />
            </div>

            {/* Generate Button */}
            <button
              onClick={handleGeneratePost}
              disabled={!topic.trim() || generating}
              className="btn btn-primary w-full text-lg flex items-center justify-center gap-2"
            >
              {generating ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Generating Post...
                </>
              ) : selectedSources.length > 0 ? (
                <>
                  <Sparkles className="w-5 h-5" />
                  Generate Post (grounded with {selectedSources.length} source{selectedSources.length !== 1 ? 's' : ''})
                </>
              ) : (
                <>
                  <Sparkles className="w-5 h-5" />
                  Generate Post from Brief
                </>
              )}
            </button>

            {selectedSources.length === 0 && !generating && (
              <p className="text-sm text-gray-600 mt-3 text-center flex items-center justify-center gap-2">
                <Lightbulb className="w-4 h-4 flex-shrink-0" />
                <span><strong>Tip:</strong> For more accurate content, select source files in the Sources tab to ground your post with specific information.</span>
              </p>
            )}

            {/* Real-Time Progress Indicator */}
            <div ref={progressRef}>
              {generating && generationStartTime && (
                <GenerationProgress
                  progress={progress}
                  message={progressMessage}
                  startTime={generationStartTime}
                  onCancel={handleCancelGeneration}
                />
              )}
            </div>
          </div>
                </div>
              )}

              {/* Sources Tab */}
              {activeTab === 'sources' && projectId && (
                <SourcesList
                  projectId={projectId}
                  sources={sources}
                  selectedSources={selectedSources}
                  onSourcesChange={setSources}
                  onSelectionChange={setSelectedSources}
                  uploading={uploading}
                  setUploading={setUploading}
                />
              )}

              {/* Advanced Tab */}
              {activeTab === 'advanced' && (
                <div className="space-y-6">{/* Bulk Generation Section */}
          <div className="card border-2 border-purple-200 bg-purple-50">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h2 className="text-xl font-bold text-gray-900 mb-2">Bulk Generation</h2>
                <p className="text-gray-600 text-sm">
                  Generate multiple posts at once by uploading a CSV file with topics and settings.
                </p>
              </div>
              <div className="bg-purple-100 text-purple-800 text-xs font-semibold px-2 py-1 rounded">
                NEW
              </div>
            </div>

            <div className="flex gap-3">
              <Link
                to={`/projects/${projectId}/bulk`}
                className="flex items-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors font-medium"
              >
                <Table className="w-4 h-4" />
                Open Bulk Generator
              </Link>
              <a
                href="/api/v1/posts/bulk-csv-template"
                download="bulk-generation-template.csv"
                className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
              >
                <Archive className="w-4 h-4" />
                Download Template
              </a>
            </div>
          </div>

          {/* Link Library Section */}
          <div className="card border-2 border-green-200 bg-green-50">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h2 className="text-xl font-bold text-gray-900 mb-2">Link Library</h2>
                <p className="text-gray-600 text-sm">
                  Manage internal link opportunities for automatic linking in your content.
                </p>
              </div>
              <div className="bg-green-100 text-green-800 text-xs font-semibold px-2 py-1 rounded">
                SEO
              </div>
            </div>

            <div className="flex gap-3">
              <Link
                to={`/projects/${projectId}/links`}
                className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors font-medium"
              >
                <Link2 className="w-4 h-4" />
                Manage Link Library
              </Link>
              <button
                className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
                onClick={() => toast.success('Link Library documentation coming soon!')}
              >
                <Archive className="w-4 h-4" />
                Learn More
              </button>
            </div>
          </div>
</div>
              )}
            </div>
          </div>

          {/* Old sections removed - now in tabs */}

          {/* Generate Post Section - Primary Focus */}
          <div className="card border-2 border-blue-200 bg-blue-50" style={{ display: 'none' }}>
            <h2 className="text-xl font-bold text-gray-900 mb-4">Generate Post</h2>

            {/* Topic Input - Required */}
            <div className="mb-4">
              <label htmlFor="topic" className="block text-sm font-semibold text-gray-900 mb-2">
                What do you want to write about? <span className="text-red-500">*</span>
              </label>
              <input
                id="topic"
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="E.g., 'The benefits of AI in healthcare' or 'How to optimize your workflow'"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                maxLength={200}
              />
              <p className="text-xs text-gray-500 mt-1">{topic.length}/200 characters</p>
            </div>

            {/* Voice Selection */}
            <div className="mb-4">
              <label htmlFor="voice" className="block text-sm font-semibold text-gray-900 mb-2">
                Voice / Tone
              </label>
              <select
                id="voice"
                value={voice}
                onChange={(e) => {
                  const selectedVoice = e.target.value;
                  const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                  const voiceOptions = getVoiceOptions(userPlan);
                  const option = voiceOptions.find(v => v.value === selectedVoice);

                  if (option?.locked) {
                    toast.error(`${option.label} voice requires ${option.planRequired} plan or higher. Upgrade to unlock.`);
                    return;
                  }

                  setVoice(selectedVoice);
                }}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                {(() => {
                  const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                  return getVoiceOptions(userPlan).map((option) => (
                    <option
                      key={option.value}
                      value={option.value}
                      disabled={option.locked}
                    >
                      {option.locked && '[Locked] '}
                      {option.icon} {option.label} - {option.description}
                    </option>
                  ));
                })()}
              </select>
              {(() => {
                const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                const hasLockedVoices = getVoiceOptions(userPlan).some(v => v.locked);
                return hasLockedVoices && (
                  <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                    <Lock className="w-3 h-3" />
                    Some voices require Starter plan or higher. <a href="/settings/billing" className="text-blue-600 hover:underline">Upgrade now</a>
                  </p>
                );
              })()}
            </div>

            {/* Target Length */}
            <div className="mb-4">
              <label htmlFor="targetLength" className="block text-sm font-semibold text-gray-900 mb-2">
                Target Length
              </label>
              <select
                id="targetLength"
                value={targetLength}
                onChange={(e) => setTargetLength(e.target.value as 'snippet' | 'feature' | 'deep-dive' | 'pillar')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="snippet">Snippet (300-500 words) - Quick insight, ~2-3 min read</option>
                <option value="feature">Feature (800-1200 words) - Standard article, ~4-6 min read</option>
                <option value="deep-dive">Deep Dive (1500-2000 words) - Comprehensive guide, ~8-10 min read</option>
                <option value="pillar">Pillar (2500+ words) - Evergreen content, ~12+ min read</option>
              </select>
            </div>

            {/* Custom Instructions - Optional */}
            <div className="mb-4">
              <label htmlFor="customInstructions" className="block text-sm font-semibold text-gray-900 mb-2">
                Additional Instructions (Optional)
              </label>
              <textarea
                id="customInstructions"
                value={customInstructions}
                onChange={(e) => setCustomInstructions(e.target.value)}
                placeholder="E.g., 'Focus on practical examples' or 'Include statistics from recent studies'"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                rows={3}
                maxLength={2000}
              />
              <p className="text-xs text-gray-500 mt-1">{customInstructions.length}/2000 characters</p>
            </div>

            {/* Linking Configuration */}
            <div className="mb-4 p-4 bg-white border border-gray-200 rounded-lg">
              <LinkingConfigForm
                config={linkingConfig}
                onChange={setLinkingConfig}
                disabled={generating}
                availablePostsCount={internalLinksCount}
                hasExternalLinks={false}
              />
            </div>

            {/* Generate Button */}
            <button
              onClick={handleGeneratePost}
              disabled={!topic.trim() || generating}
              className="btn btn-primary w-full text-lg flex items-center justify-center gap-2"
            >
              {generating ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Generating Post...
                </>
              ) : selectedSources.length > 0 ? (
                <>
                  <Sparkles className="w-5 h-5" />
                  Generate Post (grounded with {selectedSources.length} source{selectedSources.length !== 1 ? 's' : ''})
                </>
              ) : (
                <>
                  <Sparkles className="w-5 h-5" />
                  Generate Post from Brief
                </>
              )}
            </button>

            {/* Real-Time Progress Indicator */}
            <div ref={progressRef}>
              {generating && generationStartTime && (
                <GenerationProgress
                  progress={progress}
                  message={progressMessage}
                  startTime={generationStartTime}
                  onCancel={handleCancelGeneration}
                />
              )}
            </div>

            {selectedSources.length === 0 && !generating && (
              <p className="text-sm text-gray-600 mt-3 text-center flex items-center justify-center gap-2">
                <Lightbulb className="w-4 h-4 flex-shrink-0" />
                <span><strong>Tip:</strong> For more accurate content, select source files below to ground your post with specific information.</span>
              </p>
            )}
          </div>

          {/* Bulk Generation Section */}
          <div className="card border-2 border-purple-200 bg-purple-50">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h2 className="text-xl font-bold text-gray-900 mb-2">Bulk Generation</h2>
                <p className="text-gray-600 text-sm">
                  Generate multiple posts at once by uploading a CSV file with topics and settings.
                </p>
              </div>
              <div className="bg-purple-100 text-purple-800 text-xs font-semibold px-2 py-1 rounded">
                NEW
              </div>
            </div>

            <div className="flex gap-3">
              <Link
                to={`/projects/${projectId}/bulk`}
                className="flex items-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors font-medium"
              >
                <Table className="w-4 h-4" />
                Open Bulk Generator
              </Link>
              <a
                href="/api/v1/posts/bulk-csv-template"
                download="bulk-generation-template.csv"
                className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
              >
                <Archive className="w-4 h-4" />
                Download Template
              </a>
            </div>
          </div>

          {/* Link Library Section */}
          <div className="card border-2 border-green-200 bg-green-50">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h2 className="text-xl font-bold text-gray-900 mb-2">Link Library</h2>
                <p className="text-gray-600 text-sm">
                  Manage internal link opportunities for automatic linking in your content.
                </p>
              </div>
              <div className="bg-green-100 text-green-800 text-xs font-semibold px-2 py-1 rounded">
                SEO
              </div>
            </div>

            <div className="flex gap-3">
              <Link
                to={`/projects/${projectId}/links`}
                className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors font-medium"
              >
                <Link2 className="w-4 h-4" />
                Manage Link Library
              </Link>
              <button
                className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
                onClick={() => toast.success('Link Library documentation coming soon!')}
              >
                <Archive className="w-4 h-4" />
                Learn More
              </button>
            </div>
          </div>

          {/* Old duplicate sections - Now integrated into tabs above */}
        </div>
      </main>
    </div>
  );
}
