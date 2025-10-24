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
import { useParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Layout } from '../components/layout/Layout';
import { Skeleton } from '../components/common/Skeleton';
import { LinkLibraryTable } from '../components/links/LinkLibraryTable';
import { AddLinkModal } from '../components/links/AddLinkModal';
import { EditLinkModal } from '../components/links/EditLinkModal';
import { CSVImportModal } from '../components/links/CSVImportModal';
import { linkService, InternalLink } from '../services/linkService';

export function LinkLibraryPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [links, setLinks] = useState<InternalLink[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showCSVModal, setShowCSVModal] = useState(false);
  const [selectedLink, setSelectedLink] = useState<InternalLink | null>(null);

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
