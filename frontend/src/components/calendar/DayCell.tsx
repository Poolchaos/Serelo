/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { format, isSameDay } from 'date-fns';

interface DayCellProps {
  date: Date;
  events: Array<{ start: Date; end: Date }>;
}

/**
 * Custom day cell for month view
 * Shows date number and count badge if multiple posts
 */
export function DayCell({ date, events }: DayCellProps) {
  // Count events for this specific day
  const dayEvents = events.filter(event => isSameDay(event.start, date));
  const count = dayEvents.length;

  return (
    <div className="h-full flex flex-col items-center justify-start pt-1">
      <div className="flex items-center gap-1">
        <span className="text-sm font-medium">{format(date, 'd')}</span>
        {count > 1 && (
          <span className="inline-flex items-center justify-center px-1.5 py-0.5 text-xs font-bold text-white bg-blue-600 rounded-full">
            {count}
          </span>
        )}
      </div>
    </div>
  );
}
