/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { View } from 'react-big-calendar';
import { Calendar, ChevronLeft, ChevronRight, RefreshCw } from 'lucide-react';
import { format } from 'date-fns';

interface CalendarToolbarProps {
  view: View;
  onViewChange: (view: View) => void;
  currentDate: Date;
  onNavigate: (action: 'PREV' | 'NEXT' | 'TODAY') => void;
  onRefresh: () => void;
  loading: boolean;
  platformFilter: string;
  onPlatformFilterChange: (platform: string) => void;
}

export function CalendarToolbar({
  view,
  onViewChange,
  currentDate,
  onNavigate,
  onRefresh,
  loading,
  platformFilter,
  onPlatformFilterChange,
}: CalendarToolbarProps) {
  return (
    <div className="bg-white border-b border-gray-200 px-3 sm:px-6 py-3 sm:py-4">
      {/* Mobile: Stack everything vertically */}
      <div className="flex flex-col gap-3 md:hidden">
        {/* Row 1: Title + Refresh */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Calendar className="w-5 h-5 text-blue-600" />
            <h1 className="text-lg font-bold text-gray-900">Calendar</h1>
          </div>
          <button
            onClick={onRefresh}
            disabled={loading}
            className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {/* Row 2: Date navigation */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button
              onClick={() => onNavigate('PREV')}
              className="p-1.5 hover:bg-gray-100 rounded transition-colors"
            >
              <ChevronLeft className="w-4 h-4 text-gray-600" />
            </button>
            <button
              onClick={() => onNavigate('TODAY')}
              className="px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-100 rounded transition-colors"
            >
              Today
            </button>
            <button
              onClick={() => onNavigate('NEXT')}
              className="p-1.5 hover:bg-gray-100 rounded transition-colors"
            >
              <ChevronRight className="w-4 h-4 text-gray-600" />
            </button>
          </div>
          <span className="text-sm font-semibold text-gray-900">
            {format(currentDate, 'MMM yyyy')}
          </span>
        </div>

        {/* Row 3: View toggle + Platform filter */}
        <div className="flex items-center gap-2">
          <div className="flex items-center bg-gray-100 rounded-lg p-0.5 flex-1">
            <button
              onClick={() => onViewChange('month')}
              className={`flex-1 px-2 py-1.5 text-xs font-medium rounded transition-colors ${
                view === 'month'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600'
              }`}
            >
              Month
            </button>
            <button
              onClick={() => onViewChange('week')}
              className={`flex-1 px-2 py-1.5 text-xs font-medium rounded transition-colors ${
                view === 'week'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600'
              }`}
            >
              Week
            </button>
            <button
              onClick={() => onViewChange('day')}
              className={`flex-1 px-2 py-1.5 text-xs font-medium rounded transition-colors ${
                view === 'day'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600'
              }`}
            >
              Day
            </button>
            <button
              onClick={() => onViewChange('agenda')}
              className={`flex-1 px-2 py-1.5 text-xs font-medium rounded transition-colors ${
                view === 'agenda'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600'
              }`}
            >
              Agenda
            </button>
          </div>
          <select
            value={platformFilter}
            onChange={(e) => onPlatformFilterChange(e.target.value)}
            className="px-2 py-1.5 border border-gray-300 rounded-lg text-xs font-medium text-gray-700 bg-white"
          >
            <option value="all">All</option>
            <option value="linkedin">LI</option>
            <option value="facebook">FB</option>
            <option value="twitter">X</option>
          </select>
        </div>
      </div>

      {/* Desktop: Original horizontal layout */}
      <div className="hidden md:flex items-center justify-between">
        {/* Left: Title + Date */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-3">
            <Calendar className="w-7 h-7 text-blue-600" />
            <h1 className="text-2xl font-bold text-gray-900">Content Calendar</h1>
          </div>

          {/* Date navigation */}
          <div className="flex items-center gap-2 ml-6">
            <button
              onClick={() => onNavigate('PREV')}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              aria-label="Previous month"
            >
              <ChevronLeft className="w-5 h-5 text-gray-600" />
            </button>

            <button
              onClick={() => onNavigate('TODAY')}
              className="px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            >
              Today
            </button>

            <button
              onClick={() => onNavigate('NEXT')}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              aria-label="Next month"
            >
              <ChevronRight className="w-5 h-5 text-gray-600" />
            </button>

            <span className="text-lg font-semibold text-gray-900 ml-2">
              {format(currentDate, 'MMMM yyyy')}
            </span>
          </div>
        </div>

        {/* Right: Filters + View toggle + Refresh */}
        <div className="flex items-center gap-3">
          {/* Platform Filter */}
          <select
            value={platformFilter}
            onChange={(e) => onPlatformFilterChange(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
          >
            <option value="all">All Platforms</option>
            <option value="linkedin">LinkedIn</option>
            <option value="facebook">Facebook</option>
            <option value="twitter">Twitter</option>
          </select>

          {/* View toggle */}
          <div className="flex items-center bg-gray-100 rounded-lg p-1">
            <button
              onClick={() => onViewChange('month')}
              className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
                view === 'month'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Month
            </button>
            <button
              onClick={() => onViewChange('week')}
              className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
                view === 'week'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Week
            </button>
            <button
              onClick={() => onViewChange('day')}
              className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
                view === 'day'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Day
            </button>
            <button
              onClick={() => onViewChange('agenda')}
              className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
                view === 'agenda'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Agenda
            </button>
          </div>

          {/* Refresh button - now primary action */}
          <button
            onClick={onRefresh}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            title="Load scheduled posts for current month"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>{loading ? 'Loading...' : 'Refresh'}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
