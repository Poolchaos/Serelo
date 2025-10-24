/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * PostsList Component
 *
 * Enhanced posts management with:
 * - Search by title/content
 * - Filter by status
 * - Sort by date/word count
 * - Bulk selection and actions
 * - Individual post actions
 * - Status badges and metadata
 */

import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  Filter,
  SortAsc,
  SortDesc,
  Trash2,
  Eye,
  Calendar,
  FileText,
  AlertCircle,
  CheckCircle,
  Clock,
  CheckSquare,
  Square,
  Link2
} from 'lucide-react';
import toast from 'react-hot-toast';
import { Post, postService } from '../../services/postService';

interface PostsListProps {
  posts: Post[];
  onPostsChange: (posts: Post[]) => void;
  onExportCSV: () => void;
  onExportZIP: (format: 'markdown' | 'html') => void;
}

type SortField = 'createdAt' | 'wordCount' | 'title';
type SortDirection = 'asc' | 'desc';

export function PostsList({ posts, onPostsChange, onExportCSV, onExportZIP }: PostsListProps) {
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [sortField, setSortField] = useState<SortField>('createdAt');
  const [sortDirection, setSortDirection] = useState<SortDirection>('desc');
  const [selectedPosts, setSelectedPosts] = useState<Set<string>>(new Set());
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  const [bulkDeleteConfirm, setBulkDeleteConfirm] = useState(false);

  // Filter and sort posts
  const filteredAndSortedPosts = useMemo(() => {
    let result = [...posts];

    // Search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      result = result.filter(post =>
        (post.title?.toLowerCase() || '').includes(query) ||
        (post.bodyMd?.toLowerCase() || '').includes(query) ||
        (post.metaDescription?.toLowerCase() || '').includes(query)
      );
    }

    // Status filter
    if (statusFilter !== 'all') {
      result = result.filter(post => post.status === statusFilter);
    }

    // Sort
    result.sort((a, b) => {
      let aValue: string | number;
      let bValue: string | number;

      switch (sortField) {
        case 'createdAt':
          aValue = new Date(a.createdAt).getTime();
          bValue = new Date(b.createdAt).getTime();
          break;
        case 'wordCount':
          aValue = a.wordCount || 0;
          bValue = b.wordCount || 0;
          break;
        case 'title':
          aValue = (a.title || 'Untitled').toLowerCase();
          bValue = (b.title || 'Untitled').toLowerCase();
          break;
        default:
          return 0;
      }

      if (sortDirection === 'asc') {
        return aValue > bValue ? 1 : aValue < bValue ? -1 : 0;
      } else {
        return aValue < bValue ? 1 : aValue > bValue ? -1 : 0;
      }
    });

    return result;
  }, [posts, searchQuery, statusFilter, sortField, sortDirection]);

  const handleSelectAll = () => {
    if (selectedPosts.size === filteredAndSortedPosts.length) {
      setSelectedPosts(new Set());
    } else {
      setSelectedPosts(new Set(filteredAndSortedPosts.map(p => p.id)));
    }
  };

  const handleSelectPost = (postId: string) => {
    const newSelected = new Set(selectedPosts);
    if (newSelected.has(postId)) {
      newSelected.delete(postId);
    } else {
      newSelected.add(postId);
    }
    setSelectedPosts(newSelected);
  };

  const handleDeletePost = async (postId: string) => {
    try {
      await postService.deletePost(postId);
      onPostsChange(posts.filter(p => p.id !== postId));

      // Remove from selection if selected
      const newSelected = new Set(selectedPosts);
      newSelected.delete(postId);
      setSelectedPosts(newSelected);

      toast.success('Post deleted');
      setDeleteConfirmId(null);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to delete post');
    }
  };

  const handleBulkDelete = async () => {
    if (selectedPosts.size === 0) return;

    try {
      // Delete all selected posts
      await Promise.all(
        Array.from(selectedPosts).map(postId => postService.deletePost(postId))
      );

      onPostsChange(posts.filter(p => !selectedPosts.has(p.id)));
      setSelectedPosts(new Set());
      toast.success(`Deleted ${selectedPosts.size} post${selectedPosts.size !== 1 ? 's' : ''}`);
      setBulkDeleteConfirm(false);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to delete posts');
    }
  };

  const getStatusBadge = (status: string) => {
    const statusConfig = {
      draft: { icon: Clock, color: 'bg-gray-100 text-gray-700', label: 'Draft' },
      published: { icon: CheckCircle, color: 'bg-green-100 text-green-700', label: 'Published' },
      scheduled: { icon: Calendar, color: 'bg-blue-100 text-blue-700', label: 'Scheduled' },
      generating: { icon: AlertCircle, color: 'bg-yellow-100 text-yellow-700', label: 'Generating' },
    };

    const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.draft;
    const Icon = config.icon;

    return (
      <span className={`inline-flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-md ${config.color}`}>
        <Icon className="w-3 h-3" />
        {config.label}
      </span>
    );
  };

  const getLinkMetadataBadge = (linkMetadata?: {
    internalLinksInserted?: number;
    externalLinksInserted?: number;
    warnings?: string[];
  }) => {
    if (!linkMetadata) return null;

    const { internalLinksInserted = 0, externalLinksInserted = 0, warnings = [] } = linkMetadata;
    const totalLinks = internalLinksInserted + externalLinksInserted;

    if (totalLinks === 0) return null;

    const hasWarnings = warnings.length > 0;

    return (
      <span
        className={`px-2 py-0.5 text-xs font-medium rounded flex items-center gap-1 ${
          hasWarnings
            ? 'bg-yellow-100 text-yellow-800'
            : 'bg-blue-100 text-blue-700'
        }`}
        title={hasWarnings ? warnings.join('; ') : undefined}
      >
        {hasWarnings && <AlertCircle className="w-3 h-3" />}
        <Link2 className="w-3 h-3" />
        {internalLinksInserted > 0 && `${internalLinksInserted} internal`}
        {internalLinksInserted > 0 && externalLinksInserted > 0 && ', '}
        {externalLinksInserted > 0 && `${externalLinksInserted} external`}
      </span>
    );
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };

  if (posts.length === 0) {
    return (
      <div className="card">
        <div className="text-center py-12 text-gray-500">
          <FileText className="w-16 h-16 mx-auto mb-3 text-gray-400" />
          <p className="font-medium text-lg">No posts yet</p>
          <p className="text-sm mt-1">Generate your first post to get started</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      {/* Header with Bulk Actions */}
      <div className="flex justify-between items-start mb-4">
        <div>
          <h2 className="text-lg font-bold text-gray-900">Generated Posts</h2>
          <p className="text-sm text-gray-600 mt-1">
            {filteredAndSortedPosts.length} post{filteredAndSortedPosts.length !== 1 ? 's' : ''}
            {selectedPosts.size > 0 && ` • ${selectedPosts.size} selected`}
          </p>
        </div>

        {/* Export Actions */}
        {posts.length > 0 && (
          <div className="flex gap-2">
            <button
              onClick={onExportCSV}
              className="flex items-center gap-2 px-3 py-1.5 text-sm text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-lg transition-colors"
              title="Export metadata as CSV"
            >
              <FileText className="w-4 h-4" />
              CSV
            </button>
            <button
              onClick={() => onExportZIP('markdown')}
              className="flex items-center gap-2 px-3 py-1.5 text-sm text-green-600 hover:text-green-700 hover:bg-green-50 rounded-lg transition-colors"
              title="Export as ZIP archive"
            >
              <FileText className="w-4 h-4" />
              ZIP
            </button>
          </div>
        )}
      </div>

      {/* Filters and Search */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search posts..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
          />
        </div>

        {/* Status Filter */}
        <div className="relative">
          <Filter className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm appearance-none"
          >
            <option value="all">All Statuses</option>
            <option value="draft">Draft</option>
            <option value="published">Published</option>
            <option value="scheduled">Scheduled</option>
            <option value="generating">Generating</option>
          </select>
        </div>

        {/* Sort */}
        <div className="flex gap-2">
          <select
            value={sortField}
            onChange={(e) => setSortField(e.target.value as SortField)}
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
          >
            <option value="createdAt">Sort by Date</option>
            <option value="wordCount">Sort by Length</option>
            <option value="title">Sort by Title</option>
          </select>
          <button
            onClick={() => setSortDirection(prev => prev === 'asc' ? 'desc' : 'asc')}
            className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            title={`Sort ${sortDirection === 'asc' ? 'ascending' : 'descending'}`}
          >
            {sortDirection === 'asc' ? (
              <SortAsc className="w-4 h-4 text-gray-600" />
            ) : (
              <SortDesc className="w-4 h-4 text-gray-600" />
            )}
          </button>
        </div>
      </div>

      {/* Bulk Actions Bar */}
      {selectedPosts.size > 0 && (
        <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg flex items-center justify-between">
          <p className="text-sm font-medium text-blue-900">
            {selectedPosts.size} post{selectedPosts.size !== 1 ? 's' : ''} selected
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => setSelectedPosts(new Set())}
              className="px-3 py-1.5 text-sm text-gray-600 hover:text-gray-800 hover:bg-gray-100 rounded-md transition-colors"
            >
              Clear
            </button>
            <button
              onClick={() => setBulkDeleteConfirm(true)}
              className="px-3 py-1.5 text-sm text-red-600 hover:text-red-700 hover:bg-red-50 rounded-md transition-colors flex items-center gap-1"
            >
              <Trash2 className="w-4 h-4" />
              Delete Selected
            </button>
          </div>
        </div>
      )}

      {/* Bulk Delete Confirmation Modal */}
      {bulkDeleteConfirm && (
        <div className="mb-4 p-4 bg-red-50 border-2 border-red-200 rounded-lg">
          <p className="text-sm font-medium text-red-900 mb-3">
            Delete {selectedPosts.size} post{selectedPosts.size !== 1 ? 's' : ''}? This action cannot be undone.
          </p>
          <div className="flex gap-2">
            <button
              onClick={handleBulkDelete}
              className="px-4 py-2 text-sm bg-red-600 text-white rounded-md hover:bg-red-700 font-medium"
            >
              Delete {selectedPosts.size} Post{selectedPosts.size !== 1 ? 's' : ''}
            </button>
            <button
              onClick={() => setBulkDeleteConfirm(false)}
              className="px-4 py-2 text-sm bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Posts List */}
      {filteredAndSortedPosts.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <AlertCircle className="w-12 h-12 mx-auto mb-2 text-gray-400" />
          <p>No posts match your filters</p>
          <button
            onClick={() => {
              setSearchQuery('');
              setStatusFilter('all');
            }}
            className="mt-2 text-sm text-blue-600 hover:text-blue-700"
          >
            Clear filters
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {/* Select All Checkbox */}
          <div className="flex items-center gap-2 pb-2 border-b border-gray-200">
            <button
              onClick={handleSelectAll}
              className="p-1 hover:bg-gray-100 rounded transition-colors"
              title={selectedPosts.size === filteredAndSortedPosts.length ? 'Deselect all' : 'Select all'}
            >
              {selectedPosts.size === filteredAndSortedPosts.length ? (
                <CheckSquare className="w-5 h-5 text-blue-600" />
              ) : (
                <Square className="w-5 h-5 text-gray-400" />
              )}
            </button>
            <span className="text-sm text-gray-600">
              {selectedPosts.size === filteredAndSortedPosts.length ? 'Deselect all' : 'Select all'}
            </span>
          </div>

          {/* Post Items */}
          {filteredAndSortedPosts.map((post) => (
            <div
              key={post.id}
              className={`relative p-4 rounded-lg border-2 transition-all ${
                selectedPosts.has(post.id)
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200 bg-white hover:border-gray-300 hover:shadow-sm'
              }`}
            >
              {/* Delete Confirmation Overlay */}
              {deleteConfirmId === post.id && (
                <div className="absolute inset-0 bg-white bg-opacity-95 rounded-lg flex items-center justify-center z-10 p-4">
                  <div className="text-center">
                    <p className="text-sm font-medium text-gray-900 mb-3">
                      Delete "{post.title || 'Untitled'}"?
                    </p>
                    <div className="flex gap-2 justify-center">
                      <button
                        onClick={() => handleDeletePost(post.id)}
                        className="px-3 py-1.5 text-sm bg-red-600 text-white rounded-md hover:bg-red-700"
                      >
                        Delete
                      </button>
                      <button
                        onClick={() => setDeleteConfirmId(null)}
                        className="px-3 py-1.5 text-sm bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              )}

              <div className="flex items-start gap-3">
                {/* Checkbox */}
                <button
                  onClick={() => handleSelectPost(post.id)}
                  className="mt-1 p-1 hover:bg-gray-100 rounded transition-colors flex-shrink-0"
                >
                  {selectedPosts.has(post.id) ? (
                    <CheckSquare className="w-5 h-5 text-blue-600" />
                  ) : (
                    <Square className="w-5 h-5 text-gray-400" />
                  )}
                </button>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <h3 className="font-semibold text-gray-900 text-base leading-tight">
                      {post.title || 'Untitled Post'}
                    </h3>
                    {getStatusBadge(post.status)}
                  </div>

                  {/* Meta Info */}
                  <div className="flex items-center gap-3 text-xs text-gray-500 mb-2">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3 h-3" />
                      {formatDate(post.createdAt)}
                    </span>
                    {post.wordCount > 0 && (
                      <span className="flex items-center gap-1">
                        <FileText className="w-3 h-3" />
                        {post.wordCount.toLocaleString()} words
                      </span>
                    )}
                    {post.voice && (
                      <span className="px-2 py-0.5 bg-purple-100 text-purple-700 rounded">
                        {post.voice}
                      </span>
                    )}
                    {getLinkMetadataBadge(post.linkMetadata)}
                  </div>

                  {/* Preview */}
                  {post.metaDescription && (
                    <p className="text-sm text-gray-600 line-clamp-2 mb-3">
                      {post.metaDescription}
                    </p>
                  )}

                  {/* Actions */}
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => navigate(`/posts/${post.id}`)}
                      className="flex items-center gap-1 px-3 py-1.5 text-sm text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-md transition-colors"
                    >
                      <Eye className="w-4 h-4" />
                      View
                    </button>
                    <button
                      onClick={() => setDeleteConfirmId(post.id)}
                      className="flex items-center gap-1 px-3 py-1.5 text-sm text-red-600 hover:text-red-700 hover:bg-red-50 rounded-md transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                      Delete
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
