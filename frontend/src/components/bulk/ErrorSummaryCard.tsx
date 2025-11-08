import React from 'react';
import { AlertCircle, AlertTriangle, FileX, Users } from 'lucide-react';
import { ErrorSummary } from './CSVErrorModal';

interface ErrorSummaryCardProps {
  summary: ErrorSummary;
}

export const ErrorSummaryCard: React.FC<ErrorSummaryCardProps> = ({ summary }) => {
  const categoryLabels: Record<string, string> = {
    VALIDATION: 'Validation',
    MODERATION: 'Content Moderation',
    QUOTA: 'Quota Exceeded',
    SYSTEM: 'System Error',
    MISSING_DATA: 'Missing Data',
  };

  const categoryIcons: Record<string, React.ReactNode> = {
    VALIDATION: <AlertCircle className="h-4 w-4" />,
    MODERATION: <AlertTriangle className="h-4 w-4" />,
    QUOTA: <Users className="h-4 w-4" />,
    SYSTEM: <FileX className="h-4 w-4" />,
    MISSING_DATA: <FileX className="h-4 w-4" />,
  };

  return (
    <div className="bg-red-50 border border-red-200 rounded-lg p-4">
      <div className="grid grid-cols-3 gap-4 mb-4">
        {/* Total Errors */}
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center h-10 w-10 rounded-full bg-red-100">
            <AlertCircle className="h-5 w-5 text-red-600" />
          </div>
          <div>
            <p className="text-sm text-gray-600">Errors</p>
            <p className="text-2xl font-bold text-red-600">{summary.total_errors}</p>
          </div>
        </div>

        {/* Total Warnings */}
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center h-10 w-10 rounded-full bg-yellow-100">
            <AlertTriangle className="h-5 w-5 text-yellow-600" />
          </div>
          <div>
            <p className="text-sm text-gray-600">Warnings</p>
            <p className="text-2xl font-bold text-yellow-600">{summary.total_warnings}</p>
          </div>
        </div>

        {/* Affected Rows */}
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center h-10 w-10 rounded-full bg-gray-100">
            <FileX className="h-5 w-5 text-gray-600" />
          </div>
          <div>
            <p className="text-sm text-gray-600">Affected Rows</p>
            <p className="text-2xl font-bold text-gray-900">{summary.affected_rows}</p>
          </div>
        </div>
      </div>

      {/* Category Breakdown */}
      <div className="border-t border-red-200 pt-3">
        <p className="text-xs font-medium text-gray-600 mb-2">ERROR CATEGORIES</p>
        <div className="flex flex-wrap gap-2">
          {Object.entries(summary.by_category).map(([category, count]) => {
            if (count === 0) return null;
            return (
              <div
                key={category}
                className="flex items-center gap-2 px-3 py-1.5 bg-white border border-red-200 rounded-full text-sm"
              >
                {categoryIcons[category]}
                <span className="font-medium">{categoryLabels[category]}:</span>
                <span className="text-red-600 font-bold">{count}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
