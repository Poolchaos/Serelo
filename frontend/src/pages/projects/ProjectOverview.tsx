/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Link, useOutletContext } from 'react-router-dom';
import { Sparkles, Table, Link2, FolderOpen, FileText, TrendingUp, ArrowRight } from 'lucide-react';
import { ProjectContextType } from './ProjectLayout';

/**
 * ProjectOverview Component
 *
 * Default landing page for a project. Shows project stats, description,
 * recent posts, and quick action buttons to navigate to other sections.
 */
export function ProjectOverview() {
  const { project, sources, posts } = useOutletContext<ProjectContextType>();

  // Calculate stats
  const totalPosts = posts.length;
  const totalSources = sources.length;
  const totalWords = posts.reduce((sum, post) => sum + (post.wordCount || 0), 0);
  const recentPosts = posts.slice(0, 3); // Show 3 most recent posts

  return (
    <div className="space-y-6">
      {/* Project Description Card */}
      <div className="card">
        <h2 className="text-lg font-bold text-gray-900 mb-2">About This Project</h2>
        <p className="text-gray-600">
          {project.description || 'No description provided. Add one to help organize your content strategy.'}
        </p>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card bg-blue-50 border-blue-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-blue-600">Generated Posts</p>
              <p className="text-3xl font-bold text-blue-900 mt-1">{totalPosts}</p>
            </div>
            <FileText className="w-8 h-8 text-blue-400" />
          </div>
        </div>

        <div className="card bg-green-50 border-green-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-green-600">Source Files</p>
              <p className="text-3xl font-bold text-green-900 mt-1">{totalSources}</p>
            </div>
            <FolderOpen className="w-8 h-8 text-green-400" />
          </div>
        </div>

        <div className="card bg-purple-50 border-purple-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-purple-600">Total Words</p>
              <p className="text-3xl font-bold text-purple-900 mt-1">
                {totalWords.toLocaleString()}
              </p>
            </div>
            <TrendingUp className="w-8 h-8 text-purple-400" />
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card">
        <h2 className="text-lg font-bold text-gray-900 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Generate Post */}
          <Link
            to={`/projects/${project.id}/generate`}
            className="flex items-start gap-4 p-4 rounded-lg border-2 border-blue-200 bg-blue-50 hover:bg-blue-100 transition-colors group"
          >
            <div className="p-2 bg-blue-600 text-white rounded-lg">
              <Sparkles className="w-5 h-5" />
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-gray-900 group-hover:text-blue-700">
                Generate Single Post
              </h3>
              <p className="text-sm text-gray-600 mt-1">
                Create a new blog post with AI assistance
              </p>
            </div>
          </Link>

          {/* Bulk Generator */}
          <Link
            to={`/projects/${project.id}/bulk`}
            className="flex items-start gap-4 p-4 rounded-lg border-2 border-purple-200 bg-purple-50 hover:bg-purple-100 transition-colors group"
          >
            <div className="p-2 bg-purple-600 text-white rounded-lg">
              <Table className="w-5 h-5" />
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-gray-900 group-hover:text-purple-700">
                Bulk Generation
              </h3>
              <p className="text-sm text-gray-600 mt-1">
                Generate multiple posts from a CSV file
              </p>
            </div>
          </Link>

          {/* Link Library */}
          <Link
            to={`/projects/${project.id}/links`}
            className="flex items-start gap-4 p-4 rounded-lg border-2 border-green-200 bg-green-50 hover:bg-green-100 transition-colors group"
          >
            <div className="p-2 bg-green-600 text-white rounded-lg">
              <Link2 className="w-5 h-5" />
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-gray-900 group-hover:text-green-700">
                Manage Links
              </h3>
              <p className="text-sm text-gray-600 mt-1">
                Add internal and external links for auto-linking
              </p>
            </div>
          </Link>

          {/* Manage Sources */}
          <Link
            to={`/projects/${project.id}/sources`}
            className="flex items-start gap-4 p-4 rounded-lg border-2 border-orange-200 bg-orange-50 hover:bg-orange-100 transition-colors group"
          >
            <div className="p-2 bg-orange-600 text-white rounded-lg">
              <FolderOpen className="w-5 h-5" />
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-gray-900 group-hover:text-orange-700">
                Manage Sources
              </h3>
              <p className="text-sm text-gray-600 mt-1">
                Upload and organize your content sources
              </p>
            </div>
          </Link>
        </div>
      </div>

      {/* Recent Posts */}
      {recentPosts.length > 0 && (
        <div className="card">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-bold text-gray-900">Recent Posts</h2>
            <Link
              to={`/projects/${project.id}/posts`}
              className="btn btn-secondary flex items-center gap-1.5 text-sm px-3 py-1.5"
            >
              View all
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
          <div className="space-y-3">
            {recentPosts.map((post) => (
              <Link
                key={post.id}
                to={`/posts/${post.id}`}
                className="block p-4 border border-gray-200 rounded-lg hover:border-primary-300 hover:shadow-sm transition-all cursor-pointer"
              >
                <h3 className="font-semibold text-gray-900 mb-1 hover:text-primary-700">{post.title}</h3>
                <div className="flex items-center gap-4 text-sm text-gray-500">
                  <span>{post.wordCount?.toLocaleString() || 0} words</span>
                  <span>•</span>
                  <span>{new Date(post.createdAt).toLocaleDateString()}</span>
                  {post.status && (
                    <>
                      <span>•</span>
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                          post.status === 'published'
                            ? 'bg-green-100 text-green-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}
                      >
                        {post.status}
                      </span>
                    </>
                  )}
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Empty State - No Posts */}
      {recentPosts.length === 0 && (
        <div className="card text-center py-12">
          <Sparkles className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">No Posts Yet</h3>
          <p className="text-gray-600 mb-6">
            Get started by generating your first post or uploading source files.
          </p>
          <Link
            to={`/projects/${project.id}/generate`}
            className="btn btn-primary inline-flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            Generate Your First Post
          </Link>
        </div>
      )}
    </div>
  );
}
