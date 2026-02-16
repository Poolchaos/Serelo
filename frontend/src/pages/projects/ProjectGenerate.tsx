/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { useOutletContext, useParams, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Sparkles, Loader2, Lightbulb, Lock, FileText, X, Clock, AlertTriangle } from 'lucide-react';
import { postService, Post } from '../../services/postService';
import { jobService } from '../../services/jobService';
import { linkService } from '../../services/linkService';
import { useEventSource } from '../../hooks/useEventSource';
import { useUserPlan } from '../../hooks/useUserPlan';
import { GenerationBlockingModal } from '../../components/generation/GenerationBlockingModal';
import { LinkingConfigForm } from '../../components/generation/LinkingConfigForm';
import { PostGenerationSuccessModal } from '../../components/generation/PostGenerationSuccessModal';
import { TemplateSelector } from '../../components/templates/TemplateSelector';
import { ProjectContextType } from './ProjectLayout';
import { getVoiceOptions, VoicePreset } from '../../config/voices';
import type { Template, VariableValues } from '../../types/template';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'ProjectGenerate' });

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

/**
 * ProjectGenerate Component
 *
 * Single post generation form with brief-first approach.
 * Route: /projects/:id/generate
 */
export function ProjectGenerate() {
  const { projectId } = useParams<{ projectId: string }>();
  const { sources, posts: _posts, setPosts, refreshPosts } = useOutletContext<ProjectContextType>();
  const { lastEvent } = useEventSource();
  const { usage, subscription, refetch: refetchUserPlan } = useUserPlan();
  const navigate = useNavigate();

  // Form state
  const [selectedSources, setSelectedSources] = useState<string[]>([]);
  const [topic, setTopic] = useState('');
  const [channel, setChannel] = useState<'blog' | 'linkedin' | 'facebook'>('blog');
  const [customInstructions, setCustomInstructions] = useState('');
  const [includeImagePlaceholder, setIncludeImagePlaceholder] = useState(false);
  const [linkAttachment, setLinkAttachment] = useState('');
  const [voice, setVoice] = useState<string>(VoicePreset.PROFESSIONAL);
  const [targetLength, setTargetLength] = useState<'snippet' | 'feature' | 'deep-dive' | 'pillar'>('feature');
  const [linkingConfig, setLinkingConfig] = useState({
    enableInternalLinking: true,
    enableExternalLinking: true,
    internalLinksPerK: { min: 2, max: 4 },
    externalLinksPerK: { min: 1, max: 2 },
  });

  // Template state
  const [showTemplateSelector, setShowTemplateSelector] = useState(false);
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null);
  const [templateVariables, setTemplateVariables] = useState<VariableValues>({});
  const [generationMode, setGenerationMode] = useState<'scratch' | 'template'>('scratch');

  // Generation state
  const [generating, setGenerating] = useState(false);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [progressMessage, setProgressMessage] = useState('');
  const [generationStartTime, setGenerationStartTime] = useState<Date | null>(null);

  // Success modal state
  const [showSuccessModal, setShowSuccessModal] = useState(false);
  const [generatedPost, setGeneratedPost] = useState<Post | null>(null);

  // Quota exceeded modal state
  const [showQuotaModal, setShowQuotaModal] = useState(false);
  const [quotaDetail, setQuotaDetail] = useState<{
    message: string;
    remaining?: number;
    limit?: number;
    code?: string;
  } | null>(null);

  // Internal links count
  const [internalLinksCount, setInternalLinksCount] = useState(0);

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

  // Redirect to billing if quota exceeded (but not for unlimited plans)
  useEffect(() => {
    if (usage && usage.words_limit !== -1 && usage.words_remaining <= 0) {
      toast.error('You have reached your monthly word limit. Please upgrade your plan.');
      navigate('/billing');
    }
  }, [usage, navigate]);

  // Check for active jobs on mount
  useEffect(() => {
    if (projectId) {
      checkActiveJobs();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  // Listen for SSE events
  useEffect(() => {
    if (!lastEvent || !activeJobId) return;
    if (lastEvent.jobId !== activeJobId) return;

    if (lastEvent.type === 'job_update') {
      setProgress((lastEvent.progress || 0) * 100);
      setProgressMessage(lastEvent.message || '');
    } else if (lastEvent.type === 'queued_for_processing') {
      // AI provider is experiencing issues - job is queued
      setProgress(0);
      setProgressMessage(lastEvent.message || 'AI provider experiencing issues. Your request is queued and will process automatically when restored.');
      toast('Generation queued due to service issues. Will resume automatically.', {
        duration: 5000,
        icon: <Clock className="h-4 w-4" />
      });
    } else if (lastEvent.type === 'job_complete') {
      if (lastEvent.postId) {
        postService.getPost(lastEvent.postId)
          .then(post => {
            setPosts(prev => [post, ...prev]);
            setGeneratedPost(post);
            setShowSuccessModal(true);
            resetGenerationState();

            // Refresh usage with a small delay to ensure DB has been updated
            setTimeout(() => {
              refetchUserPlan().catch(err => {
                log.error('Failed to refetch usage', { error: err });
              });
            }, 500);
          })
          .catch(() => {
            toast.error('Post generated but failed to load. Please refresh.');
            resetGenerationState();
            refreshPosts();
          });
      }
    } else if (lastEvent.type === 'job_failed') {
      toast.error(`Generation failed: ${lastEvent.error || 'Unknown error'}`);
      resetGenerationState();
    }
  }, [lastEvent, activeJobId, setPosts, refetchUserPlan, refreshPosts]);

  const checkActiveJobs = async () => {
    if (!projectId) return;

    try {
      const activeJobs = await jobService.getActiveJobs(projectId);
      const activeGenerationJob = activeJobs.find(
        job => job.jobType === 'POST_GENERATION' && (job.status === 'RUNNING' || job.status === 'PENDING' || job.status === 'QUEUED_FOR_PROCESSING')
      );

      if (activeGenerationJob) {
        setActiveJobId(activeGenerationJob.id);
        setGenerating(true);
        setProgress(activeGenerationJob.progress * 100);
        setGenerationStartTime(new Date());

        const lastLog = activeGenerationJob.logs[activeGenerationJob.logs.length - 1];
        setProgressMessage(lastLog || 'Generation in progress...');

        toast.success('Resuming post generation tracking', { duration: 2000 });
      }
    } catch (err) {
      log.error('Error checking active jobs', { error: err, projectId });
    }
  };

  const resetGenerationState = () => {
    setActiveJobId(null);
    setGenerating(false);
    setProgress(0);
    setProgressMessage('');
    setGenerationStartTime(null);
  };

  // Validate if form is ready to submit
  const isFormValid = (): boolean => {
    if (generationMode === 'template') {
      // Template mode: check if template is selected and all required variables are filled
      if (!selectedTemplate) return false;

      const requiredVariables = selectedTemplate.structure.variables.filter(v => v.required);
      return requiredVariables.every(variable => {
        const value = templateVariables[variable.name];
        return value !== undefined && value !== null && String(value).trim() !== '';
      });
    } else {
      // Scratch mode: check if topic is filled
      return topic.trim() !== '';
    }
  };

  const handleGeneratePost = async () => {
    if (!projectId) return;

    // Build the final topic/prompt based on generation mode
    let finalTopic = '';

    if (generationMode === 'template') {
      // Template mode: Apply variables to template
      if (!selectedTemplate) {
        toast.error('Please select a template');
        return;
      }

      // Apply variables to template prompt
      let templatePrompt = selectedTemplate.structure.promptTemplate;
      Object.entries(templateVariables).forEach(([key, value]) => {
        templatePrompt = templatePrompt.replace(new RegExp(`{{${key}}}`, 'g'), String(value));
      });

      finalTopic = templatePrompt;
    } else {
      // Scratch mode: Use topic field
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

      finalTopic = topic.trim();
    }

    try {
      setGenerating(true);
      setProgress(0);
      setProgressMessage('Starting generation...');
      setGenerationStartTime(new Date());

      const response = await postService.generatePost({
        projectId,
        topic: finalTopic,
        sourceIds: selectedSources.length > 0 ? selectedSources : undefined,
        voice,
        customInstructions: generationMode === 'scratch' ? (customInstructions.trim() || undefined) : undefined,
        targetLength,
        // Disable linking for free users
        linkingConfig: subscription?.plan_type === 'free' ? {
          enableInternalLinking: false,
          enableExternalLinking: false,
          internalLinksPerK: { min: 0, max: 0 },
          externalLinksPerK: { min: 0, max: 0 },
        } : linkingConfig,
        channel, // Content channel (blog, linkedin, facebook)
        includeImagePlaceholder: includeImagePlaceholder,
        linkAttachment: linkAttachment.trim() ? linkAttachment.trim() : undefined,
      });

      setActiveJobId(response.jobId);

      // Don't reset form yet - wait for completion
    } catch (err: unknown) {
      const axiosErr = err as { response?: { status?: number; data?: { detail?: { jobId?: string; message?: string; code?: string; remaining?: number; limit?: number; upgrade_url?: string } | string } } };

      if (axiosErr?.response?.status === 409 && axiosErr.response.data?.detail) {
        // Handle 409 — an existing generation is already in progress
        const detail = axiosErr.response.data.detail as { jobId?: string };
        if (detail.jobId) {
          setActiveJobId(detail.jobId);
          setProgress(0);
          setProgressMessage('Resuming existing generation...');
          toast.success('A generation is already in progress \u2014 resuming tracking', { duration: 3000 });
          return;
        }
      }

      if (axiosErr?.response?.status === 402) {
        // Handle 402 — quota/payment required with a proper modal
        const detail = axiosErr.response.data?.detail;
        const parsed = typeof detail === 'object' ? detail : { message: typeof detail === 'string' ? detail : 'Usage limit reached' };
        setQuotaDetail({
          message: parsed?.message || 'You have reached your usage limit for this billing period.',
          remaining: parsed?.remaining,
          limit: parsed?.limit,
          code: parsed?.code,
        });
        setShowQuotaModal(true);
        resetGenerationState();
      } else {
        toast.error(err instanceof Error ? err.message : 'Failed to generate post');
        resetGenerationState();
      }
    }
  };

  const resetFormFields = () => {
    setTopic('');
    setChannel('blog');
    setCustomInstructions('');
    setIncludeImagePlaceholder(false);
    setLinkAttachment('');
    setSelectedSources([]);
    setVoice('Professional');
    setTargetLength('feature');
    // Reset template state
    setSelectedTemplate(null);
    setTemplateVariables({});
    setGenerationMode('scratch');
  };

  // Template handlers
  const handleTemplateSelect = (template: Template, variables: VariableValues) => {
    setSelectedTemplate(template);
    setTemplateVariables(variables);
    setGenerationMode('template');
    setShowTemplateSelector(false);
  };

  const handleClearTemplate = () => {
    setSelectedTemplate(null);
    setTemplateVariables({});
    setGenerationMode('scratch');
  };

  const handleViewPost = () => {
    setShowSuccessModal(false);
    // Navigate to the specific post detail page
    if (generatedPost) {
      navigate(`/posts/${generatedPost.id}`);
    }
  };

  const handleGenerateAnother = () => {
    setShowSuccessModal(false);
    setGeneratedPost(null);
    resetFormFields();
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleCancelGeneration = async () => {
    if (!activeJobId) return;

    try {
      await jobService.cancelJob(activeJobId);
      toast.success('Generation cancelled');
      resetGenerationState();
      refreshPosts();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to cancel generation');
    }
  };

  return (
    <div className="max-w-4xl mx-auto">
      {/* Main Generation Form */}
      <div className="card border-2 border-blue-200 bg-blue-50">
        <h2 className="text-xl font-bold text-gray-900 mb-6">Generate Post</h2>

        {/* Two-Path Generation: Template OR Scratch */}
        {subscription && subscription.plan_type !== 'free' && (
          <>
            {/* PATH 1: Start with a Template (STARTER+ only) */}
            <div className={`mb-6 transition-all ${generationMode === 'template' ? 'opacity-100' : 'opacity-60 hover:opacity-80'}`}>
              <div className="p-4 bg-white rounded-lg border-2 border-blue-300">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <FileText className="w-5 h-5 text-blue-600" />
                    <h3 className="font-semibold text-gray-900">Start with a Template</h3>
                    <span className="text-xs px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full font-medium">
                      STARTER+
                    </span>
                  </div>
                  {selectedTemplate && (
                    <button
                      onClick={handleClearTemplate}
                      className="text-sm text-red-600 hover:text-red-700 flex items-center gap-1"
                      disabled={generating}
                    >
                      <X className="w-4 h-4" />
                      Clear Template
                    </button>
                  )}
                </div>

                {!selectedTemplate ? (
                  <>
                    <p className="text-sm text-gray-600 mb-3">
                      Use a pre-built template to speed up your content creation
                    </p>
                    <button
                      onClick={() => setShowTemplateSelector(true)}
                      className="inline-flex items-center px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                      disabled={generating}
                    >
                      <FileText className="w-4 h-4 mr-2" />
                      Browse Templates
                    </button>
                  </>
                ) : (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-blue-700 bg-blue-50 px-3 py-1 rounded">
                        {selectedTemplate.name}
                      </span>
                      <span className="text-xs text-gray-500">
                        {selectedTemplate.structure.variables.length} variable{selectedTemplate.structure.variables.length !== 1 ? 's' : ''} configured
                      </span>
                    </div>
                    <p className="text-xs text-gray-600">{selectedTemplate.description}</p>
                  </div>
                )}
              </div>
            </div>

            {/* OR Divider */}
            <div className="relative mb-6">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-300"></div>
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-4 bg-blue-50 text-gray-500 font-medium">OR</span>
              </div>
            </div>
          </>
        )}

        {/* PATH 2: Start from Scratch */}
        <div className={`transition-all ${generationMode === 'scratch' || !selectedTemplate ? 'opacity-100' : 'opacity-50'}`}>
          <div className="mb-4">
            {subscription && subscription.plan_type !== 'free' && (
              <h3 className="text-sm font-semibold text-gray-700 mb-3">Start from Scratch</h3>
            )}

            {/* Topic Input - Only show in scratch mode or if no template selected */}
            {(generationMode === 'scratch' || !selectedTemplate) && (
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
                  disabled={generating}
                />
                <p className="text-xs text-gray-500 mt-1">{topic.length}/200 characters</p>
              </div>
            )}
          </div>
        </div>

        {/* Common Fields (Channel, Voice, etc.) - Always visible */}
        {/* Channel Selection */}
        <div className="mb-4">
          <label htmlFor="channel" className="block text-sm font-semibold text-gray-900 mb-2">
            Content Channel
          </label>
          <select
            id="channel"
            value={channel}
            onChange={(e) => setChannel(e.target.value as typeof channel)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            disabled={generating}
          >
            <option value="blog">Blog Post - Long-form SEO content for your website</option>
            <option value="linkedin">LinkedIn Post - Professional networking content (3,000 char limit)</option>
            <option value="facebook">Facebook Post - Social media engagement content (63,206 char limit)</option>
          </select>
          {channel === 'linkedin' && (
            <p className="text-xs text-blue-600 mt-2 flex items-center gap-1">
              <Lightbulb className="w-3 h-3 flex-shrink-0" />
              <span className="font-medium">LinkedIn Tip:</span> Posts perform best at 1,000-1,500 characters. Consider shorter, punchier content with line breaks for readability.
            </p>
          )}
          {channel === 'facebook' && (
            <p className="text-xs text-blue-600 mt-2 flex items-center gap-1">
              <Lightbulb className="w-3 h-3 flex-shrink-0" />
              <span className="font-medium">Facebook Tip:</span> Posts under 250 characters get higher engagement. Use visuals and ask questions to drive interaction.
            </p>
          )}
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
            disabled={generating}
          >
            {(() => {
              const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
              return getVoiceOptions(userPlan).map((option) => (
                <option
                  key={option.value}
                  value={option.value}
                  disabled={option.locked}
                >
                  {option.locked && '[LOCKED] '}
                  {option.label} - {option.description}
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
            onChange={(e) => setTargetLength(e.target.value as typeof targetLength)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            disabled={generating}
          >
            {channel === 'blog' ? (
              <>
                <option value="snippet">Snippet (300-500 words) - Quick insight, ~2-3 min read</option>
                <option value="feature">Feature (800-1200 words) - Standard article, ~4-6 min read</option>
                <option value="deep-dive">Deep Dive (1500-2000 words) - Comprehensive guide, ~8-10 min read</option>
                <option value="pillar">Pillar (2500+ words) - Evergreen content, ~12+ min read</option>
              </>
            ) : channel === 'linkedin' ? (
              <>
                <option value="snippet">Short (500-800 characters) - Quick update or thought</option>
                <option value="feature">Standard (1,000-1,500 characters) - Engaging post with value</option>
                <option value="deep-dive">Long (2,000-3,000 characters) - In-depth insight or story</option>
              </>
            ) : (
              <>
                <option value="snippet">Short (100-250 characters) - Quick update or question</option>
                <option value="feature">Standard (250-500 characters) - Story or announcement</option>
                <option value="deep-dive">Long (500-1,000 characters) - Detailed post with context</option>
              </>
            )}
          </select>
          {channel !== 'blog' && (
            <p className="text-xs text-gray-500 mt-1">
              Character counts are approximate. Actual length will be optimized for {channel === 'linkedin' ? 'LinkedIn' : 'Facebook'} engagement.
            </p>
          )}
        </div>

        {/* Custom Instructions - Only show in scratch mode */}
        {(generationMode === 'scratch' || !selectedTemplate) && (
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
              disabled={generating}
            />
            <p className="text-xs text-gray-500 mt-1">{customInstructions.length}/2000 characters</p>
          </div>
        )}

        {/* Content Enhancement Options */}
        <div className="mb-4 p-4 bg-gray-50 rounded-lg border border-gray-200 space-y-4">
          <h3 className="text-sm font-semibold text-gray-900 mb-3">
            {channel === 'blog' ? 'Content Enhancement' : `${channel === 'linkedin' ? 'LinkedIn' : 'Facebook'} Post Options`}
          </h3>

          {/* Image Placeholder */}
          <div className="flex items-start gap-3">
            <input
              type="checkbox"
              id="includeImagePlaceholder"
              checked={includeImagePlaceholder}
              onChange={(e) => setIncludeImagePlaceholder(e.target.checked)}
              disabled={generating}
              className="mt-1 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <div className="flex-1">
              <label htmlFor="includeImagePlaceholder" className="text-sm font-medium text-gray-900 cursor-pointer">
                Include AI Image Placeholder
              </label>
              <p className="text-xs text-gray-600 mt-1">
                {channel === 'blog'
                  ? 'Adds AI-generated markdown image placeholders with SEO-optimized descriptions. Replace with actual images when publishing.'
                  : 'Adds an AI-generated [IMAGE: description] tag with a contextual 2-sentence description of what visual would best accompany your content. Replace with an actual image when publishing.'
                }
              </p>
            </div>
          </div>

          {/* Link Attachment */}
          <div>
            <label htmlFor="linkAttachment" className="block text-sm font-medium text-gray-900 mb-1.5">
              Link Attachment (Optional)
            </label>
            <input
              type="url"
              id="linkAttachment"
              value={linkAttachment}
              onChange={(e) => setLinkAttachment(e.target.value)}
              placeholder="https://example.com/article"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              disabled={generating}
            />
            <p className="text-xs text-gray-600 mt-1">
              {channel === 'blog'
                ? 'Add a URL to reference or cite. Will be included as a contextual link within the content.'
                : 'Add a URL to include as a link preview. The platform will automatically generate a preview card with title, description, and thumbnail.'
              }
            </p>
          </div>
        </div>

        {/* Source Selection */}
        {sources.length > 0 && (
          <div className="mb-4">
            <label className="block text-sm font-semibold text-gray-900 mb-2">
              Ground with Sources (Optional)
            </label>
            <div className="max-h-40 overflow-y-auto border border-gray-300 rounded-lg p-3 bg-white">
              {sources.map((source) => (
                <label key={source.id} className="flex items-center gap-2 p-2 hover:bg-gray-50 rounded cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedSources.includes(source.id)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedSources(prev => [...prev, source.id]);
                      } else {
                        setSelectedSources(prev => prev.filter(id => id !== source.id));
                      }
                    }}
                    disabled={generating}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">{source.filename}</span>
                </label>
              ))}
            </div>
            {selectedSources.length > 0 && (
              <p className="text-xs text-blue-600 mt-1">
                {selectedSources.length} source{selectedSources.length !== 1 ? 's' : ''} selected
              </p>
            )}
          </div>
        )}

        {/* Linking Configuration */}
        <div className="mb-4 p-4 bg-white border border-gray-200 rounded-lg relative">
          {subscription?.plan_type === 'free' && (
            <div className="absolute inset-0 bg-gray-50/80 backdrop-blur-[1px] rounded-lg flex items-center justify-center z-10">
              <div className="bg-white border-2 border-blue-500 rounded-lg p-6 max-w-md shadow-lg">
                <div className="text-center">
                  <svg className="w-12 h-12 text-blue-600 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                  </svg>
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">
                    Automatic Linking - Pro Feature
                  </h3>
                  <p className="text-sm text-gray-600 mb-4">
                    Upgrade to Starter or higher to automatically insert internal and external links during post generation.
                  </p>
                  <button
                    onClick={() => navigate('/billing')}
                    className="btn btn-primary w-full"
                  >
                    Upgrade to Unlock
                  </button>
                </div>
              </div>
            </div>
          )}
          <LinkingConfigForm
            config={linkingConfig}
            onChange={setLinkingConfig}
            disabled={generating || subscription?.plan_type === 'free'}
            availablePostsCount={internalLinksCount}
            hasExternalLinks={false}
          />
        </div>

        {/* Generate Button */}
        <button
          onClick={handleGeneratePost}
          disabled={!isFormValid() || generating}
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

        {selectedSources.length === 0 && !generating && sources.length > 0 && (
          <p className="text-sm text-gray-600 mt-3 text-center flex items-center justify-center gap-2">
            <Lightbulb className="w-4 h-4 flex-shrink-0" />
            <span><strong>Tip:</strong> Select source files above to ground your post with specific information.</span>
          </p>
        )}
      </div>

      {/* Generation Blocking Modal */}
      <GenerationBlockingModal
        isOpen={generating}
        progress={progress}
        message={progressMessage}
        startTime={generationStartTime}
        onCancel={handleCancelGeneration}
      />

      {/* Success Modal */}
      <PostGenerationSuccessModal
        isOpen={showSuccessModal}
        post={generatedPost}
        onViewPost={handleViewPost}
        onGenerateAnother={handleGenerateAnother}
        onClose={() => setShowSuccessModal(false)}
      />

      {/* Template Selector Modal */}
      <TemplateSelector
        isOpen={showTemplateSelector}
        onClose={() => setShowTemplateSelector(false)}
        onSelect={handleTemplateSelect}
      />

      {/* Quota Exceeded Modal */}
      {showQuotaModal && quotaDetail && (
        <>
          <div className="fixed inset-0 bg-black/50 z-40" onClick={() => setShowQuotaModal(false)} />
          <div className="fixed inset-0 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-xl shadow-2xl max-w-md w-full p-6">
              <div className="text-center">
                <div className="mx-auto flex items-center justify-center h-14 w-14 rounded-full bg-amber-100 mb-4">
                  <AlertTriangle className="h-7 w-7 text-amber-600" />
                </div>

                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {quotaDetail.code === 'SUBSCRIPTION_INACTIVE'
                    ? 'Subscription Inactive'
                    : quotaDetail.code === 'BILLING_CYCLE_EXPIRED'
                      ? 'Billing Cycle Expired'
                      : 'Word Limit Reached'}
                </h3>

                <p className="text-gray-600 mb-4">
                  {quotaDetail.message}
                </p>

                {quotaDetail.limit !== undefined && quotaDetail.remaining !== undefined && (
                  <div className="bg-gray-50 rounded-lg p-4 mb-4">
                    <div className="flex justify-between text-sm mb-2">
                      <span className="text-gray-500">Words used</span>
                      <span className="font-medium text-gray-900">
                        {(quotaDetail.limit - quotaDetail.remaining).toLocaleString()} / {quotaDetail.limit.toLocaleString()}
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-red-500 h-2 rounded-full transition-all"
                        style={{ width: `${Math.min(100, ((quotaDetail.limit - quotaDetail.remaining) / quotaDetail.limit) * 100)}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500 mt-2">
                      {quotaDetail.remaining.toLocaleString()} words remaining this period
                    </p>
                  </div>
                )}

                <div className="flex gap-3">
                  <a
                    href="/billing"
                    className="flex-1 bg-primary-600 hover:bg-primary-700 text-white text-center py-2.5 px-4 rounded-lg font-medium transition-colors"
                  >
                    Upgrade Plan
                  </a>
                  <button
                    onClick={() => setShowQuotaModal(false)}
                    className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 py-2.5 px-4 rounded-lg font-medium transition-colors"
                  >
                    Close
                  </button>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
