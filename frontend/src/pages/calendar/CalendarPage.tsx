/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, useMemo } from 'react';
import { Calendar as BigCalendar, dateFnsLocalizer, View } from 'react-big-calendar';
import withDragAndDrop from 'react-big-calendar/lib/addons/dragAndDrop';
import { format, parse, startOfWeek, getDay, addMonths, subMonths, startOfMonth, endOfMonth } from 'date-fns';
import { enUS } from 'date-fns/locale';
import { Calendar as CalendarIcon } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import 'react-big-calendar/lib/css/react-big-calendar.css';
import 'react-big-calendar/lib/addons/dragAndDrop/styles.css';
import './CalendarPage.css';
import { Layout } from '../../components/layout/Layout';
import { CalendarToolbar } from '../../components/calendar/CalendarToolbar';
import { PostEvent } from '../../components/calendar/PostEvent';
import { PostDetailModal } from '../../components/calendar/PostDetailModal';
import { DayCell } from '../../components/calendar/DayCell';
import EditPostModal from '../../components/calendar/EditPostModal';
import ConfirmDialog from '../../components/common/ConfirmDialog';
import { RescheduleConfirmModal } from '../../components/calendar/RescheduleConfirmModal';
import { useCalendarPosts } from '../../hooks/useCalendarPosts';
import { updateScheduledPost, cancelScheduledPost } from '../../services/scheduledPostService';
import type { ScheduledPost } from '../../services/scheduledPostService';

interface Post {
  id: string;
  title: string;
  start: Date;
  end: Date;
  status: string;
  channels: string[];
  postId?: string;
  fullPost?: ScheduledPost; // Include full post data for editing
}

// Configure date-fns localizer for react-big-calendar
const locales = {
  'en-US': enUS,
};

const localizer = dateFnsLocalizer({
  format,
  parse,
  startOfWeek,
  getDay,
  locales,
});

// Create drag-and-drop enabled calendar
const DnDCalendar = withDragAndDrop(BigCalendar);

/**
 * Visual Content Calendar Page
 *
 * Displays posts in month/week/day calendar views with:
 * - Visual post cards with status colors
 * - Drag-drop rescheduling
 * - Filter by channel/status/project
 * - Click to view/edit post details
 */
export function CalendarPage() {
  const navigate = useNavigate();

  // View state (month, week, day)
  const [view, setView] = useState<View>(() => {
    const saved = localStorage.getItem('calendar-view');
    return (saved as View) || 'month';
  });

  // Date navigation
  const [currentDate, setCurrentDate] = useState(new Date());

  // Platform filter
  const [platformFilter, setPlatformFilter] = useState('all');

  // Selected post for detail modal
  const [selectedPost, setSelectedPost] = useState<Post | null>(null);

  // Edit post state
  const [editingPost, setEditingPost] = useState<ScheduledPost | null>(null);

  // Delete confirmation state
  const [deletingPost, setDeletingPost] = useState<ScheduledPost | null>(null);

  // Reschedule confirmation state
  const [rescheduling, setRescheduling] = useState<{
    post: ScheduledPost;
    oldDate: Date;
    newDate: Date;
  } | null>(null);
  const [isRescheduling, setIsRescheduling] = useState(false);

  // Calculate date range for data fetching - memoize to prevent infinite loops
  const dateRange = useMemo(() => {
    const start = startOfMonth(currentDate);
    const end = endOfMonth(currentDate);
    return { start, end };
  }, [currentDate]);

  // Fetch posts for current date range
  const { posts, loading, error, refetch } = useCalendarPosts(
    dateRange.start,
    dateRange.end
  );

  // Save view preference
  useEffect(() => {
    localStorage.setItem('calendar-view', view);
  }, [view]);

  // Handle view change
  const handleViewChange = (newView: View) => {
    setView(newView);
  };

  // Handle date navigation
  const handleNavigate = (action: 'PREV' | 'NEXT' | 'TODAY') => {
    if (action === 'TODAY') {
      setCurrentDate(new Date());
    } else if (action === 'PREV') {
      setCurrentDate(prev => subMonths(prev, 1));
    } else if (action === 'NEXT') {
      setCurrentDate(prev => addMonths(prev, 1));
    }
  };

  // Handle event selection (click on post)
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const handleSelectEvent = (event: any) => {
    setSelectedPost(event.resource);
  };

  const handleCloseModal = () => {
    setSelectedPost(null);
  };

  const handleViewFullPost = (postId: string) => {
    navigate(`/posts/${postId}`);
  };

  // Handle edit button click from detail modal
  const handleEditClick = (post: Post | null) => {
    if (!post) return;

    // Use the full post data if available
    if (post.fullPost) {
      setEditingPost(post.fullPost);
    } else {
      // Fallback: create from partial data (shouldn't happen normally)
      const scheduledPost: ScheduledPost = {
        id: post.id,
        content: post.title,
        accountIds: post.channels,
        accounts: [],
        scheduledFor: post.start.toISOString(),
        status: post.status as 'scheduled' | 'publishing' | 'published' | 'partial' | 'failed' | 'cancelled',
        publishResults: [],
        createdAt: '',
        updatedAt: '',
      };
      setEditingPost(scheduledPost);
    }
  };

  // Handle delete button click from detail modal
  const handleDeleteClick = (post: Post | null) => {
    if (!post) return;

    // Use the full post data if available
    if (post.fullPost) {
      setDeletingPost(post.fullPost);
    } else {
      // Fallback: create from partial data
      const scheduledPost: ScheduledPost = {
        id: post.id,
        content: post.title,
        accountIds: post.channels,
        accounts: [],
        scheduledFor: post.start.toISOString(),
        status: post.status as 'scheduled' | 'publishing' | 'published' | 'partial' | 'failed' | 'cancelled',
        publishResults: [],
        createdAt: '',
        updatedAt: '',
      };
      setDeletingPost(scheduledPost);
    }
  };

  // Handle edit post
  const handleEditPost = async (post: ScheduledPost, updates: { content?: string; scheduledFor?: string; accountIds?: string[] }) => {
    try {
      await updateScheduledPost(post.id, updates);
      toast.success('Post updated successfully');
      setEditingPost(null);
      refetch(); // Reload calendar data
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to update post';
      toast.error(message);
      throw error;
    }
  };

  // Handle delete post
  const handleDeletePost = async () => {
    if (!deletingPost) return;

    try {
      await cancelScheduledPost(deletingPost.id);
      toast.success('Post cancelled successfully');
      setDeletingPost(null);
      refetch(); // Reload calendar data
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to cancel post';
      toast.error(message);
    }
  };

  // Handle drag-and-drop event move
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const handleEventDrop = ({ event, start }: any) => {
    const post = event.resource as Post;
    const newStart = typeof start === 'string' ? new Date(start) : start;

    // Prevent rescheduling past dates
    const now = new Date();
    if (newStart < now) {
      toast.error('Cannot reschedule to a past date');
      return;
    }

    // Prevent rescheduling published/failed posts
    if (post.fullPost && ['published', 'failed'].includes(post.fullPost.status)) {
      toast.error(`Cannot reschedule ${post.fullPost.status} posts`);
      return;
    }

    // Show confirmation modal
    if (post.fullPost) {
      setRescheduling({
        post: post.fullPost,
        oldDate: post.start,
        newDate: newStart,
      });
    }
  };

  // Confirm reschedule
  const handleConfirmReschedule = async () => {
    if (!rescheduling) return;

    setIsRescheduling(true);
    try {
      // Update the scheduled time
      await updateScheduledPost(rescheduling.post.id, {
        scheduledFor: rescheduling.newDate.toISOString(),
      });

      toast.success('Post rescheduled successfully');
      setRescheduling(null);
      refetch(); // Reload calendar data
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to reschedule post';
      toast.error(message);
    } finally {
      setIsRescheduling(false);
    }
  };

  // Cancel reschedule
  const handleCancelReschedule = () => {
    setRescheduling(null);
  };

  // Filter posts by platform
  const filteredPosts = useMemo(() => {
    if (platformFilter === 'all') return posts;
    return posts.filter(post => post.channels.includes(platformFilter));
  }, [posts, platformFilter]);

  // Convert posts to calendar events (posts are already transformed from hook)
  // Make events instantaneous (start = end) since posts are published at a specific time
  const events = filteredPosts.map((post: Post) => ({
    id: post.id,
    title: post.title,
    start: post.start,
    end: post.start, // Instantaneous event - no duration
    resource: post, // Store full post data
  }));

  return (
    <Layout className="!px-0 !py-0">
      <div className="h-full flex flex-col">
        {/* Toolbar */}
        <CalendarToolbar
          view={view}
          onViewChange={handleViewChange}
          currentDate={currentDate}
          onNavigate={handleNavigate}
          onRefresh={refetch}
          loading={loading}
          platformFilter={platformFilter}
          onPlatformFilterChange={setPlatformFilter}
        />

        {/* Calendar */}
        <div className="flex-1 p-0 sm:p-6 bg-gray-50">
          {error ? (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-center m-3 sm:m-0">
              <p className="text-red-800">Failed to load posts: {error.message}</p>
              <button
                onClick={() => refetch()}
                className="mt-2 text-sm text-red-600 hover:text-red-700 underline"
              >
                Try again
              </button>
            </div>
          ) : posts.length === 0 && !loading ? (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-8 text-center m-3 sm:m-0">
              <CalendarIcon className="w-16 h-16 text-blue-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-gray-900 mb-2">No Scheduled Posts</h3>
              <p className="text-gray-600 mb-4">
                Click the "Refresh" button above to load your scheduled posts for {format(currentDate, 'MMMM yyyy')}.
              </p>
              <button
                onClick={() => refetch()}
                className="px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
              >
                Load Posts
              </button>
            </div>
          ) : filteredPosts.length === 0 ? (
            <div className="bg-gray-50 border border-gray-200 rounded-lg p-8 text-center m-3 sm:m-0">
              <CalendarIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-gray-900 mb-2">No Posts for {platformFilter === 'all' ? 'All Platforms' : platformFilter.charAt(0).toUpperCase() + platformFilter.slice(1)}</h3>
              <p className="text-gray-600 mb-4">
                Try selecting a different platform filter or date range.
              </p>
            </div>
          ) : (
            <div className="bg-white rounded-none sm:rounded-lg shadow-sm border-0 sm:border border-gray-200 p-1 sm:p-4">
              <DnDCalendar
                localizer={localizer}
                events={events}
                view={view}
                onView={handleViewChange}
                date={currentDate}
                onNavigate={(date: Date) => setCurrentDate(date)}
                onSelectEvent={handleSelectEvent}
                onEventDrop={handleEventDrop}
                draggableAccessor={() => true} // All events are draggable
                resizable={false} // Disable resizing, only allow drag-and-drop
                components={{
                  event: PostEvent, // Custom post card component
                  month: {
                    dateHeader: ({ date }: { date: Date }) => (
                      <DayCell date={date} events={events} />
                    ),
                  },
                }}
                // Better handling of overlapping events
                step={30} // 30-minute intervals
                timeslots={1} // 1 slot per step (30-min slots)
                // Format event time display - just show start time for instantaneous events
                formats={{
                  eventTimeRangeFormat: () => '', // Hide time range in event
                  eventTimeRangeStartFormat: ({ start }: { start: Date }) =>
                    format(start, 'h:mm a'), // Just show start time
                }}
                style={{ height: '800px', width: '100%' }}
                popup
                selectable
              />
            </div>
          )}
        </div>
      </div>

      {/* Post Detail Modal */}
      {selectedPost && (
        <PostDetailModal
          post={selectedPost}
          onClose={handleCloseModal}
          onViewFullPost={handleViewFullPost}
          onEdit={handleEditClick}
          onDelete={handleDeleteClick}
        />
      )}

      {/* Edit Post Modal */}
      {editingPost && (
        <EditPostModal
          post={editingPost}
          onClose={() => setEditingPost(null)}
          onSave={(updates) => handleEditPost(editingPost, updates)}
        />
      )}

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        isOpen={deletingPost !== null}
        title="Cancel Scheduled Post?"
        message={`Are you sure you want to cancel this scheduled post? This action cannot be undone.`}
        confirmLabel="Cancel Post"
        cancelLabel="Keep Post"
        variant="danger"
        onConfirm={handleDeletePost}
        onCancel={() => setDeletingPost(null)}
      />

      {/* Reschedule Confirmation Modal */}
      {rescheduling && (
        <RescheduleConfirmModal
          isOpen={true}
          postTitle={rescheduling.post.content}
          oldDate={rescheduling.oldDate}
          newDate={rescheduling.newDate}
          onConfirm={handleConfirmReschedule}
          onCancel={handleCancelReschedule}
          loading={isRescheduling}
        />
      )}
    </Layout>
  );
}
