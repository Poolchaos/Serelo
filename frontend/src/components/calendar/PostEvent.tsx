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

  // Status colors (for scheduled posts: scheduled, published, failed, cancelled)
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'published':
        return 'bg-green-100 text-green-800 border-green-300';
      case 'scheduled':
        return 'bg-blue-100 text-blue-800 border-blue-300';
      case 'failed':
        return 'bg-red-100 text-red-800 border-red-300';
      case 'cancelled':
        return 'bg-gray-100 text-gray-800 border-gray-300';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-300';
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
