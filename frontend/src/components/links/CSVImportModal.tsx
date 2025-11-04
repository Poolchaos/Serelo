/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * CSVImportModal Component
 *
 * Modal for bulk importing links from CSV file
 */

import { useState, FormEvent, useRef } from 'react';
import { Upload, FileText, AlertCircle, CheckCircle, SkipForward, XCircle } from 'lucide-react';
import { Modal } from '../common/Modal';

interface CSVImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (file: File, skipDuplicates: boolean) => Promise<{
    success: number;
    skipped: number;
    failed: number;
    errors: Array<{ row: number; error: string } | string>;
  }>;
}

export function CSVImportModal({ isOpen, onClose, onSubmit }: CSVImportModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [skipDuplicates, setSkipDuplicates] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<{
    success: number;
    skipped: number;
    failed: number;
    errors: Array<{ row: number; error: string } | string>;
  } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  if (!isOpen) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      // Validate file type
      if (!selectedFile.name.endsWith('.csv')) {
        setError('Please select a CSV file');
        setFile(null);
        return;
      }

      // Validate file size (max 5MB)
      if (selectedFile.size > 5 * 1024 * 1024) {
        setError('File size must be less than 5MB');
        setFile(null);
        return;
      }

      setFile(selectedFile);
      setError('');
      setResult(null);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    if (!file) {
      setError('Please select a CSV file');
      return;
    }

    setLoading(true);

    try {
      const importResult = await onSubmit(file, skipDuplicates);
      setResult(importResult);

      // If successful, reset file input
      if (importResult.failed === 0 || importResult.success > 0) {
        setFile(null);
        if (fileInputRef.current) {
          fileInputRef.current.value = '';
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to import CSV');
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading) {
      setFile(null);
      setError('');
      setResult(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      onClose();
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Import Links from CSV"
      size="lg"
      loading={loading}
      footer={
        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={handleClose}
            className="btn btn-outline"
            disabled={loading}
          >
            {result ? 'Close' : 'Cancel'}
          </button>
          {!result && (
            <button
              type="submit"
              form="csv-import-form"
              className="btn btn-primary"
              disabled={loading || !file}
            >
              Import Links
            </button>
          )}
        </div>
      }
    >
      {/* Instructions */}
      <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <h3 className="text-sm font-semibold text-blue-900 mb-2 flex items-center gap-2">
          <FileText className="w-4 h-4" />
          CSV Format Requirements
        </h3>
        <ul className="text-sm text-blue-800 space-y-1">
          <li>• Required columns: <code className="bg-blue-100 px-1 rounded">sourcePage</code>, <code className="bg-blue-100 px-1 rounded">targetUrl</code>, <code className="bg-blue-100 px-1 rounded">anchorTexts</code></li>
          <li>• Optional column: <code className="bg-blue-100 px-1 rounded">priority</code> (low, medium, or high)</li>
          <li>• Separate multiple anchor texts with pipe <code className="bg-blue-100 px-1 rounded">|</code></li>
          <li>• Example: <code className="bg-blue-100 px-1 rounded">click here|learn more|read article</code></li>
        </ul>
      </div>

      {/* CSV Template Example */}
      <div className="mb-6 p-4 bg-gray-50 border border-gray-200 rounded-lg">
        <h3 className="text-sm font-semibold text-gray-900 mb-2">Example CSV Content</h3>
        <pre className="text-xs text-gray-700 overflow-x-auto">
sourcePage,targetUrl,anchorTexts,priority
/blog/seo-guide,https://example.com/tools,SEO tools|check our tools,high
/about,https://example.com/contact,contact us|get in touch,medium
        </pre>
      </div>

      {/* Form */}
      <form id="csv-import-form" onSubmit={handleSubmit} className="space-y-5">
            {/* File Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Select CSV File <span className="text-red-600">*</span>
              </label>
              <div className="flex items-center gap-3">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv"
                  onChange={handleFileChange}
                  className="hidden"
                  id="csv-file-input"
                  disabled={loading}
                />
                <label
                  htmlFor="csv-file-input"
                  className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-300 rounded-lg cursor-pointer hover:bg-gray-50 transition-colors"
                >
                  <Upload className="w-4 h-4 text-gray-600" />
                  <span className="text-sm text-gray-700">Choose File</span>
                </label>
                {file && (
                  <span className="text-sm text-gray-600 flex items-center gap-2">
                    <FileText className="w-4 h-4" />
                    {file.name} ({(file.size / 1024).toFixed(1)} KB)
                  </span>
                )}
              </div>
            </div>

            {/* Skip Duplicates Option */}
            <div className="flex items-start gap-3">
              <input
                type="checkbox"
                id="skip-duplicates"
                checked={skipDuplicates}
                onChange={(e) => setSkipDuplicates(e.target.checked)}
                className="mt-1"
                disabled={loading}
              />
              <label htmlFor="skip-duplicates" className="text-sm text-gray-700">
                <span className="font-medium">Skip duplicate target URLs</span>
                <p className="text-gray-500 mt-1">
                  When checked: Silently skip rows with duplicate target URLs.<br />
                  When unchecked: Report duplicate target URLs as errors in the results.
                </p>
              </label>
            </div>

            {/* Error Message */}
            {error && (
              <div className="bg-red-50 border border-red-200 rounded-md p-3 flex items-start gap-2">
                <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
                <p className="text-sm text-red-800">{error}</p>
              </div>
            )}

            {/* Import Result */}
            {result && (
              <div className="bg-green-50 border border-green-200 rounded-md p-4">
                <div className="flex items-start gap-2 mb-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <h4 className="text-sm font-semibold text-green-900 mb-2">Import Complete</h4>
                    <div className="text-sm text-green-800 space-y-1">
                      <p className="flex items-center gap-2">
                        <CheckCircle className="w-4 h-4" />
                        <span>Successfully imported: <strong>{result.success}</strong> links</span>
                      </p>
                      {result.skipped > 0 && (
                        <p className="flex items-center gap-2">
                          <SkipForward className="w-4 h-4" />
                          <span>Skipped (duplicates): <strong>{result.skipped}</strong> links</span>
                        </p>
                      )}
                      {result.failed > 0 && (
                        <p className="text-red-700 flex items-center gap-2">
                          <XCircle className="w-4 h-4" />
                          <span>Failed: <strong>{result.failed}</strong> links</span>
                        </p>
                      )}
                    </div>
                  </div>
                </div>

                {/* Show errors if any */}
                {result.errors && result.errors.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-green-300">
                    <h5 className="text-xs font-semibold text-green-900 mb-2">Errors:</h5>
                    <ul className="text-xs text-red-700 space-y-1 max-h-32 overflow-y-auto">
                      {result.errors.map((err, idx) => (
                        <li key={idx}>
                          • {typeof err === 'string'
                              ? err
                              : `Row ${err.row}: ${err.error}`}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </form>
        </Modal>
      );
    }
