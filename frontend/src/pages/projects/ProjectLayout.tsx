/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { useParams, Link, Outlet } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import toast from 'react-hot-toast';
import { projectService, Project } from '../../services/projectService';
import { sourceService, Source } from '../../services/sourceService';
import { postService, Post } from '../../services/postService';
import { useEventSource } from '../../hooks/useEventSource';
import { useUserPlan } from '../../hooks/useUserPlan';
import { ProjectTabNavigation } from '../../components/projects/ProjectTabNavigation';
import { Skeleton } from '../../components/common/Skeleton';
import { Header } from '../../components/layout/Header';
import { Breadcrumb } from '../../components/common/Breadcrumb';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'ProjectLayout' });

/**
 * Context type for project data shared across all tabs
 */
export interface ProjectContextType {
  project: Project;
  sources: Source[];
  posts: Post[];
  setSources: React.Dispatch<React.SetStateAction<Source[]>>;
  setPosts: React.Dispatch<React.SetStateAction<Post[]>>;
  loading: boolean;
  refreshProject: () => Promise<void>;
  refreshSources: () => Promise<void>;
  refreshPosts: () => Promise<void>;
}

/**
 * ProjectLayout Component
 *
 * Provides shared layout and context for all project pages.
 * Handles data fetching, loading states, and real-time updates.
 */
export function ProjectLayout() {
  const { projectId } = useParams<{ projectId: string }>();

  const [project, setProject] = useState<Project | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [posts, setPosts] = useState<Post[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Real-time SSE updates
  const { lastEvent } = useEventSource();
  const { refetch: refetchUserPlan } = useUserPlan();

  // Load project data on mount
  useEffect(() => {
    if (projectId) {
      loadProjectData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  // Listen for SSE events for job completion
  useEffect(() => {
    if (!lastEvent || !projectId) return;

    if (lastEvent.type === 'job_complete' && lastEvent.postId) {
      // Refresh posts when a job completes
      postService.getPost(lastEvent.postId)
        .then(post => {
          setPosts(prev => [post, ...prev.filter(p => p.id !== post.id)]);
          toast.success('Post generated successfully!');

          // Refetch usage data
          refetchUserPlan().catch(err => {
            log.error('Failed to refetch usage', { error: err });
          });
        })
        .catch(err => {
          log.error('Failed to fetch completed post', { error: err, postId: lastEvent.postId });
          // Still refetch posts list as fallback
          postService.getPosts(projectId).then(setPosts).catch(err => {
            log.error('Failed to fetch posts fallback', { error: err, projectId });
          });
        });
    }
  }, [lastEvent, projectId, refetchUserPlan]);

  const loadProjectData = async () => {
    if (!projectId) return;

    try {
      setLoading(true);
      setError('');

      // Load project, sources, and posts in parallel
      const [projectData, sourcesData, postsData] = await Promise.all([
        projectService.getProject(projectId),
        sourceService.getSources(projectId),
        postService.getPosts(projectId),
      ]);

      setProject(projectData);
      setSources(sourcesData);
      setPosts(postsData);
    } catch (err) {
      log.error('Load error', { error: err, projectId });
      setError('Failed to load project data');
      toast.error('Failed to load project');
    } finally {
      setLoading(false);
    }
  };

  const refreshProject = async () => {
    if (!projectId) return;
    try {
      const projectData = await projectService.getProject(projectId);
      setProject(projectData);
    } catch (err) {
      log.error('Refresh project error', { error: err, projectId });
      toast.error('Failed to refresh project');
    }
  };

  const refreshSources = async () => {
    if (!projectId) return;
    try {
      const sourcesData = await sourceService.getSources(projectId);
      setSources(sourcesData);
    } catch (err) {
      log.error('Refresh sources error', { error: err, projectId });
      toast.error('Failed to refresh sources');
    }
  };

  const refreshPosts = async () => {
    if (!projectId) return;
    try {
      const postsData = await postService.getPosts(projectId);
      setPosts(postsData);
    } catch (err) {
      log.error('Refresh posts error', { error: err, projectId });
      toast.error('Failed to refresh posts');
    }
  };

  // Loading skeleton
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Header />
        <div className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-4 h-16">
              <Skeleton className="h-8 w-48" />
            </div>
          </div>
        </div>
        <ProjectTabNavigation />
        <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
          <div className="px-4 py-6 sm:px-0 space-y-6">
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-64 w-full" />
          </div>
        </main>
      </div>
    );
  }

  // Error state
  if (error || !project) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Header />
        <div className="flex items-center justify-center py-16">
          <div className="text-center">
            <p className="error-text mb-4">{error || 'Project not found'}</p>
            <Link to="/dashboard" className="btn btn-primary flex items-center justify-center gap-2">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
          </div>
        </div>
      </div>
    );
  }

  // Create context object to pass to child routes
  const projectContext: ProjectContextType = {
    project,
    sources,
    posts,
    setSources,
    setPosts,
    loading,
    refreshProject,
    refreshSources,
    refreshPosts,
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Main App Header with navigation */}
      <Header />

      {/* Project Context Bar with Breadcrumbs */}
      <div className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="py-4 space-y-2">
            {/* Enhanced Breadcrumb Navigation */}
            <Breadcrumb
              customItems={[
                { label: 'Dashboard', path: '/dashboard' },
                { label: 'Projects', path: '/projects' },
                { label: project.name, current: true }
              ]}
            />

            {/* Project Name - Prominent Display */}
            <h1 className="text-2xl font-bold text-gray-900">{project.name}</h1>
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <ProjectTabNavigation />

      {/* Main Content Area - Renders active tab */}
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 sm:px-0">
          {/* Pass context to child routes via Outlet */}
          <Outlet context={projectContext} />
        </div>
      </main>
    </div>
  );
}
