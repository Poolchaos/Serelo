/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Breadcrumb Navigation Component
 * Shows the current page hierarchy for better navigation context
 */
import { Link, useLocation } from 'react-router-dom';
import { trackNavigation } from '../../services/analyticsService';

interface BreadcrumbItem {
  label: string;
  path?: string;
  current?: boolean;
}

interface BreadcrumbProps {
  className?: string;
  customItems?: BreadcrumbItem[];
}

export function Breadcrumb({ className = '', customItems }: BreadcrumbProps) {
  const location = useLocation();

  // Generate breadcrumbs from current path if no custom items provided
  const generateBreadcrumbs = (): BreadcrumbItem[] => {
    const pathSegments = location.pathname.split('/').filter(Boolean);
    const breadcrumbs: BreadcrumbItem[] = [
      { label: 'Dashboard', path: '/dashboard' }
    ];

    let currentPath = '';
    pathSegments.forEach((segment, index) => {
      currentPath += `/${segment}`;

      // Skip dashboard since it's already included
      if (segment === 'dashboard') return;

      let label = segment;

      // Convert common segments to readable labels
      switch (segment) {
        case 'projects':
          label = 'Projects';
          break;
        case 'billing':
          label = 'Billing';
          break;
        case 'profile':
          label = 'Profile';
          break;
        case 'generate':
          label = 'Generate Content';
          break;
        case 'bulk':
          label = 'Bulk Generation';
          break;
        case 'posts':
          label = 'Posts';
          break;
        default:
          // For dynamic segments (like IDs), try to make them more readable
          if (segment.length > 10) {
            label = `${segment.substring(0, 8)}...`;
          } else {
            label = segment.charAt(0).toUpperCase() + segment.slice(1);
          }
      }

      const isLast = index === pathSegments.length - 1;
      breadcrumbs.push({
        label,
        path: isLast ? undefined : currentPath,
        current: isLast
      });
    });

    return breadcrumbs;
  };

  const items = customItems || generateBreadcrumbs();

  // Don't show breadcrumbs on dashboard or if only one item
  if (location.pathname === '/dashboard' || items.length <= 1) {
    return null;
  }

  return (
    <nav aria-label="Breadcrumb" className={`flex ${className}`}>
      <ol className="flex items-center space-x-1 text-sm text-gray-500">
        {items.map((item, index) => (
          <li key={index} className="flex items-center">
            {index > 0 && (
              <svg
                className="flex-shrink-0 h-4 w-4 text-gray-300 mx-2"
                fill="currentColor"
                viewBox="0 0 20 20"
                aria-hidden="true"
              >
                <path d="M5.555 17.776l8-16 .894.448-8 16-.894-.448z" />
              </svg>
            )}

            {item.current || !item.path ? (
              <span
                className={`font-medium ${item.current ? 'text-gray-900' : 'text-gray-500'}`}
                aria-current={item.current ? 'page' : undefined}
              >
                {item.label}
              </span>
            ) : (
              <Link
                to={item.path}
                className="text-gray-500 hover:text-gray-700 transition-colors"
                onClick={() => {
                  // Track breadcrumb navigation
                  trackNavigation.breadcrumbClick(item.path || '', item.label);
                }}
              >
                {item.label}
              </Link>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}