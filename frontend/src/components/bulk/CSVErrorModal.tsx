import React, { useState, useMemo } from 'react';
import { Download, X } from 'lucide-react';
import { ErrorSummaryCard } from './ErrorSummaryCard';
import { ErrorTable } from './ErrorTable';

export interface CSVError {
  row: number;
  column?: string;
  message: string;
  suggestion?: string;
  docsUrl?: string;
  category: 'VALIDATION' | 'MODERATION' | 'QUOTA' | 'SYSTEM' | 'MISSING_DATA';
  severity: 'ERROR' | 'WARNING';
}

export interface ErrorSummary {
  total_errors: number;
  total_warnings: number;
  affected_rows: number;
  by_category: {
    VALIDATION?: number;
    MODERATION?: number;
    QUOTA?: number;
    SYSTEM?: number;
    MISSING_DATA?: number;
  };
  by_severity: {
    ERROR: number;
    WARNING: number;
  };
}

interface CSVErrorModalProps {
  isOpen: boolean;
  onClose: () => void;
  errors: CSVError[];
  summary: ErrorSummary;
  docsUrl?: string;
}

export const CSVErrorModal: React.FC<CSVErrorModalProps> = ({
  isOpen,
  onClose,
  errors,
  summary,
  docsUrl,
}) => {
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Filter errors by category and search term
  const filteredErrors = useMemo(() => {
    let filtered = errors;

    // Filter by category
    if (selectedCategory !== 'all') {
      filtered = filtered.filter((error) => error.category === selectedCategory);
    }

    // Filter by search term (row number or column name)
    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      filtered = filtered.filter(
        (error) =>
          error.row.toString().includes(term) ||
          error.column?.toLowerCase().includes(term) ||
          error.message.toLowerCase().includes(term)
      );
    }

    return filtered;
  }, [errors, selectedCategory, searchTerm]);

  // Download error report as CSV
  const handleDownloadReport = () => {
    const csvContent = [
      ['Row', 'Column', 'Severity', 'Category', 'Message', 'Suggestion', 'Docs URL'],
      ...errors.map((error) => [
        error.row,
        error.column || '',
        error.severity,
        error.category,
        error.message,
        error.suggestion || '',
        error.docsUrl || '',
      ]),
    ]
      .map((row) => row.map((cell) => `"${cell}"`).join(','))
      .join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `csv-errors-${Date.now()}.csv`);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <>
      {/* Modal Overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-center justify-center p-4"
          onClick={onClose}
        >
          {/* Modal Content */}
          <div
            className="bg-white rounded-lg shadow-xl max-w-5xl w-full max-h-[90vh] flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header */}
            <div className="px-6 py-4 border-b border-gray-200">
              <div className="flex items-start justify-between">
                <div>
                  <h2 className="text-2xl font-bold text-red-600">CSV Upload Failed</h2>
                  <p className="mt-2 text-sm text-gray-600">
                    Found {summary.total_errors} error{summary.total_errors !== 1 ? 's' : ''} and{' '}
                    {summary.total_warnings} warning{summary.total_warnings !== 1 ? 's' : ''} in
                    your CSV file. Please fix the issues below and try again.
                  </p>
                </div>
                <button
                  onClick={onClose}
                  className="text-gray-400 hover:text-gray-600 p-1"
                  aria-label="Close"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            {/* Body */}
            <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
              {/* Error Summary Card */}
              <ErrorSummaryCard summary={summary} />

              {/* Action Buttons */}
              <div className="flex items-center justify-between gap-4 py-4 border-t border-b">
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    placeholder="Search by row, column, or message..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="px-3 py-2 border border-gray-300 rounded-md w-80 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-500">
                    {filteredErrors.length} of {errors.length} errors
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {docsUrl && (
                    <a
                      href={docsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
                    >
                      View CSV Guide
                    </a>
                  )}
                  <button
                    onClick={handleDownloadReport}
                    className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
                  >
                    <Download className="h-4 w-4" />
                    Download Report
                  </button>
                </div>
              </div>

              {/* Error Tabs by Category */}
              <div>
                <div className="flex border-b border-gray-200 mb-4">
                  <button
                    onClick={() => setSelectedCategory('all')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      selectedCategory === 'all'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    All ({errors.length})
                  </button>
                  <button
                    onClick={() => setSelectedCategory('VALIDATION')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      selectedCategory === 'VALIDATION'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    Validation ({summary.by_category.VALIDATION || 0})
                  </button>
                  <button
                    onClick={() => setSelectedCategory('MISSING_DATA')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      selectedCategory === 'MISSING_DATA'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    Missing Data ({summary.by_category.MISSING_DATA || 0})
                  </button>
                  <button
                    onClick={() => setSelectedCategory('MODERATION')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      selectedCategory === 'MODERATION'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    Moderation ({summary.by_category.MODERATION || 0})
                  </button>
                  <button
                    onClick={() => setSelectedCategory('QUOTA')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      selectedCategory === 'QUOTA'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    Quota ({summary.by_category.QUOTA || 0})
                  </button>
                  <button
                    onClick={() => setSelectedCategory('SYSTEM')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                      selectedCategory === 'SYSTEM'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    System ({summary.by_category.SYSTEM || 0})
                  </button>
                </div>

                <ErrorTable errors={filteredErrors} />
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
