/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { useParams, useOutletContext, Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Zap } from 'lucide-react';
import { LinkLibraryTable } from '../../components/links/LinkLibraryTable';
import { AddLinkModal } from '../../components/links/AddLinkModal';
import { EditLinkModal } from '../../components/links/EditLinkModal';
import { CSVImportModal } from '../../components/links/CSVImportModal';
import { linkService, InternalLink } from '../../services/linkService';
import { ProjectContextType } from './ProjectLayout';
import { Skeleton } from '../../components/common/Skeleton';
import { useUserPlan } from '../../hooks/useUserPlan';
import { UpgradePrompt } from '../../components/common/UpgradePrompt';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'ProjectLinks' });

/**
 * ProjectLinks Component
 *
 * Link library management page (nested in ProjectLayout).
 * Route: /projects/:id/links
 */
export function ProjectLinks() {
  const { projectId } = useParams<{ projectId: string }>();
  useOutletContext<ProjectContextType>(); // Access shared project context
  const { subscription, isLoading: isLoadingPlan } = useUserPlan();

  const [links, setLinks] = useState<InternalLink[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showCSVModal, setShowCSVModal] = useState(false);
  const [selectedLink, setSelectedLink] = useState<InternalLink | null>(null);

  // Check if user has access to link management (Starter+)
  const hasPaidPlan = subscription && ['starter', 'pro', 'business', 'enterprise'].includes(subscription.plan_type);
  const isCancelled = subscription?.status === 'cancelled';
  const hasAccess = hasPaidPlan && !isCancelled;
  const currentPlan = subscription?.plan_type || 'free';

  useEffect(() => {
    if (hasAccess) {
      loadLinks();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId, hasAccess]);

  const loadLinks = async () => {
    if (!projectId) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await linkService.getLinks(projectId);
      setLinks(response.links);
    } catch (err) {
      log.error('Failed to load links', { error: err, projectId });
      setError(err instanceof Error ? err.message : 'Failed to load links');
    } finally {
      setIsLoading(false);
    }
  };

  const handleEdit = (link: InternalLink) => {
    setSelectedLink(link);
    setShowEditModal(true);
  };

  const handleDelete = async (linkId: string) => {
    if (!projectId) return;

    try {
      await linkService.deleteLink(projectId, linkId);
      setLinks(prevLinks => prevLinks.filter(l => l._id !== linkId));
      toast.success('Link deleted successfully');
    } catch (err) {
      log.error('Failed to delete link', { error: err, projectId, linkId });
      toast.error(err instanceof Error ? err.message : 'Failed to delete link');
    }
  };

  const handleAddSubmit = async (data: {
    sourcePage: string;
    targetUrl: string;
    anchorTexts: string[];
    priority: 'low' | 'medium' | 'high';
  }) => {
    if (!projectId) return;

    try {
      const newLink = await linkService.createLink(projectId, data);
      setLinks(prevLinks => [newLink, ...prevLinks]);
      toast.success('Link added successfully');
    } catch (err) {
      log.error('Failed to create link', { error: err, projectId });
      const errorMessage = err instanceof Error ? err.message : 'Failed to create link';
      toast.error(errorMessage);
      throw err;
    }
  };

  const handleEditSubmit = async (linkId: string, data: {
    sourcePage: string;
    targetUrl: string;
    anchorTexts: string[];
    priority: 'low' | 'medium' | 'high';
  }) => {
    if (!projectId) return;

    try {
      const updatedLink = await linkService.updateLink(projectId, linkId, data);
      setLinks(prevLinks => prevLinks.map(l => l._id === linkId ? updatedLink : l));
      toast.success('Link updated successfully');
    } catch (err) {
      log.error('Failed to update link', { error: err, projectId, linkId });
      const errorMessage = err instanceof Error ? err.message : 'Failed to update link';
      toast.error(errorMessage);
      throw err;
    }
  };

  const handleCSVImport = async (file: File, skipDuplicates: boolean) => {
    if (!projectId) throw new Error('Project ID not found');

    try {
      const result = await linkService.importCSV(projectId, file, skipDuplicates);
      await loadLinks();

      if (result.success > 0) {
        toast.success(`Successfully imported ${result.success} link${result.success > 1 ? 's' : ''}`);
      }

      return result;
    } catch (err) {
      log.error('Failed to import CSV', { error: err, projectId });
      const errorMessage = err instanceof Error ? err.message : 'Failed to import CSV';
      toast.error(errorMessage);
      throw err;
    }
  };

  // Show loading state while checking subscription
  if (isLoadingPlan) {
    return (
      <div className="max-w-5xl mx-auto">
        <div className="card p-12 text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  // Show upgrade prompt for FREE users or cancelled subscriptions
  if (!hasAccess) {
    return (
      <UpgradePrompt
        featureName="Link Management"
        description="Manage internal link opportunities for automatic linking in your content. Improve SEO and user experience with strategic internal links."
        features={[
          'Create and manage internal link opportunities',
          'Automatic linking in generated content',
          'Import links via CSV for bulk management',
          'Priority-based linking strategies',
          'Improve SEO with strategic internal linking',
        ]}
        requiredPlan="Starter"
        currentPlan={currentPlan}
        isCancelled={isCancelled}
        backLink={`/projects/${projectId}/overview`}
        backLinkText="Back to Overview"
      />
    );
  }

  if (error) {
    return (
      <div className="max-w-5xl mx-auto">
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
          <svg
            className="mx-auto h-12 w-12 text-red-600 mb-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <h3 className="text-lg font-medium text-red-900 mb-2">Error Loading Links</h3>
          <p className="text-red-700 mb-4">{error}</p>
          <button onClick={loadLinks} className="btn btn-primary">
            Try Again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="card">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Link Library</h2>
            <p className="mt-1 text-sm text-gray-600">
              Manage internal link opportunities for automatic linking in your content
            </p>
          </div>
          <div className="flex gap-3">
            <button
              className="btn btn-secondary flex items-center gap-2"
              onClick={() => setShowCSVModal(true)}
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
              Import CSV
            </button>
            <button
              className="btn btn-primary flex items-center gap-2"
              onClick={() => setShowAddModal(true)}
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              Add Link
            </button>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <svg className="h-8 w-8 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
              </svg>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Total Links</p>
              <p className="text-2xl font-bold text-gray-900">{links.length}</p>
            </div>
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-red-100 text-red-800">
                High
              </span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">High Priority</p>
              <p className="text-2xl font-bold text-gray-900">
                {links.filter(l => l.priority === 'high').length}
              </p>
            </div>
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-yellow-100 text-yellow-800">
                Medium
              </span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Medium Priority</p>
              <p className="text-2xl font-bold text-gray-900">
                {links.filter(l => l.priority === 'medium').length}
              </p>
            </div>
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-green-100 text-green-800">
                Low
              </span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-600">Low Priority</p>
              <p className="text-2xl font-bold text-gray-900">
                {links.filter(l => l.priority === 'low').length}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Links Table */}
      {isLoading ? (
        <div className="card">
          <div className="p-6">
            {/* Table header skeleton */}
            <Skeleton className="h-6 w-48 mb-4" />

            {/* Table skeleton */}
            <div className="space-y-3">
              {/* Table header row */}
              <div className="flex gap-4 pb-3 border-b border-gray-200">
                <Skeleton className="h-4 w-1/3" />
                <Skeleton className="h-4 w-1/4" />
                <Skeleton className="h-4 w-1/4" />
                <Skeleton className="h-4 w-24" />
              </div>

              {/* Table rows */}
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="flex gap-4 items-center py-3 border-b border-gray-100">
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-5 w-3/4" />
                    <Skeleton className="h-4 w-full" />
                  </div>
                  <Skeleton className="h-4 w-32" />
                  <Skeleton className="h-4 w-24" />
                  <div className="flex gap-2">
                    <Skeleton className="h-8 w-16" />
                    <Skeleton className="h-8 w-16" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : links.length === 0 ? (
        <div className="card p-12 text-center">
          <svg
            className="mx-auto h-16 w-16 text-gray-400 mb-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
            />
          </svg>
          <h3 className="text-lg font-medium text-gray-900 mb-2">No Links Yet</h3>
          <p className="text-gray-600 mb-6">
            Create your first internal link opportunity to start building your link library.
          </p>
          <div className="flex justify-center gap-4">
            <button
              className="btn btn-primary"
              onClick={() => setShowAddModal(true)}
            >
              Add Your First Link
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => setShowCSVModal(true)}
            >
              Import from CSV
            </button>
          </div>
        </div>
      ) : (
        <div className="card">
          <div className="p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Link Opportunities</h2>
            <LinkLibraryTable
              links={links}
              onEdit={handleEdit}
              onDelete={handleDelete}
            />
          </div>
        </div>
      )}

      {/* Modals */}
      <AddLinkModal
        isOpen={showAddModal}
        onClose={() => setShowAddModal(false)}
        onSubmit={handleAddSubmit}
      />
      <EditLinkModal
        isOpen={showEditModal}
        link={selectedLink}
        onClose={() => {
          setShowEditModal(false);
          setSelectedLink(null);
        }}
        onSubmit={handleEditSubmit}
      />
      <CSVImportModal
        isOpen={showCSVModal}
        onClose={() => setShowCSVModal(false)}
        onSubmit={handleCSVImport}
      />
    </div>
  );
}
