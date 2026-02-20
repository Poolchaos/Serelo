/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Skeleton Loading Components
 *
 * Reusable skeleton loaders for different UI elements
 * Provides visual feedback during data loading states
 */

interface SkeletonProps {
  className?: string;
  style?: React.CSSProperties;
}

/**
 * Base Skeleton component with shimmer animation
 * ALPHA-18: Added aria-live wrapper for screen reader announcements
 */
export function Skeleton({ className = '', style }: SkeletonProps) {
  return (
    <div role="status" aria-live="polite" aria-label="Loading">
      <div
        className={`animate-pulse bg-gray-200 rounded ${className}`}
        style={style}
        aria-hidden="true"
      />
    </div>
  );
}

/**
 * Skeleton for text lines
 */
export function SkeletonText({
  lines = 1,
  className = ''
}: {
  lines?: number;
  className?: string;
}) {
  return (
    <div className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          className={`h-4 ${i === lines - 1 ? 'w-3/4' : 'w-full'}`}
        />
      ))}
    </div>
  );
}

/**
 * Skeleton for card components
 */
export function SkeletonCard({ className = '' }: SkeletonProps) {
  return (
    <div className={`card ${className}`}>
      <div className="space-y-4">
        <Skeleton className="h-6 w-2/3" />
        <SkeletonText lines={3} />
        <div className="flex gap-2">
          <Skeleton className="h-8 w-20" />
          <Skeleton className="h-8 w-20" />
        </div>
      </div>
    </div>
  );
}

/**
 * Skeleton for avatar/profile image
 */
export function SkeletonAvatar({
  size = 'md',
  className = ''
}: {
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}) {
  const sizeClasses = {
    sm: 'h-8 w-8',
    md: 'h-12 w-12',
    lg: 'h-16 w-16',
  };

  return (
    <Skeleton
      className={`${sizeClasses[size]} rounded-full ${className}`}
    />
  );
}

/**
 * Skeleton for stat cards (dashboard)
 */
export function SkeletonStatCard({ className = '' }: SkeletonProps) {
  return (
    <div className={`card ${className}`}>
      <div className="flex items-start justify-between">
        <div className="space-y-2 flex-1">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-8 w-16" />
        </div>
        <Skeleton className="h-10 w-10 rounded-lg" />
      </div>
    </div>
  );
}

/**
 * Skeleton for list items
 */
export function SkeletonListItem({ className = '' }: SkeletonProps) {
  return (
    <div className={`flex items-start gap-3 p-4 border-b ${className}`}>
      <SkeletonAvatar size="sm" />
      <div className="flex-1 space-y-2">
        <Skeleton className="h-5 w-3/4" />
        <Skeleton className="h-4 w-full" />
        <div className="flex gap-2">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-3 w-20" />
        </div>
      </div>
    </div>
  );
}

/**
 * Skeleton for table rows
 */
export function SkeletonTableRow({
  columns = 4,
  className = ''
}: {
  columns?: number;
  className?: string;
}) {
  return (
    <tr className={className}>
      {Array.from({ length: columns }).map((_, i) => (
        <td key={i} className="px-4 py-3">
          <Skeleton className="h-4 w-full" />
        </td>
      ))}
    </tr>
  );
}

/**
 * Skeleton for project card
 */
export function SkeletonProjectCard({ className = '' }: SkeletonProps) {
  return (
    <div className={`card hover:shadow-md transition-shadow ${className}`}>
      <div className="space-y-3">
        <div className="flex items-start justify-between">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-6 w-6 rounded" />
        </div>
        <SkeletonText lines={2} />
        <div className="flex items-center gap-4 text-sm text-gray-500">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 w-24" />
        </div>
        <div className="flex gap-2 pt-2">
          <Skeleton className="h-9 w-24" />
          <Skeleton className="h-9 w-24" />
        </div>
      </div>
    </div>
  );
}

/**
 * Skeleton for source/post card
 */
export function SkeletonContentCard({ className = '' }: SkeletonProps) {
  return (
    <div className={`card ${className}`}>
      <div className="flex items-start gap-3">
        <Skeleton className="h-12 w-12 rounded" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-5 w-3/4" />
          <SkeletonText lines={2} />
          <div className="flex gap-2 mt-3">
            <Skeleton className="h-6 w-16 rounded-full" />
            <Skeleton className="h-6 w-20 rounded-full" />
          </div>
        </div>
      </div>
      <div className="flex gap-2 mt-4 pt-4 border-t">
        <Skeleton className="h-8 w-20" />
        <Skeleton className="h-8 w-20" />
        <Skeleton className="h-8 w-20" />
      </div>
    </div>
  );
}

/**
 * Skeleton for chart/graph
 */
export function SkeletonChart({
  height = 'h-64',
  className = ''
}: {
  height?: string;
  className?: string;
}) {
  return (
    <div className={`card ${className}`}>
      <Skeleton className="h-6 w-32 mb-4" />
      <div className={`${height} flex items-end justify-between gap-2`}>
        {Array.from({ length: 8 }).map((_, i) => (
          <Skeleton
            key={i}
            className="w-full"
            style={{ height: `${Math.random() * 60 + 40}%` }}
          />
        ))}
      </div>
    </div>
  );
}

/**
 * Skeleton for form inputs
 */
export function SkeletonInput({ className = '' }: SkeletonProps) {
  return (
    <div className={`space-y-2 ${className}`}>
      <Skeleton className="h-4 w-24" />
      <Skeleton className="h-10 w-full rounded-md" />
    </div>
  );
}

/**
 * Skeleton for button
 */
export function SkeletonButton({
  size = 'md',
  className = ''
}: {
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}) {
  const sizeClasses = {
    sm: 'h-8 w-20',
    md: 'h-10 w-24',
    lg: 'h-12 w-32',
  };

  return (
    <Skeleton
      className={`${sizeClasses[size]} rounded-md ${className}`}
    />
  );
}
