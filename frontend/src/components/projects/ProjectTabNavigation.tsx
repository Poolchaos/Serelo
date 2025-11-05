/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Link, useLocation, useParams } from 'react-router-dom';
import { LayoutDashboard, Sparkles, Table, Link2, FolderOpen, FileText } from 'lucide-react';
import { trackNavigation } from '../../services/analyticsService';

interface Tab {
  id: string;
  label: string;
  path: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

export function ProjectTabNavigation() {
  const { projectId } = useParams<{ projectId: string }>();
  const location = useLocation();

  const tabs: Tab[] = [
    {
      id: 'overview',
      label: 'Overview',
      path: `/projects/${projectId}`,
      icon: LayoutDashboard,
    },
    {
      id: 'posts',
      label: 'Posts',
      path: `/projects/${projectId}/posts`,
      icon: FileText,
    },
    {
      id: 'generate',
      label: 'Generate',
      path: `/projects/${projectId}/generate`,
      icon: Sparkles,
    },
    {
      id: 'sources',
      label: 'Sources',
      path: `/projects/${projectId}/sources`,
      icon: FolderOpen,
    },
    {
      id: 'bulk',
      label: 'Bulk',
      path: `/projects/${projectId}/bulk`,
      icon: Table,
      badge: 'Pro',
    },
    {
      id: 'links',
      label: 'Links',
      path: `/projects/${projectId}/links`,
      icon: Link2,
      badge: 'SEO',
    },
  ];

  // Determine active tab based on current path
  const getActiveTab = () => {
    const currentPath = location.pathname;

    // Exact match for overview (base path)
    if (currentPath === `/projects/${projectId}`) {
      return 'overview';
    }

    // Check for other paths
    for (const tab of tabs) {
      if (currentPath.startsWith(tab.path) && tab.id !== 'overview') {
        return tab.id;
      }
    }

    return 'overview';
  };

  const activeTabId = getActiveTab();

  return (
    <div className="bg-white border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Desktop Tabs */}
        <nav className="hidden md:flex -mb-px space-x-8" aria-label="Project sections">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTabId === tab.id;

            return (
              <Link
                key={tab.id}
                to={tab.path}
                className={`
                  group inline-flex items-center gap-2 py-4 px-1 border-b-2 font-medium text-sm
                  transition-colors duration-200
                  ${
                    isActive
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }
                `}
                aria-current={isActive ? 'page' : undefined}
                onClick={() => {
                  // Track tab navigation
                  if (projectId) {
                    trackNavigation.projectTabClick(tab.id, tab.label, projectId);
                  }
                }}
              >
                <Icon
                  className={`w-5 h-5 ${
                    isActive ? 'text-blue-600' : 'text-gray-400 group-hover:text-gray-500'
                  }`}
                />
                <span>{tab.label}</span>
                {tab.badge && (
                  <span
                    className={`
                      ml-1 px-2 py-0.5 text-xs font-semibold rounded
                      ${
                        isActive
                          ? 'bg-blue-100 text-blue-700'
                          : 'bg-gray-100 text-gray-600 group-hover:bg-gray-200'
                      }
                    `}
                  >
                    {tab.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Mobile Dropdown */}
        <div className="md:hidden py-3">
          <label htmlFor="tab-select" className="sr-only">
            Select a project section
          </label>
          <select
            id="tab-select"
            className="block w-full rounded-md border-gray-300 py-2 pl-3 pr-10 text-base focus:border-blue-500 focus:outline-none focus:ring-blue-500 sm:text-sm"
            value={activeTabId}
            onChange={(e) => {
              const selectedTab = tabs.find((tab) => tab.id === e.target.value);
              if (selectedTab) {
                window.location.href = selectedTab.path;
              }
            }}
          >
            {tabs.map((tab) => (
              <option key={tab.id} value={tab.id}>
                {tab.label}
                {tab.badge ? ` (${tab.badge})` : ''}
              </option>
            ))}
          </select>
        </div>
      </div>
    </div>
  );
}
