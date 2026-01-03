/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Central Dashboard Page
 * Main landing page showing recent projects, quick actions, and user guidance
 */
import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { useUserPlan } from '../hooks/useUserPlan';
import { useOrganization } from '../contexts/OrganizationContext';
import { Layout } from '../components/layout/Layout';
import { projectService, Project } from '../services/projectService';
import { CreateProjectModal } from '../components/CreateProjectModal';
import { ConfirmationModal } from '../components/ConfirmationModal';
import { AlertModal } from '../components/AlertModal';
import { userService, UserActivity, UserStats } from '../services/userService';
import { PostsChart } from '../components/dashboard/PostsChart';
import EmptyOrganizationState from '../components/organizations/EmptyOrganizationState';
import {
  SkeletonStatCard,
  SkeletonProjectCard,
  SkeletonListItem,
  SkeletonChart
} from '../components/common/Skeleton';
import { Card } from '../components/common';
import { AccessibleButton } from '../components/AccessibleButton';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'DashboardPage' });

export function DashboardPage() {
  const { user } = useAuth();
  const { usage, subscription } = useUserPlan(); // Use live billing data
  const { currentOrganization, organizations, isLoading: orgLoading, refreshOrganizations, switchOrganization } = useOrganization();
  const [projects, setProjects] = useState<Project[]>([]);
  const [recentActivity, setRecentActivity] = useState<UserActivity[]>([]);
  const [stats, setStats] = useState<UserStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [timeRange, setTimeRange] = useState<'today' | 'week' | 'month'>('today'); // Default to today
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [projectToDelete, setProjectToDelete] = useState<string | null>(null);
  const [alertMessage, setAlertMessage] = useState<string | null>(null);

  const getDaysFromTimeRange = () => {
    switch (timeRange) {
      case 'today':
        return 1;
      case 'week':
        return 7;
      case 'month':
        return 30;
      default:
        return 1;
    }
  };

  const loadDashboardData = useCallback(async () => {
    try {
      setIsLoading(true);

      const days = getDaysFromTimeRange();

      // Load recent projects, activities, and stats in parallel
      const [projectsData, activitiesData, statsData] = await Promise.all([
        projectService.getProjects(),
        userService.getActivity(8), // Get 8 most recent activities
        userService.getStats(days) // Get stats for selected time range
      ]);

      setProjects(projectsData.slice(0, 6)); // Show only 6 most recent
      setRecentActivity(activitiesData);
      setStats(statsData);
    } catch (error) {
      log.error('Error loading dashboard data', { error });
    } finally {
      setIsLoading(false);
    }
  }, [timeRange]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    document.title = 'Dashboard - Serelo';
    loadDashboardData();
  }, [loadDashboardData]);  const handleCreateProject = async (data: { name: string; description: string }) => {
    const newProject = await projectService.createProject(data);
    setProjects([newProject, ...projects.slice(0, 5)]); // Keep only 6 projects in view
    setIsModalOpen(false);

    // Add activity to local state (will be refreshed from API on next load)
    const newActivity: UserActivity = {
      id: Date.now().toString(),
      type: 'project_created',
      title: 'Created project',
      subtitle: newProject.name,
      timestamp: new Date().toISOString(),
      project_id: newProject.id,
    };
    setRecentActivity([newActivity, ...recentActivity.slice(0, 7)]);
  };

  const handleDeleteProject = async (id: string) => {
    setProjectToDelete(id);
    setShowDeleteConfirm(true);
  };

  const confirmDeleteProject = async () => {
    if (!projectToDelete) return;

    try {
      await projectService.deleteProject(projectToDelete);
      setProjects(projects.filter(p => p.id !== projectToDelete));
    } catch (err) {
      setAlertMessage(err instanceof Error ? err.message : 'Failed to delete project');
    } finally {
      setShowDeleteConfirm(false);
      setProjectToDelete(null);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-ZA', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'project_created':
        return (
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-100">
            <svg className="h-4 w-4 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
            </svg>
          </div>
        );
      case 'post_generated':
        return (
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-success-100">
            <svg className="h-4 w-4 text-success-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
            </svg>
          </div>
        );
      case 'source_uploaded':
        return (
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-info-100">
            <svg className="h-4 w-4 text-info-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
          </div>
        );
      case 'post_exported':
        return (
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-warning-100">
            <svg className="h-4 w-4 text-warning-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
        );
      default:
        return (
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-gray-100">
            <svg className="h-4 w-4 text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        );
    }
  };

  if (isLoading || orgLoading) {
    return (
      <Layout showBreadcrumbs={false}>
        <div className="space-y-8">
          {/* Welcome Header Skeleton */}
          <div className="mb-8">
            <div className="h-9 w-64 bg-gray-200 rounded animate-pulse mb-2"></div>
            <div className="h-5 w-96 bg-gray-200 rounded animate-pulse"></div>
          </div>

          {/* Stats Cards Skeleton */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            {Array.from({ length: 4 }).map((_, i) => (
              <SkeletonStatCard key={i} />
            ))}
          </div>

          {/* Chart Skeleton */}
          <SkeletonChart className="mb-8" />

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Recent Projects Skeleton */}
            <div className="lg:col-span-2">
              <div className="h-7 w-48 bg-gray-200 rounded animate-pulse mb-4"></div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Array.from({ length: 4 }).map((_, i) => (
                  <SkeletonProjectCard key={i} />
                ))}
              </div>
            </div>

            {/* Recent Activity Skeleton */}
            <div>
              <div className="h-7 w-48 bg-gray-200 rounded animate-pulse mb-4"></div>
              <div className="card">
                <div className="divide-y">
                  {Array.from({ length: 6 }).map((_, i) => (
                    <SkeletonListItem key={i} className="border-b-0" />
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  // Show empty organization state if user has no organizations
  if (!currentOrganization && organizations.length === 0) {
    return (
      <Layout showBreadcrumbs={false}>
        <EmptyOrganizationState
          onOrganizationCreated={async (organization) => {
            await refreshOrganizations(organization.id);
          }}
        />
      </Layout>
    );
  }

  return (
    <Layout showBreadcrumbs={false}>
      <div className="space-y-8" data-testid="dashboard-content">
        {/* Welcome Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">
            Welcome back, {user?.first_name || 'there'}!
          </h1>
          <p className="text-gray-600 mt-2">
            Here's what's happening with your content generation today.
          </p>
        </div>

        {/* Usage Warning */}
        {/* <UsageWarning className="mb-8" /> */}

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card variant="default" padding="default">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <svg className="h-8 w-8 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 7a2 2 0 012-2h10a2 2 0 012 2v2M5 11V9a2 2 0 012-2h10a2 2 0 012 2v2" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Projects</p>
                <p className="text-2xl font-bold text-gray-900">{stats?.totals.projects ?? projects.length}</p>
              </div>
            </div>
          </Card>

          <Card variant="default" padding="default">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <svg className="h-8 w-8 text-success-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Characters Used</p>
                <p className="text-2xl font-bold text-gray-900">
                  {(usage?.words_used ?? 0).toLocaleString()}
                </p>
                <p className="text-xs text-gray-500 mt-1">
                  of {(usage?.words_limit ?? 10000).toLocaleString()} limit
                </p>
              </div>
            </div>
          </Card>

          <Card variant="default" padding="default">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <svg className="h-8 w-8 text-info-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Total Characters</p>
                <p className="text-2xl font-bold text-gray-900">
                  {stats?.totals.word_count ? (stats.totals.word_count / 1000).toFixed(1) + 'K' : '0'}
                </p>
                <p className="text-xs text-gray-500 mt-1">
                  {stats?.totals.storage_mb.toFixed(1) ?? 0} MB storage
                </p>
              </div>
            </div>
          </Card>

          <Card variant="default" padding="default">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <svg className="h-8 w-8 text-warning-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">Characters Remaining</p>
                <p className="text-2xl font-bold text-gray-900">
                  {usage?.words_remaining === -1 ? '∞' : (usage?.words_remaining ?? 10000).toLocaleString()}
                </p>
                <p className="text-xs text-gray-500 mt-1 capitalize">
                  {subscription?.plan_type ?? 'Free'} plan
                </p>
              </div>
            </div>
          </Card>
        </div>

        {/* Posts Chart */}
        {stats && stats.posts_timeline.length > 0 && (
          <Card variant="default" padding="default">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900">Posts Generated</h3>
                <p className="text-sm text-gray-600">
                  {timeRange === 'today' && 'Today'}
                  {timeRange === 'week' && 'Last 7 days'}
                  {timeRange === 'month' && 'Last 30 days'}
                </p>
              </div>

              {/* Time Range Toggle */}
              <div className="inline-flex rounded-lg border border-gray-200 bg-white p-1">
                <AccessibleButton
                  onClick={() => setTimeRange('today')}
                  variant={timeRange === 'today' ? 'primary' : 'ghost'}
                  size="sm"
                  className="rounded-md"
                >
                  Today
                </AccessibleButton>
                <AccessibleButton
                  onClick={() => setTimeRange('week')}
                  variant={timeRange === 'week' ? 'primary' : 'ghost'}
                  size="sm"
                  className="rounded-md"
                >
                  Week
                </AccessibleButton>
                <AccessibleButton
                  onClick={() => setTimeRange('month')}
                  variant={timeRange === 'month' ? 'primary' : 'ghost'}
                  size="sm"
                  className="rounded-md"
                >
                  Month
                </AccessibleButton>
              </div>
            </div>

            <div className="h-64">
              <PostsChart data={stats.posts_timeline} days={getDaysFromTimeRange()} />
            </div>
          </Card>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">{/* Quick Actions */}
          <div className="lg:col-span-1">
            <Card variant="default" padding="default">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h2>
              <div className="space-y-3">
                <button
                  onClick={() => setIsModalOpen(true)}
                  className="flex items-center p-3 bg-primary-50 hover:bg-primary-100 rounded-lg transition-colors group w-full text-left"
                >
                  <div className="flex-shrink-0">
                    <svg className="h-6 w-6 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                    </svg>
                  </div>
                  <div className="ml-3">
                    <p className="font-medium text-gray-900 group-hover:text-primary-900">New Project</p>
                    <p className="text-sm text-gray-600">Start a new content project</p>
                  </div>
                </button>

                <Link
                  to="/projects"
                  className="flex items-center p-3 bg-success-50 hover:bg-success-100 rounded-lg transition-colors group"
                >
                  <div className="flex-shrink-0">
                    <svg className="h-6 w-6 text-success-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                  </div>
                  <div className="ml-3">
                    <p className="font-medium text-gray-900 group-hover:text-success-900">Generate Content</p>
                    <p className="text-sm text-gray-600">Create new posts with AI</p>
                  </div>
                </Link>

                <Link
                  to="/billing"
                  className="flex items-center p-3 bg-info-50 hover:bg-info-100 rounded-lg transition-colors group"
                >
                  <div className="flex-shrink-0">
                    <svg className="h-6 w-6 text-info-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                    </svg>
                  </div>
                  <div className="ml-3">
                    <p className="font-medium text-gray-900 group-hover:text-info-900">Upgrade Plan</p>
                    <p className="text-sm text-gray-600">Get more posts and features</p>
                  </div>
                </Link>
              </div>
            </Card>
          </div>

          {/* Recent Projects */}
          <div className="lg:col-span-2">
            <Card variant="default" padding="default">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold text-gray-900">Recent Projects</h2>
                <Link
                  to="/projects"
                  className="text-sm text-primary-600 hover:text-primary-700 font-medium"
                >
                  View all
                </Link>
              </div>

              {projects.length === 0 ? (
                <div className="text-center py-12">
                  <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 7a2 2 0 012-2h10a2 2 0 012 2v2M5 11V9a2 2 0 012-2h10a2 2 0 012 2v2" />
                  </svg>
                  <h3 className="mt-4 text-lg font-medium text-gray-900">No projects yet</h3>
                  <p className="mt-2 text-gray-600">
                    Get started by creating your first content project.
                  </p>
                  <AccessibleButton
                    onClick={() => setIsModalOpen(true)}
                    variant="primary"
                    size="md"
                    className="mt-4"
                  >
                    Create Project
                  </AccessibleButton>
                </div>
              ) : (
                <div className="space-y-4">
                  {projects.map((project) => (
                    <Link
                      key={project.id}
                      to={`/projects/${project.id}`}
                      className="block p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
                    >
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <h3 className="font-medium text-gray-900">{project.name}</h3>
                          <p className="text-sm text-gray-600 mt-1">{project.description}</p>
                          <div className="flex items-center mt-2 text-xs text-gray-500">
                            <span>Created {formatDate(project.createdAt)}</span>
                          </div>
                        </div>
                        <button
                          onClick={(e) => {
                            e.preventDefault();
                            handleDeleteProject(project.id);
                          }}
                          className="ml-4 text-error-600 hover:text-error-700 text-sm font-medium"
                        >
                          Delete
                        </button>
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>

        {/* Recent Activity */}
        {recentActivity.length > 0 && (
          <div className="mt-8">
            <Card variant="default" padding="default">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent Activity</h2>
              <div className="flow-root">
                <ul className="-mb-8">
                  {recentActivity.map((activity, activityIdx) => (
                    <li key={activity.id}>
                      <div className="relative pb-8">
                        {activityIdx !== recentActivity.length - 1 ? (
                          <span className="absolute top-4 left-4 -ml-px h-full w-0.5 bg-gray-200" aria-hidden="true" />
                        ) : null}
                        <div className="relative flex space-x-3">
                          <div>
                            {getActivityIcon(activity.type)}
                          </div>
                          <div className="min-w-0 flex-1 pt-1.5 flex justify-between space-x-4">
                            <div>
                              <p className="text-sm text-gray-500">
                                {activity.title}{' '}
                                <span className="font-medium text-gray-900">{activity.subtitle}</span>
                              </p>
                            </div>
                            <div className="text-right text-sm whitespace-nowrap text-gray-500">
                              {formatDate(activity.timestamp)}
                            </div>
                          </div>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            </Card>
          </div>
        )}

        {/* Create Project Modal */}
        <CreateProjectModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          onSubmit={handleCreateProject}
        />

        {/* Delete Confirmation Modal */}
        <ConfirmationModal
          isOpen={showDeleteConfirm}
          onClose={() => {
            setShowDeleteConfirm(false);
            setProjectToDelete(null);
          }}
          onConfirm={confirmDeleteProject}
          title="Delete Project"
          message="Are you sure you want to delete this project? This action cannot be undone."
          confirmText="Delete"
          cancelText="Cancel"
          variant="danger"
        />

        {/* Error Alert Modal */}
        <AlertModal
          isOpen={!!alertMessage}
          onClose={() => setAlertMessage(null)}
          message={alertMessage || ''}
          variant="error"
        />
      </div>
    </Layout>
  );
}
