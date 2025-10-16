import { Calendar as CalendarIcon, Clock, CheckCircle, AlertCircle } from 'lucide-react';

/**
 * Content Calendar Page
 *
 * View and manage all scheduled social media posts
 * Drag-and-drop rescheduling, filter by platform/status
 */
export function CalendarPage() {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Page Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
              <CalendarIcon className="w-8 h-8 text-blue-600" />
              Content Calendar
            </h1>
            <p className="text-gray-600 mt-2">
              View and manage your scheduled social media posts
            </p>
          </div>
        </div>
      </div>

      {/* Coming Soon Notice */}
      <div className="bg-blue-50 border-2 border-blue-200 rounded-xl p-8 text-center">
        <CalendarIcon className="w-16 h-16 text-blue-600 mx-auto mb-4" />
        <h2 className="text-2xl font-bold text-gray-900 mb-3">
          Content Calendar Coming Soon
        </h2>
        <p className="text-gray-700 mb-6 max-w-2xl mx-auto">
          The content calendar will provide a comprehensive view of all your scheduled posts
          with drag-and-drop rescheduling, platform filtering, and status tracking.
        </p>

        {/* Feature Preview */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 max-w-4xl mx-auto mt-8">
          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <CalendarIcon className="w-8 h-8 text-blue-600 mx-auto mb-2" />
            <h3 className="font-semibold text-gray-900 text-sm">Monthly View</h3>
            <p className="text-xs text-gray-600 mt-1">
              See all scheduled posts at a glance
            </p>
          </div>

          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <Clock className="w-8 h-8 text-purple-600 mx-auto mb-2" />
            <h3 className="font-semibold text-gray-900 text-sm">Status Tracking</h3>
            <p className="text-xs text-gray-600 mt-1">
              Monitor scheduled, published, and failed posts
            </p>
          </div>

          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <CheckCircle className="w-8 h-8 text-green-600 mx-auto mb-2" />
            <h3 className="font-semibold text-gray-900 text-sm">Drag & Drop</h3>
            <p className="text-xs text-gray-600 mt-1">
              Easily reschedule posts by dragging
            </p>
          </div>

          <div className="bg-white rounded-lg p-4 border border-gray-200">
            <AlertCircle className="w-8 h-8 text-orange-600 mx-auto mb-2" />
            <h3 className="font-semibold text-gray-900 text-sm">Platform Filters</h3>
            <p className="text-xs text-gray-600 mt-1">
              View posts by LinkedIn, Facebook, etc.
            </p>
          </div>
        </div>

        {/* CTA */}
        <div className="mt-8 pt-6 border-t border-blue-200">
          <p className="text-sm text-gray-700 mb-4">
            In the meantime, connect your social accounts and start generating content:
          </p>
          <div className="flex gap-3 justify-center">
            <a
              href="/social-accounts"
              className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
            >
              Connect Accounts
            </a>
            <a
              href="/generate"
              className="px-6 py-2 bg-white text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors font-medium"
            >
              Generate Content
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
