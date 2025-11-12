/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect } from 'react';
import { Calendar as CalendarIcon, Clock, CheckCircle, AlertCircle, RefreshCw, Check, X } from 'lucide-react';
import { listScheduledPosts, ScheduledPost } from '../services/scheduledPostService';
import { Layout } from '../components/layout/Layout';
import { Skeleton } from '../components/common/Skeleton';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'CalendarPage' });

/**
 * Content Calendar Page
 *
 * View and manage all scheduled social media posts
 * Shows posts in a monthly calendar view with status indicators
 */
export function CalendarPage() {
  const [posts, setPosts] = useState<ScheduledPost[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedStatus, setSelectedStatus] = useState<string>('all');

  useEffect(() => {
    loadPosts();
  }, []);

  const loadPosts = async () => {
    try {
      setLoading(true);
      const allPosts = await listScheduledPosts();
      setPosts(allPosts);
    } catch (error) {
      log.error('Error loading scheduled posts', { error });
      toast.error('Failed to load scheduled posts');
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'scheduled':
        return <Clock className="w-4 h-4 text-info-600 dark:text-info-400" />;
      case 'publishing':
        return <RefreshCw className="w-4 h-4 text-warning-600 dark:text-warning-400 animate-spin" />;
      case 'published':
        return <CheckCircle className="w-4 h-4 text-success-600 dark:text-success-400" />;
      case 'failed':
        return <AlertCircle className="w-4 h-4 text-error-600 dark:text-error-400" />;
      case 'partial':
        return <AlertCircle className="w-4 h-4 text-warning-600 dark:text-warning-400" />;
      case 'cancelled':
        return <AlertCircle className="w-4 h-4 text-neutral-600 dark:text-neutral-400" />;
      default:
        return <Clock className="w-4 h-4 text-neutral-600 dark:text-neutral-400" />;
    }
  };

  const getStatusBadgeClass = (status: string) => {
    switch (status) {
      case 'scheduled':
        return 'bg-info-100 dark:bg-info-900/30 text-info-800 dark:text-info-300';
      case 'publishing':
        return 'bg-warning-100 dark:bg-warning-900/30 text-warning-800 dark:text-warning-300';
      case 'published':
        return 'bg-success-100 dark:bg-success-900/30 text-success-800 dark:text-success-300';
      case 'failed':
        return 'bg-error-100 dark:bg-error-900/30 text-error-800 dark:text-error-300';
      case 'partial':
        return 'bg-warning-100 dark:bg-warning-900/30 text-warning-800 dark:text-warning-300';
      case 'cancelled':
        return 'bg-neutral-100 dark:bg-neutral-700 text-neutral-800 dark:text-neutral-300';
      default:
        return 'bg-neutral-100 dark:bg-neutral-700 text-neutral-800 dark:text-neutral-300';
    }
  };

  const filteredPosts = selectedStatus === 'all'
    ? posts
    : posts.filter(post => post.status === selectedStatus);

  const statusCounts = {
    scheduled: posts.filter(p => p.status === 'scheduled').length,
    publishing: posts.filter(p => p.status === 'publishing').length,
    published: posts.filter(p => p.status === 'published').length,
    failed: posts.filter(p => p.status === 'failed').length,
    partial: posts.filter(p => p.status === 'partial').length,
    cancelled: posts.filter(p => p.status === 'cancelled').length,
  };

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Header */}
        <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-neutral-900 dark:text-white flex items-center gap-3">
              <CalendarIcon className="w-8 h-8 text-primary-600 dark:text-primary-400" />
              Content Calendar
            </h1>
            <p className="text-neutral-600 dark:text-neutral-400 mt-2">
              View and manage your scheduled social media posts
            </p>
          </div>
          <button
            onClick={loadPosts}
            disabled={loading}
            className="btn btn-secondary flex items-center gap-2"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Status Filters */}
      <div className="bg-white dark:bg-neutral-800 rounded-lg shadow-sm border border-neutral-200 dark:border-neutral-700 p-4 mb-6">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setSelectedStatus('all')}
            className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors ${
              selectedStatus === 'all'
                ? 'bg-primary-600 text-white'
                : 'bg-neutral-100 dark:bg-neutral-700 text-neutral-700 dark:text-neutral-300 hover:bg-neutral-200 dark:hover:bg-neutral-600'
            }`}
          >
            All ({posts.length})
          </button>
          <button
            onClick={() => setSelectedStatus('scheduled')}
            className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors flex items-center gap-2 ${
              selectedStatus === 'scheduled'
                ? 'bg-info-600 text-white'
                : 'bg-info-50 dark:bg-info-900/20 text-info-700 dark:text-info-300 hover:bg-info-100 dark:hover:bg-info-900/30'
            }`}
          >
            <Clock className="w-4 h-4" />
            Scheduled ({statusCounts.scheduled})
          </button>
          <button
            onClick={() => setSelectedStatus('publishing')}
            className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors flex items-center gap-2 ${
              selectedStatus === 'publishing'
                ? 'bg-warning-600 text-white'
                : 'bg-warning-50 dark:bg-warning-900/20 text-warning-700 dark:text-warning-300 hover:bg-warning-100 dark:hover:bg-warning-900/30'
            }`}
          >
            <RefreshCw className="w-4 h-4" />
            Publishing ({statusCounts.publishing})
          </button>
          <button
            onClick={() => setSelectedStatus('published')}
            className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors flex items-center gap-2 ${
              selectedStatus === 'published'
                ? 'bg-success-600 text-white'
                : 'bg-success-50 dark:bg-success-900/20 text-success-700 dark:text-success-300 hover:bg-success-100 dark:hover:bg-success-900/30'
            }`}
          >
            <CheckCircle className="w-4 h-4" />
            Published ({statusCounts.published})
          </button>
          <button
            onClick={() => setSelectedStatus('failed')}
            className={`px-4 py-2 rounded-lg font-medium text-sm transition-colors flex items-center gap-2 ${
              selectedStatus === 'failed'
                ? 'bg-error-600 text-white'
                : 'bg-error-50 dark:bg-error-900/20 text-error-700 dark:text-error-300 hover:bg-error-100 dark:hover:bg-error-900/30'
            }`}
          >
            <AlertCircle className="w-4 h-4" />
            Failed ({statusCounts.failed})
          </button>
        </div>
      </div>

      {/* Posts List */}
      {loading ? (
        <div className="space-y-4">
          {/* Status Filter Skeleton */}
          <div className="bg-white dark:bg-neutral-800 rounded-lg shadow-sm border border-neutral-200 dark:border-neutral-700 p-4">
            <div className="flex flex-wrap gap-2">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-10 w-32" />
              ))}
            </div>
          </div>

          {/* Post Cards Skeleton */}
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="bg-white dark:bg-neutral-800 rounded-lg shadow-sm border border-neutral-200 dark:border-neutral-700 p-6">
              <div className="space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3 flex-1">
                    <Skeleton className="h-4 w-4 rounded-full mt-1" />
                    <div className="flex-1">
                      <Skeleton className="h-6 w-3/4 mb-2" />
                      <Skeleton className="h-4 w-full mb-1" />
                      <Skeleton className="h-4 w-5/6" />
                    </div>
                  </div>
                  <Skeleton className="h-8 w-24 rounded-full" />
                </div>
                <div className="flex items-center gap-2">
                  <Skeleton className="h-4 w-4 rounded-full" />
                  <Skeleton className="h-4 w-40" />
                </div>
                <div className="flex gap-2 pt-4 border-t border-neutral-100 dark:border-neutral-700">
                  {Array.from({ length: 3 }).map((_, j) => (
                    <Skeleton key={j} className="h-8 w-16" />
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : filteredPosts.length === 0 ? (
        <div className="bg-neutral-50 dark:bg-neutral-900 border-2 border-dashed border-neutral-300 dark:border-neutral-700 rounded-xl p-12 text-center">
          <CalendarIcon className="w-16 h-16 text-neutral-400 dark:text-neutral-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">
            {selectedStatus === 'all' ? 'No scheduled posts' : `No ${selectedStatus} posts`}
          </h3>
          <p className="text-neutral-600 dark:text-neutral-400">
            {selectedStatus === 'all'
              ? 'Schedule your first post from the post detail page'
              : `Try selecting a different filter to see other posts`
            }
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredPosts.map((post) => (
            <div
              key={post.id}
              className="bg-white dark:bg-neutral-800 rounded-lg shadow-sm border border-neutral-200 dark:border-neutral-700 p-6 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-start gap-3 flex-1">
                  {getStatusIcon(post.status)}
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusBadgeClass(post.status)}`}>
                        {post.status.charAt(0).toUpperCase() + post.status.slice(1)}
                      </span>
                      <span className="text-sm text-neutral-600 dark:text-neutral-400">
                        {new Date(post.scheduledFor).toLocaleString('en-US', {
                          month: 'short',
                          day: 'numeric',
                          year: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                    </div>
                    <p className="text-neutral-700 dark:text-neutral-300 line-clamp-2 mb-3">
                      {post.content}
                    </p>
                    <div className="flex items-center gap-2 flex-wrap">
                      {post.accounts.map((account) => (
                        <div
                          key={account.id}
                          className="flex items-center gap-1 px-2 py-1 bg-neutral-100 dark:bg-neutral-700 rounded text-xs"
                        >
                          {account.profile_image_url && (
                            <img
                              src={account.profile_image_url}
                              alt={account.account_name}
                              className="w-4 h-4 rounded-full"
                            />
                          )}
                          <span className="font-medium text-neutral-700 dark:text-neutral-300">{account.account_name}</span>
                          <span className="text-neutral-500 dark:text-neutral-400">({account.platform})</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Show error message if failed */}
              {post.status === 'failed' && post.errorMessage && (
                <div className="mt-4 p-3 bg-error-50 dark:bg-error-900/20 border border-error-200 dark:border-error-700 rounded-lg">
                  <p className="text-sm text-error-800 dark:text-error-300">
                    <strong>Error:</strong> {post.errorMessage}
                  </p>
                </div>
              )}

              {/* Show publish results if published/partial */}
              {(post.status === 'published' || post.status === 'partial') && post.publishResults.length > 0 && (
                <div className="mt-4 space-y-2">
                  {post.publishResults.map((result, index) => (
                    <div
                      key={index}
                      className={`p-2 rounded text-sm ${
                        result.success
                          ? 'bg-success-50 dark:bg-success-900/20 text-success-800 dark:text-success-300'
                          : 'bg-error-50 dark:bg-error-900/20 text-error-800 dark:text-error-300'
                      }`}
                    >
                      {result.success ? (
                        <span className="flex items-center gap-1">
                          <Check className="w-3 h-3" />
                          Published to {result.platform}
                        </span>
                      ) : (
                        <span className="flex items-center gap-1">
                          <X className="w-3 h-3" />
                          Failed on {result.platform}: {result.error}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
    </Layout>
  );
}
