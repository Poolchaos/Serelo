/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * LinkLibraryTable Component
 *
 * Displays and manages internal link opportunities with:
 * - Search by source page or target URL
 * - Filter by priority level
 * - Pagination
 * - Edit and delete actions
 */

import { useState } from 'react';
import { Search, Edit2, Trash2, ExternalLink } from 'lucide-react';

interface InternalLink {
  _id: string;
  projectId: string;
  sourcePage: string;
  targetUrl: string;
  anchorTexts: string[];
  priority: 'low' | 'medium' | 'high';
  createdAt: string;
  updatedAt: string;
}

interface LinkLibraryTableProps {
  links: InternalLink[];
  onEdit: (link: InternalLink) => void;
  onDelete: (linkId: string) => void;
}

const PRIORITY_COLORS = {
  high: 'bg-red-100 text-red-800',
  medium: 'bg-yellow-100 text-yellow-800',
  low: 'bg-green-100 text-green-800',
};

const PRIORITY_LABELS = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
};

export function LinkLibraryTable({ links, onEdit, onDelete }: LinkLibraryTableProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);

  // Filter links based on search and priority
  const filteredLinks = links.filter(link => {
    const matchesSearch = searchQuery === '' ||
      link.sourcePage.toLowerCase().includes(searchQuery.toLowerCase()) ||
      link.targetUrl.toLowerCase().includes(searchQuery.toLowerCase()) ||
      link.anchorTexts.some(text => text.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesPriority = priorityFilter === 'all' || link.priority === priorityFilter;

    return matchesSearch && matchesPriority;
  });

  const handleDeleteClick = (linkId: string) => {
    if (deleteConfirmId === linkId) {
      // Confirm delete
      onDelete(linkId);
      setDeleteConfirmId(null);
    } else {
      // Show confirmation
      setDeleteConfirmId(linkId);
      // Auto-reset after 3 seconds
      setTimeout(() => setDeleteConfirmId(null), 3000);
    }
  };

  return (
    <div className="space-y-4">
      {/* Search and Filter Bar */}
      <div className="flex flex-col sm:flex-row gap-4">
        {/* Search */}
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5 pointer-events-none" />
          <input
            type="text"
            placeholder="Search by source page, target URL, or anchor text..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input pl-10 w-full"
          />
        </div>

        {/* Priority Filter */}
        <div className="sm:w-48">
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="input w-full"
          >
            <option value="all">All Priorities</option>
            <option value="high">High Priority</option>
            <option value="medium">Medium Priority</option>
            <option value="low">Low Priority</option>
          </select>
        </div>
      </div>

      {/* Results Count */}
      {searchQuery || priorityFilter !== 'all' ? (
        <div className="text-sm text-gray-600">
          Showing {filteredLinks.length} of {links.length} links
        </div>
      ) : null}

      {/* Table */}
      {filteredLinks.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <Search className="w-12 h-12 mx-auto mb-3 text-gray-400" />
          <p>No links found matching your filters.</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full divide-y divide-gray-200" style={{ tableLayout: 'fixed' }}>
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider" style={{ width: '120px' }}>
                  Source Page
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider" style={{ width: '180px' }}>
                  Target URL
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Anchor Texts
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider" style={{ width: '100px' }}>
                  Priority
                </th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider" style={{ width: '100px' }}>
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {filteredLinks.map((link) => (
                <tr key={link._id} className="hover:bg-gray-50">
                  <td className="px-4 py-4 text-sm text-gray-900">
                    <div className="truncate" title={link.sourcePage}>
                      {link.sourcePage}
                    </div>
                  </td>
                  <td className="px-4 py-4 text-sm text-gray-900">
                    <a
                      href={link.targetUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1 text-blue-600 hover:text-blue-800 hover:underline"
                      title={link.targetUrl}
                    >
                      <span className="truncate">{link.targetUrl}</span>
                      <ExternalLink className="w-3 h-3 flex-shrink-0" />
                    </a>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-700">
                    <div className="flex flex-wrap gap-1">
                      {link.anchorTexts.map((text, idx) => (
                        <span
                          key={idx}
                          className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800"
                        >
                          {text}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="px-4 py-4 whitespace-nowrap text-sm">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${PRIORITY_COLORS[link.priority]}`}>
                      {PRIORITY_LABELS[link.priority]}
                    </span>
                  </td>
                  <td className="px-4 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => onEdit(link)}
                        className="text-blue-600 hover:text-blue-900 p-1 hover:bg-blue-50 rounded transition-colors"
                        title="Edit link"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDeleteClick(link._id)}
                        className={`p-1 rounded transition-colors ${
                          deleteConfirmId === link._id
                            ? 'text-white bg-red-600 hover:bg-red-700'
                            : 'text-red-600 hover:text-red-900 hover:bg-red-50'
                        }`}
                        title={deleteConfirmId === link._id ? 'Click again to confirm' : 'Delete link'}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
