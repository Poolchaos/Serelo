/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { EventProps } from 'react-big-calendar';
import { Clock, CheckCircle, AlertCircle } from 'lucide-react';

interface Post {
  id: string;
  title: string;
  status: string; // scheduled, published, failed, cancelled
  channels: string[]; // linkedin, facebook, etc.
  postId?: string;
}

/**
 * Custom event component for calendar posts
 * Displays post as a colored card with status badge and channel icon
 * Adapts layout based on view type (Month vs Week/Day)
 */
export function PostEvent({ event }: EventProps) {
  const post: Post = event.resource;

  // Detect if we're in a time-based view (Week/Day) vs Month view
  // In time views, events have more vertical space, in month they're more horizontal
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const isTimeView = (event as any).isAllDay === false;

    // Status colors (for scheduled posts: scheduled, published, failed, cancelled, cancelled_by_downgrade)
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'scheduled':
        return 'bg-blue-50 border-blue-200 text-blue-700';
      case 'publishing':
        return 'bg-yellow-50 border-yellow-200 text-yellow-700';
      case 'published':
        return 'bg-green-50 border-green-200 text-green-700';
      case 'partial':
        return 'bg-orange-50 border-orange-200 text-orange-700';
      case 'failed':
        return 'bg-red-50 border-red-200 text-red-700';
      case 'cancelled':
        return 'bg-gray-50 border-gray-300 text-gray-600';
      case 'cancelled_by_downgrade':
        return 'bg-purple-50 border-purple-200 text-purple-700';
      default:
        return 'bg-gray-50 border-gray-200 text-gray-600';
    }
  };

  // Status icons
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'published':
        return <CheckCircle className="w-3 h-3" />;
      case 'scheduled':
        return <Clock className="w-3 h-3" />;
      case 'failed':
      case 'cancelled':
        return <AlertCircle className="w-3 h-3" />;
      default:
        return <Clock className="w-3 h-3" />;
    }
  };

  // Platform icons - show first platform
  const getPlatformBadge = (channels: string[]) => {
    if (!channels || channels.length === 0) return null;

    const firstChannel = channels[0];
    const hasMultiple = channels.length > 1;

    const getBadgeText = () => {
      switch (firstChannel) {
        case 'linkedin':
          return 'in';
        case 'facebook':
          return 'f';
        case 'twitter':
          return 'x';
        default:
          return firstChannel.charAt(0).toUpperCase();
      }
    };

    return (
      <span className="text-xs font-medium text-blue-700">
        {getBadgeText()}{hasMultiple ? '+' : ''}
      </span>
    );
  };

  const statusColor = getStatusColor(post.status);

  // Time-based view (Week/Day): Vertical compact layout
  if (isTimeView) {
    return (
      <div
        className={`${statusColor} border rounded p-1.5 text-xs font-medium cursor-pointer hover:shadow-md transition-shadow h-full flex flex-col gap-0.5`}
        title={`${event.title} - ${post.status} - ${post.channels.join(', ')}`}
      >
        {/* Top row: Platform badge only */}
        <div className="flex items-center justify-between flex-shrink-0">
          <span className="flex-shrink-0 w-4 h-4 rounded-full bg-white flex items-center justify-center">
            {getPlatformBadge(post.channels)}
          </span>
          {getStatusIcon(post.status)}
        </div>
        {/* Content: Truncated title */}
        <div className="flex-1 overflow-hidden text-left">
          <p className="line-clamp-2 text-[10px] leading-tight font-normal">{event.title}</p>
        </div>
      </div>
    );
  }

  // Month view: Horizontal compact layout
  return (
    <div
      className={`${statusColor} border rounded px-2 py-1 text-xs font-medium truncate cursor-pointer hover:shadow-md transition-shadow`}
      title={`${event.title} - ${post.status} - ${post.channels.join(', ')}`}
    >
      <div className="flex items-center gap-1">
        {getStatusIcon(post.status)}
        <span className="truncate flex-1">{event.title}</span>
        <span className="flex-shrink-0 w-4 h-4 rounded-full bg-white flex items-center justify-center">
          {getPlatformBadge(post.channels)}
        </span>
      </div>
    </div>
  );
}
