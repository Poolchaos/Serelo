import React, { useState } from 'react';
import { ChevronDown, ChevronRight, AlertCircle, AlertTriangle, Lightbulb, ExternalLink } from 'lucide-react';
import { CSVError } from './CSVErrorModal';

interface ErrorTableProps {
  errors: CSVError[];
}

export const ErrorTable: React.FC<ErrorTableProps> = ({ errors }) => {
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  const toggleRow = (index: number) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(index)) {
      newExpanded.delete(index);
    } else {
      newExpanded.add(index);
    }
    setExpandedRows(newExpanded);
  };

  const getSeverityColor = (severity: string) => {
    return severity === 'ERROR' ? 'text-red-600' : 'text-yellow-600';
  };

  const getSeverityIcon = (severity: string) => {
    return severity === 'ERROR' ? (
      <AlertCircle className="h-4 w-4 text-red-600" />
    ) : (
      <AlertTriangle className="h-4 w-4 text-yellow-600" />
    );
  };

  const getCategoryBadge = (category: string) => {
    const colors: Record<string, string> = {
      VALIDATION: 'bg-blue-100 text-blue-800',
      MODERATION: 'bg-red-100 text-red-800',
      QUOTA: 'bg-purple-100 text-purple-800',
      SYSTEM: 'bg-gray-100 text-gray-800',
      MISSING_DATA: 'bg-orange-100 text-orange-800',
    };

    return (
      <span
        className={`px-2 py-1 rounded-full text-xs font-medium ${
          colors[category] || 'bg-gray-100 text-gray-800'
        }`}
      >
        {category.replace('_', ' ')}
      </span>
    );
  };

  if (errors.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <p>No errors found in this category.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {errors.map((error, index) => {
        const isExpanded = expandedRows.has(index);
        const hasSuggestion = Boolean(error.suggestion);

        return (
          <div
            key={index}
            className="border rounded-lg overflow-hidden hover:shadow-md transition-shadow"
          >
            {/* Error Header */}
            <div
              className="flex items-start gap-3 p-4 cursor-pointer hover:bg-gray-50"
              onClick={() => hasSuggestion && toggleRow(index)}
            >
              {/* Expand Icon */}
              <div className="flex-shrink-0 mt-0.5">
                {hasSuggestion ? (
                  isExpanded ? (
                    <ChevronDown className="h-4 w-4 text-gray-400" />
                  ) : (
                    <ChevronRight className="h-4 w-4 text-gray-400" />
                  )
                ) : (
                  <div className="w-4" />
                )}
              </div>

              {/* Severity Icon */}
              <div className="flex-shrink-0">{getSeverityIcon(error.severity)}</div>

              {/* Error Details */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium text-gray-900">Row {error.row}</span>
                  {error.column && (
                    <>
                      <span className="text-gray-400">•</span>
                      <span className="text-sm text-gray-600">{error.column}</span>
                    </>
                  )}
                  {getCategoryBadge(error.category)}
                </div>
                <p className={`text-sm ${getSeverityColor(error.severity)}`}>{error.message}</p>
              </div>

              {/* Docs Link */}
              {error.docsUrl && (
                <a
                  href={error.docsUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-shrink-0 text-blue-600 hover:text-blue-800"
                  onClick={(e) => e.stopPropagation()}
                >
                  <ExternalLink className="h-4 w-4" />
                </a>
              )}
            </div>

            {/* Suggestion (Expandable) */}
            {hasSuggestion && isExpanded && (
              <div className="px-4 pb-4 pl-11 border-t bg-blue-50">
                <div className="flex items-start gap-2 pt-3">
                  <Lightbulb className="h-4 w-4 text-blue-600 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="text-xs font-medium text-blue-900 mb-1">💡 SUGGESTION</p>
                    <p className="text-sm text-blue-800">{error.suggestion}</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
