/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useOutletContext, useParams, Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Sparkles, FileText } from 'lucide-react';
import { PostsList } from '../../components/posts/PostsList';
import { ProjectContextType } from './ProjectLayout';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'ProjectPosts' });

/**
 * ProjectPosts Component
 *
 * Dedicated page for viewing and managing generated posts.
 * Route: /projects/:id (default tab)
 */
export function ProjectPosts() {
  const { projectId } = useParams<{ projectId: string }>();
  const { project, posts, setPosts } = useOutletContext<ProjectContextType>();

  const handleExportCSV = () => {
    if (posts.length === 0) {
      toast.error('No posts to export');
      return;
    }

    const headers = ['Title', 'Slug', 'Status', 'Word Count', 'Created Date', 'Meta Description', 'Keywords'];
    const rows = posts.map(post => [
      `"${(post.title || '').replace(/"/g, '""')}"`,
      `"${(post.slug || '').replace(/"/g, '""')}"`,
      post.status || 'draft',
      post.wordCount || 0,
      new Date(post.createdAt).toLocaleDateString(),
      `"${(post.metaDescription || '').replace(/"/g, '""')}"`,
      `"${(post.keywords || []).join(', ').replace(/"/g, '""')}"`
    ]);

    const csvContent = [headers.join(','), ...rows.map(row => row.join(','))].join('\n');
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
          headers: { 'Authorization': `Bearer ${token}` },
        }
      );

      if (!response.ok) throw new Error('Export failed');

      const blob = await response.blob();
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
    <div className="max-w-5xl mx-auto">
      {posts.length === 0 ? (
        /* Empty State */
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-12 text-center">
          <FileText className="w-16 h-16 mx-auto text-gray-400 mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">No posts yet</h3>
          <p className="text-gray-600 mb-6">Generate your first post to get started</p>
          <Link
            to={`/projects/${projectId}/generate`}
            className="inline-flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors font-medium"
          >
            <Sparkles className="w-5 h-5" />
            Generate Post
          </Link>
        </div>
      ) : (
        /* Posts List with Generate Button */
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold text-gray-900">Generated Posts</h2>
            <Link
              to={`/projects/${projectId}/generate`}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors font-medium"
            >
              <Sparkles className="w-5 h-5" />
              Generate New Post
            </Link>
          </div>
          <PostsList
            posts={posts}
            onPostsChange={setPosts}
            onExportCSV={handleExportCSV}
            onExportZIP={handleExportZIP}
          />
        </div>
      )}
    </div>
  );
}