import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Sparkles, Loader2, Check, Table, Archive, ArrowLeft } from 'lucide-react';
import { projectService, Project } from '../services/projectService';
import { sourceService, Source } from '../services/sourceService';
import { postService, Post } from '../services/postService';
import { jobService } from '../services/jobService';
import { useEventSource } from '../hooks/useEventSource';
import { useUserPlan } from '../hooks/useUserPlan';

export function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();

  const [project, setProject] = useState<Project | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [posts, setPosts] = useState<Post[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [selectedSources, setSelectedSources] = useState<string[]>([]);

  // Brief-first form fields
  const [topic, setTopic] = useState('');
  const [customInstructions, setCustomInstructions] = useState('');
  const [voice, setVoice] = useState<'Professional' | 'Casual' | 'Witty' | 'Technical'>('Professional');
  const [targetLength, setTargetLength] = useState<'short' | 'medium' | 'long'>('medium');

  // Real-time SSE updates
  const { lastEvent } = useEventSource();

  // Usage tracking - refetch after post generation
  const { refetch: refetchUserPlan } = useUserPlan();
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [progressMessage, setProgressMessage] = useState('');

  useEffect(() => {
    if (projectId) {
      loadProjectData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  // Listen for SSE events for active job
  useEffect(() => {
    if (!lastEvent || !activeJobId) return;

    // Only process events for our active job
    if (lastEvent.jobId !== activeJobId) return;

    console.log('[ProjectDetail] SSE Event:', lastEvent.type, lastEvent);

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
            toast.success('Post generated successfully!');

            // Refetch usage data to update counters
            refetchUserPlan().catch(err => {
              console.error('[ProjectDetail] Failed to refetch usage:', err);
            });
          })
          .catch(err => {
            console.error('[ProjectDetail] Failed to fetch completed post:', err);
            toast.error('Post generated but failed to load. Please refresh the page.');
            setActiveJobId(null);
            setGenerating(false);

            // Still refetch usage even if post fetch fails
            refetchUserPlan().catch(err => {
              console.error('[ProjectDetail] Failed to refetch usage:', err);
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
        job => job.jobType === 'POST_GENERATION' && (job.status === 'RUNNING' || job.status === 'PENDING')
      );

      if (activeGenerationJob) {
        console.log('[ProjectDetail] Found active job on load:', activeGenerationJob.id);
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
      console.error('[ProjectDetail] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    if (!projectId || !event.target.files || event.target.files.length === 0) {
      return;
    }

    const file = event.target.files[0];
    const maxSize = 10 * 1024 * 1024; // 10MB

    if (file.size > maxSize) {
      toast.error('File size must be less than 10MB');
      return;
    }

    try {
      setUploading(true);
      const newSource = await sourceService.uploadSource(projectId, file);
      setSources([...sources, newSource]);
      toast.success(`Uploaded ${file.name}`);
      // Reset file input
      event.target.value = '';
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to upload file');
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteSource = async (sourceId: string) => {
    if (!confirm('Are you sure you want to delete this source?')) {
      return;
    }

    try {
      await sourceService.deleteSource(sourceId);
      setSources(sources.filter(s => s.id !== sourceId));
      setSelectedSources(selectedSources.filter(id => id !== sourceId));
      toast.success('Source deleted');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to delete source');
    }
  };

  const handleGeneratePost = async () => {
    if (!projectId) return;

    // Validate topic is provided
    if (!topic.trim()) {
      toast.error('Please enter a topic for your post');
      return;
    }

    try {
      setGenerating(true);
      setProgress(0);
      setProgressMessage('Starting generation...');

      const response = await postService.generatePost({
        projectId,
        topic: topic.trim(),
        sourceIds: selectedSources.length > 0 ? selectedSources : undefined,
        voice,
        customInstructions: customInstructions.trim() || undefined,
        targetLength,
      });

      // Track job ID for SSE event matching
      setActiveJobId(response.jobId);

      // Reset form
      setSelectedSources([]);
      setTopic('');
      setCustomInstructions('');

      // No polling - SSE events will update progress and completion!
      console.log('[ProjectDetail] Post generation started, job ID:', response.jobId);

    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to generate post');
      setGenerating(false);
      setProgress(0);
      setProgressMessage('');
    }
  };

  const toggleSourceSelection = (sourceId: string) => {
    setSelectedSources(prev =>
      prev.includes(sourceId)
        ? prev.filter(id => id !== sourceId)
        : [...prev, sourceId]
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <p className="text-gray-600">Loading project...</p>
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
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

      const response = await fetch(
        `http://localhost:8000/api/v1/posts/projects/${projectId}/export?format=${format}`,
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
      console.error('ZIP export error:', error);
      toast.error('Failed to export ZIP', { id: 'zip-export' });
    }
  };

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Navigation Bar */}
      <nav className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <Link to="/dashboard" className="text-blue-600 hover:text-blue-700 mr-4 flex items-center gap-2">
                <ArrowLeft className="w-4 h-4" />
                Back
              </Link>
              <h1 className="text-xl font-bold text-gray-900">{project.name}</h1>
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

          {/* Generate Post Section - Primary Focus */}
          <div className="card border-2 border-blue-200 bg-blue-50">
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
                onChange={(e) => setVoice(e.target.value as 'Professional' | 'Casual' | 'Witty' | 'Technical')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="Professional">Professional - Clear, authoritative, formal</option>
                <option value="Casual">Casual - Friendly, conversational, relaxed</option>
                <option value="Witty">Witty - Clever, engaging, humorous</option>
                <option value="Technical">Technical - Precise, detailed, expert-level</option>
              </select>
            </div>

            {/* Target Length */}
            <div className="mb-4">
              <label htmlFor="targetLength" className="block text-sm font-semibold text-gray-900 mb-2">
                Target Length
              </label>
              <select
                id="targetLength"
                value={targetLength}
                onChange={(e) => setTargetLength(e.target.value as 'short' | 'medium' | 'long')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="short">Short (500-800 words) - Quick read, ~3-5 min</option>
                <option value="medium">Medium (1000-1500 words) - Standard depth, ~6-8 min</option>
                <option value="long">Long (2000-3000 words) - Comprehensive, ~10-15 min</option>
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
                maxLength={500}
              />
              <p className="text-xs text-gray-500 mt-1">{customInstructions.length}/500 characters</p>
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
            {generating && progress > 0 && (
              <div className="mt-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-semibold text-blue-900">
                    {progressMessage || 'Processing...'}
                  </span>
                  <span className="text-sm font-bold text-blue-700">
                    {Math.round(progress)}%
                  </span>
                </div>
                <div className="w-full bg-blue-200 rounded-full h-2.5">
                  <div
                    className="bg-blue-600 h-2.5 rounded-full transition-all duration-300 ease-out"
                    style={{ width: `${progress}%` }}
                  ></div>
                </div>
              </div>
            )}

            {selectedSources.length === 0 && !generating && (
              <p className="text-sm text-gray-600 mt-3 text-center">
                💡 <strong>Tip:</strong> For more accurate content, select source files below to ground your post with specific information.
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
                href="/api/v1/posts/bulk-template"
                download="bulk-generation-template.csv"
                className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
              >
                <Archive className="w-4 h-4" />
                Download Template
              </a>
            </div>
          </div>

          {/* Sources Section - Secondary */}
          <div className="card">
            <div className="flex justify-between items-center mb-4">
              <div>
                <h2 className="text-lg font-bold text-gray-900">Source Files (Optional)</h2>
                <p className="text-sm text-gray-600">Upload documents to ground your posts with factual content</p>
              </div>
              <label className="btn btn-secondary cursor-pointer">
                {uploading ? 'Uploading...' : '+ Upload File'}
                <input
                  type="file"
                  className="hidden"
                  accept=".pdf,.docx,.md,.csv"
                  onChange={handleFileUpload}
                  disabled={uploading}
                />
              </label>
            </div>

            {sources.length === 0 ? (
              <p className="text-gray-600 text-center py-8">
                No sources yet. Upload PDF, DOCX, MD, or CSV files to ground your posts.
              </p>
            ) : (
              <>
                <div className="space-y-2">
                  {sources.map((source) => (
                    <div
                      key={source.id}
                      className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100"
                    >
                      <div className="flex items-center gap-3">
                        <input
                          type="checkbox"
                          checked={selectedSources.includes(source.id)}
                          onChange={() => toggleSourceSelection(source.id)}
                          className="w-4 h-4"
                          title="Select to use this source in generation"
                        />
                        <div>
                          <p className="font-medium text-gray-900">{source.filename}</p>
                          <p className="text-sm text-gray-500">
                            {(source.fileSize / 1024).toFixed(1)} KB
                            {source.wordCount && ` • ${source.wordCount.toLocaleString()} words`}
                          </p>
                        </div>
                      </div>
                      <button
                        onClick={() => handleDeleteSource(source.id)}
                        className="btn btn-danger text-sm"
                      >
                        Delete
                      </button>
                    </div>
                  ))}
                </div>
                {selectedSources.length > 0 && (
                  <p className="text-sm text-blue-600 mt-3 font-medium flex items-center gap-1.5">
                    <Check className="w-4 h-4" />
                    {selectedSources.length} source{selectedSources.length !== 1 ? 's' : ''} selected for grounding
                  </p>
                )}
              </>
            )}
          </div>

          {/* Generated Posts Section */}
          <div className="card">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-lg font-bold text-gray-900">Generated Posts</h2>
              {posts.length > 0 && (
                <div className="flex gap-2">
                  <button
                    onClick={handleExportCSV}
                    className="flex items-center gap-2 px-4 py-2 text-sm text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-lg transition-colors"
                    title="Export posts metadata as CSV"
                  >
                    <Table className="w-4 h-4" />
                    Export CSV
                  </button>
                  <button
                    onClick={() => handleExportZIP('markdown')}
                    className="flex items-center gap-2 px-4 py-2 text-sm text-green-600 hover:text-green-700 hover:bg-green-50 rounded-lg transition-colors"
                    title="Export all posts as ZIP archive"
                  >
                    <Archive className="w-4 h-4" />
                    Export ZIP
                  </button>
                </div>
              )}
            </div>

            {posts.length === 0 ? (
              <p className="text-gray-600 text-center py-8">
                No posts yet. Select sources above and generate your first post!
              </p>
            ) : (
              <div className="space-y-4">
                {posts.map((post) => (
                  <div key={post.id} className="card hover:shadow-lg transition-shadow">
                    <h3 className="font-bold text-lg text-gray-900 mb-2">
                      {post.title || 'Untitled Post'}
                    </h3>
                    <p className="text-gray-600 text-sm mb-3 line-clamp-3">
                      {post.bodyMd ? post.bodyMd.substring(0, 200) + '...' : 'No content available'}
                    </p>
                    <div className="flex gap-2 text-xs text-gray-500 mb-3">
                      <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded">
                        {post.status}
                      </span>
                      {post.wordCount > 0 && (
                        <span className="px-2 py-1 bg-green-100 text-green-700 rounded">
                          {post.wordCount} words
                        </span>
                      )}
                    </div>
                    <button
                      onClick={() => navigate(`/posts/${post.id}`)}
                      className="btn btn-secondary text-sm"
                    >
                      View Full Post
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
