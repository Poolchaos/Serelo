/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Link Library Page
 * Manage internal link opportunities for SEO optimization
 */
import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Layout } from '../components/layout/Layout';
import { Skeleton } from '../components/common/Skeleton';
import { LinkLibraryTable } from '../components/links/LinkLibraryTable';
import { AddLinkModal } from '../components/links/AddLinkModal';
import { EditLinkModal } from '../components/links/EditLinkModal';
import { CSVImportModal } from '../components/links/CSVImportModal';
import { linkService, InternalLink } from '../services/linkService';
import { useUserPlan } from '../hooks/useUserPlan';
import { Zap, Lock } from 'lucide-react';

export function LinkLibraryPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { subscription } = useUserPlan();
  const [links, setLinks] = useState<InternalLink[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showCSVModal, setShowCSVModal] = useState(false);
  const [selectedLink, setSelectedLink] = useState<InternalLink | null>(null);

  // Check if user has access to link management (Starter+)
  const hasAccess = subscription && ['starter', 'pro', 'business', 'enterprise'].includes(subscription.plan_type);
  const currentPlan = subscription?.plan_type || 'free';

  useEffect(() => {
    document.title = 'Link Library - Serelo';
    loadLinks();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  const loadLinks = async () => {
    if (!projectId) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await linkService.getLinks(projectId);
      setLinks(response.links);
    } catch (err) {
      console.error('Failed to load links:', err);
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
      console.error('Failed to delete link:', err);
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
      console.error('Failed to create link:', err);
      const errorMessage = err instanceof Error ? err.message : 'Failed to create link';
      toast.error(errorMessage);
      throw err; // Re-throw so modal can show error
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
      console.error('Failed to update link:', err);
      const errorMessage = err instanceof Error ? err.message : 'Failed to update link';
      toast.error(errorMessage);
      throw err; // Re-throw so modal can show error
    }
  };

  const handleCSVImport = async (file: File, skipDuplicates: boolean) => {
    if (!projectId) throw new Error('Project ID not found');

    try {
      const result = await linkService.importCSV(projectId, file, skipDuplicates);

      // Reload links to show imported ones
      await loadLinks();

      // Show success message
      if (result.success > 0) {
        toast.success(`Successfully imported ${result.success} link${result.success > 1 ? 's' : ''}`);
      }

      return result;
    } catch (err) {
      console.error('Failed to import CSV:', err);
      const errorMessage = err instanceof Error ? err.message : 'Failed to import CSV';
      toast.error(errorMessage);
      throw err; // Re-throw so modal can show error
    }
  };

  if (error) {
    return (
      <Layout>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-700 rounded-lg p-6 text-center">
            <svg
              className="mx-auto h-12 w-12 text-error-600 dark:text-error-400 mb-4"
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
            <button
              onClick={() => window.location.reload()}
              className="btn btn-primary"
            >
              Try Again
            </button>
          </div>
        </div>
      </Layout>
    );
  }

  // Show upgrade prompt if no access
  if (!hasAccess) {
    return (
      <Layout>
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="card border-2 border-info-200 dark:border-info-700 bg-gradient-to-br from-info-50 to-primary-50 dark:from-info-900/20 dark:to-primary-900/20">
            {/* Lock Icon */}
            <div className="text-center mb-6">
              <div className="inline-flex items-center justify-center w-16 h-16 bg-info-100 dark:bg-info-900/30 rounded-full mb-4">
                <Lock className="w-8 h-8 text-info-600 dark:text-info-400" />
              </div>
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                Link Library - Starter Feature
              </h2>
              <p className="text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
                Manage internal link opportunities for automatic linking in your content. Improve SEO and user experience with strategic internal links.
              </p>
            </div>

            {/* Current Plan Notice */}
            <div className="bg-warning-50 dark:bg-warning-900/20 border border-warning-200 dark:border-warning-700 rounded-lg p-4 mb-6">
              <div className="flex items-start gap-3">
                <Zap className="w-5 h-5 text-warning-600 dark:text-warning-400 mt-0.5 flex-shrink-0" />
                <div>
                  <h3 className="font-semibold text-gray-900 dark:text-white mb-1">
                    Current Plan: <span className="capitalize">{currentPlan}</span>
                  </h3>
                  <p className="text-sm text-gray-700 dark:text-gray-300">
                    Link management is available on Starter and higher plans. Upgrade to unlock this feature.
                  </p>
                </div>
              </div>
            </div>

            {/* Features List */}
            <div className="bg-white rounded-lg p-6 mb-6">
              <h3 className="font-bold text-gray-900 mb-4">With Link Management, you can:</h3>
              <ul className="space-y-3 text-gray-700">
                <li className="flex items-start gap-3">
                  <svg className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Create and manage internal link opportunities</span>
                </li>
                <li className="flex items-start gap-3">
                  <svg className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Bulk import links via CSV for large-scale SEO strategies</span>
                </li>
                <li className="flex items-start gap-3">
                  <svg className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Automatically suggest links during content generation</span>
                </li>
                <li className="flex items-start gap-3">
                  <svg className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Set priority levels and multiple anchor text variations</span>
                </li>
              </ul>
            </div>

            {/* CTA Button */}
            <div className="text-center">
              <Link
                to="/billing"
                className="inline-flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-semibold rounded-lg shadow-md hover:from-purple-700 hover:to-blue-700 transition-all"
              >
                <Zap className="w-5 h-5" />
                Upgrade to Starter Plan
              </Link>
              <p className="text-sm text-gray-500 mt-3">
                Starting at R399/month • Cancel anytime
              </p>
            </div>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Link Library</h1>
              <p className="mt-2 text-sm text-gray-600">
                Manage internal link opportunities for automatic linking in your content
              </p>
            </div>
            <div className="flex gap-3">
              <button
                className="btn btn-outline"
                onClick={() => setShowCSVModal(true)}
              >
                <svg className="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
                Import CSV
              </button>
              <button
                className="btn btn-primary"
                onClick={() => setShowAddModal(true)}
              >
                <svg className="w-5 h-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                Add Link
              </button>
            </div>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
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
                <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-error-100 dark:bg-error-900/20 text-error-800 dark:text-error-300">
                  High
                </span>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">High Priority</p>
                <p className="text-2xl font-bold text-gray-900 dark:text-white">
                  {links.filter(l => l.priority === 'high').length}
                </p>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-warning-100 dark:bg-warning-900/20 text-warning-800 dark:text-warning-300">
                  Medium
                </span>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Medium Priority</p>
                <p className="text-2xl font-bold text-gray-900 dark:text-white">
                  {links.filter(l => l.priority === 'medium').length}
                </p>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-success-100 dark:bg-success-900/20 text-success-800 dark:text-success-300">
                  Low
                </span>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Low Priority</p>
                <p className="text-2xl font-bold text-gray-900 dark:text-white">
                  {links.filter(l => l.priority === 'low').length}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Links Table Placeholder */}
        {isLoading ? (
          <div className="space-y-6">
            {/* Stats Cards Skeleton */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="card p-6">
                  <div className="flex items-center">
                    <Skeleton className="h-8 w-8 rounded-lg" />
                    <div className="ml-4 flex-1">
                      <Skeleton className="h-4 w-20 mb-2" />
                      <Skeleton className="h-8 w-12" />
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Table Skeleton */}
            <div className="card overflow-hidden">
              <div className="p-6 space-y-4">
                {/* Table Header */}
                <div className="flex gap-4 pb-4 border-b border-gray-200">
                  <Skeleton className="h-5 w-32" />
                  <Skeleton className="h-5 w-40 flex-1" />
                  <Skeleton className="h-5 w-32" />
                  <Skeleton className="h-5 w-24" />
                  <Skeleton className="h-5 w-20" />
                </div>

                {/* Table Rows */}
                {Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="flex gap-4 py-4 border-b border-gray-100">
                    <Skeleton className="h-5 w-32" />
                    <Skeleton className="h-5 flex-1" />
                    <Skeleton className="h-5 w-32" />
                    <Skeleton className="h-6 w-24 rounded-full" />
                    <Skeleton className="h-8 w-20" />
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
                className="btn btn-outline"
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
      </div>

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
    </Layout>
  );
}
