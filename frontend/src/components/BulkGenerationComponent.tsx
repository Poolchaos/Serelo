/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useState, useCallback, useRef, useEffect } from 'react';
import { Upload, Download, FileText, CheckCircle, Clock, XCircle, Loader2, X, AlertCircle, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';
import { useSseJobProgress } from '../hooks/useSseJobProgress';
import { TemplateSelector } from './templates/TemplateSelector';
import { useUserPlan } from '../hooks/useUserPlan';
import type { Template, VariableValues } from '../types/template';
import { CSVErrorModal, type CSVError, type ErrorSummary } from './bulk/CSVErrorModal';
import { logger } from '../utils/logger';
import { ConfirmationModal } from './ConfirmationModal';

const log = logger.child({ component: 'BulkGenerationComponent' });

// Types for bulk generation
interface BulkJobResponse {
  bulkJobId: string;
  totalPosts: number;
  individualJobs: string[];
  postsStatus: BulkPostStatus[];
}

interface BulkPostStatus {
  rowIndex: number;
  topic: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  postId?: string;
  jobId: string;
  errorMessage?: string;
  progressMessage?: string;

  // Retry support fields
  errorType?: 'retriable' | 'permanent';
  retryCount?: number;
  lastRetryAt?: string;
}

interface BulkGenerationComponentProps {
  projectId: string;
  onJobCreated?: (jobResponse: BulkJobResponse) => void;
}

export function BulkGenerationComponent({ projectId, onJobCreated }: BulkGenerationComponentProps) {
  const [isDragOver, setIsDragOver] = useState(false);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [activeBulkJobId, setActiveBulkJobId] = useState<string | null>(null);

  // Template state
  const [showTemplateSelector, setShowTemplateSelector] = useState(false);
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null);

  // CSV Error Modal state
  const [showErrorModal, setShowErrorModal] = useState(false);
  const [csvErrors, setCsvErrors] = useState<CSVError[]>([]);
  const [errorSummary, setErrorSummary] = useState<ErrorSummary | null>(null);
  const [errorDocsUrl, setErrorDocsUrl] = useState<string | undefined>(undefined);

  // Confirmation modal state
  const [showRetryConfirm, setShowRetryConfirm] = useState(false);
  const [retriableCount, setRetriableCount] = useState(0);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Get user plan for template access check
  const { subscription } = useUserPlan();

  // Use custom hook for SSE progress - single source of truth
  const { progress } = useSseJobProgress(activeBulkJobId);

  // Check for active bulk job on mount
  useEffect(() => {
    const checkActiveJob = async () => {
      try {
        const token = localStorage.getItem('access_token');
        if (!token) return;

        // Check if user has an active bulk job for this project
        const response = await fetch(`/api/v1/posts/projects/${projectId}/active-bulk-job`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        // 204 No Content = no active job
        if (response.status === 204) {
          return;
        }

        if (!response.ok) {
          log.error('Failed to check for active bulk job', { status: response.status });
          return;
        }

        const activeJob = await response.json();
        log.debug('Found active bulk job', { bulkJobId: activeJob.bulkJobId });

        // Set the active job ID - the custom hook will handle the rest
        setActiveBulkJobId(activeJob.bulkJobId);
      } catch (error) {
        log.error('Failed to check for active bulk job', { error });
      }
    };

    checkActiveJob();
  }, [projectId]); // Only run on mount or project change

  // Cancel bulk job
  const cancelBulkJob = async () => {
    if (!activeBulkJobId) return;

    setCancelling(true);
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        toast.error('Authentication required');
        return;
      }

      const response = await fetch(`/api/v1/posts/bulk-jobs/${activeBulkJobId}/cancel`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        const error = await response.json();
        toast.error(error.detail || 'Failed to cancel bulk job');
        return;
      }

      const result = await response.json();
      toast.success(result.message || 'Bulk job cancelled');

      // Immediately clear the active job ID to reset the UI
      setActiveBulkJobId(null);
      setCsvFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }

    } catch (error) {
      log.error('Failed to cancel bulk job', { error, bulkJobId: activeBulkJobId });
      toast.error('Failed to cancel bulk job');
    } finally {
      setCancelling(false);
    }
  };

  // Template handlers
  const handleTemplateSelect = (template: Template, _variables: VariableValues) => {
    setSelectedTemplate(template);
    setShowTemplateSelector(false);
    toast.success(`Template "${template.name}" selected. Your CSV must include columns for each template variable.`);
  };

  const handleClearTemplate = () => {
    setSelectedTemplate(null);
    toast.success('Template cleared. You can now use standard bulk generation format.');
  };

  // Generate required CSV columns based on template
  const getRequiredCsvColumns = (): string[] => {
    if (!selectedTemplate) {
      return ['topic', 'custom_instructions'];
    }

    // Template mode: columns are template variable names
    const variableColumns = selectedTemplate.structure.variables.map(v => v.name);
    return ['topic', ...variableColumns];
  };

  // Download CSV template with correct headers
  const downloadTemplateCsv = () => {
    const columns = getRequiredCsvColumns();
    const csvContent = columns.join(',') + '\n';

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = selectedTemplate
      ? `bulk-template-${selectedTemplate.name.replace(/\s+/g, '-').toLowerCase()}.csv`
      : 'bulk-generation-template.csv';
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);

    toast.success('CSV template downloaded');
  };

  // Retry failed posts
  const retryFailedPosts = async () => {
    if (!activeBulkJobId || !progress) return;

    // Count retriable failed posts
    const retriableFailed = progress.postsStatus.filter(
      post => post.status === 'failed' &&
              post.errorType === 'retriable' &&
              (post.retryCount || 0) < 3
    );

    if (retriableFailed.length === 0) {
      toast.error('No posts available for retry');
      return;
    }

    // Store count and show confirmation modal
    setRetriableCount(retriableFailed.length);
    setShowRetryConfirm(true);
  };

  // Handle confirmed retry
  const handleConfirmedRetry = async () => {
    if (!activeBulkJobId) return;

    setShowRetryConfirm(false);
    setUploading(true);

    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(`/api/v1/posts/bulk-jobs/${activeBulkJobId}/retry-failed`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to retry posts');
      }

      toast.success(`Retrying ${retriableCount} post${retriableCount > 1 ? 's' : ''}...`);

    } catch (error) {
      log.error('Failed to retry failed posts', { error, bulkJobId: activeBulkJobId });
      toast.error(error instanceof Error ? error.message : 'Failed to retry posts');
    } finally {
      setUploading(false);
    }
  };

  // Handle file selection
  const handleFileSelect = useCallback((file: File) => {
    if (!file.name.endsWith('.csv') && !file.name.endsWith('.xlsx')) {
      toast.error('Please select a CSV or Excel file');
      return;
    }

    if (file.size > 5 * 1024 * 1024) { // 5MB limit
      toast.error('File size must be less than 5MB');
      return;
    }

    setCsvFile(file);
  }, []);

  // Handle drag and drop
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);

    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) {
      handleFileSelect(files[0]);
    }
  }, [handleFileSelect]);

  // Download CSV template
  const downloadTemplate = async () => {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        toast.error('Please log in to download template');
        return;
      }

      const response = await fetch('/api/v1/posts/bulk-csv-template', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to download template');

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'bulk-generation-template.csv';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      toast.success('CSV template downloaded successfully');
    } catch (error) {
      log.error('Failed to download CSV template', { error });
      toast.error('Failed to download template');
    }
  };

  // Download Excel template with dropdown validation
  const downloadExcelTemplate = async () => {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        toast.error('Please log in to download template');
        return;
      }

      const response = await fetch('/api/v1/posts/bulk-excel-template', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to download template');

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'bulk-generation-template.xlsx';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      toast.success('Excel template downloaded successfully');
    } catch (error) {
      log.error('Failed to download Excel template', { error });
      toast.error('Failed to download Excel template');
    }
  };

  // Start bulk generation
  const startBulkGeneration = async () => {
    if (!csvFile) {
      toast.error('Please select a CSV or Excel file');
      return;
    }

    setUploading(true);

    try {
      const token = localStorage.getItem('access_token');
      const formData = new FormData();
      formData.append('csv_file', csvFile);

      // Add template_id if a template is selected
      if (selectedTemplate) {
        formData.append('template_id', selectedTemplate._id);
      }

      const response = await fetch(`/api/v1/posts/projects/${projectId}/generate-bulk`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        },
        body: formData,
        credentials: 'include',
      });

      if (!response.ok) {
        const errorData = await response.json();

        // Handle specific error cases with user-friendly messages
        if (response.status === 403) {
          if (errorData.detail?.includes('plan')) {
            toast.error('Your plan does not include bulk generation. Please upgrade to Starter or higher.');
          } else if (errorData.detail?.includes('cancelled')) {
            toast.error('Your subscription is cancelled. Please reactivate to use bulk generation.');
          } else if (errorData.detail?.includes('limit')) {
            toast.error('Too many posts in CSV. Your plan limit has been reached.');
          } else {
            toast.error('Access denied. Please check your subscription status.');
          }
        } else if (response.status === 400) {
          // CSV validation errors - show enhanced error modal if available
          const errors = errorData.detail?.errors || [];
          const summary = errorData.detail?.summary;
          const docsUrl = errorData.detail?.docs_url;

          if (errors.length > 0 && summary) {
            // Show enhanced error modal
            setCsvErrors(errors);
            setErrorSummary(summary);
            setErrorDocsUrl(docsUrl);
            setShowErrorModal(true);
          } else if (errors.length > 0) {
            // Fallback: Show first error as toast
            toast.error(`CSV validation failed: ${errors[0].message}`);
          } else {
            toast.error(errorData.detail?.message || errorData.detail || 'Invalid CSV format');
          }
        } else if (response.status === 413) {
          toast.error('Too many posts in CSV. Maximum allowed based on your plan.');
        } else if (response.status === 429) {
          toast.error('Rate limit exceeded. Please try again later.');
        } else {
          toast.error(errorData.detail?.message || errorData.detail || 'Failed to start bulk generation');
        }
        setUploading(false);
        return;
      }

      const jobResponse: BulkJobResponse = await response.json();
      onJobCreated?.(jobResponse);

      // Set active bulk job ID - the custom hook will automatically start SSE tracking
      setActiveBulkJobId(jobResponse.bulkJobId);

      toast.success(`Bulk generation started for ${jobResponse.totalPosts} posts`);

    } catch (error) {
      log.error('Failed to start bulk generation', { error, projectId });
      if (error instanceof Error) {
        // Error already handled above, just log it
        log.debug('Bulk generation error details', { message: error.message });
      } else {
        toast.error('Failed to connect to server. Please try again.');
      }
    } finally {
      setUploading(false);
    }
  };

  // Reset component state
  const reset = () => {
    setCsvFile(null);
    setActiveBulkJobId(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  // Get status icon
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'failed':
        return <XCircle className="w-4 h-4 text-red-500" />;
      case 'running':
        return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
      default:
        return <Clock className="w-4 h-4 text-gray-400" />;
    }
  };

  // Get status color classes
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-700 bg-green-50 border-green-200';
      case 'failed':
        return 'text-red-700 bg-red-50 border-red-200';
      case 'running':
        return 'text-blue-700 bg-blue-50 border-blue-200';
      default:
        return 'text-gray-700 bg-gray-50 border-gray-200';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <div className="flex justify-between items-start">
          <div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Bulk Post Generation</h2>
            <p className="text-gray-600">
              Generate multiple posts at once by uploading a CSV file with topics and settings.
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={downloadExcelTemplate}
              className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
              title="Excel with dropdown validation - Recommended!"
            >
              <Download className="w-4 h-4" />
              Download Excel Template
            </button>
            <button
              onClick={downloadTemplate}
              className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
              title="Plain CSV file"
            >
              <Download className="w-4 h-4" />
              CSV
            </button>
          </div>
        </div>
      </div>

      {!progress ? (
        <>
          {/* Template Selection Section (STARTER+ only) */}
          {subscription && subscription.plan_type !== 'free' && (
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <FileText className="w-5 h-5" />
                Select a Template (Optional)
              </h3>

              {!selectedTemplate ? (
                <div>
                  <p className="text-gray-600 mb-4">
                    Use a template to generate content with consistent structure. Your CSV columns will match the template's variable names.
                  </p>
                  <button
                    onClick={() => setShowTemplateSelector(true)}
                    className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                  >
                    <FileText className="w-4 h-4" />
                    Browse Templates
                  </button>
                </div>
              ) : (
                <div>
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-2">
                          <FileText className="w-5 h-5 text-blue-600" />
                          <h4 className="font-semibold text-gray-900">{selectedTemplate.name}</h4>
                        </div>
                        <p className="text-sm text-gray-600 mb-3">{selectedTemplate.description}</p>

                        <div className="text-sm">
                          <p className="font-medium text-gray-700 mb-2">
                            Required CSV Columns ({selectedTemplate.structure.variables.length + 1}):
                          </p>
                          <div className="flex flex-wrap gap-2">
                            <code className="px-2 py-1 bg-white border border-gray-300 rounded text-xs font-mono">
                              topic
                            </code>
                            {selectedTemplate.structure.variables.map((variable) => (
                              <code
                                key={variable.name}
                                className="px-2 py-1 bg-white border border-gray-300 rounded text-xs font-mono"
                              >
                                {variable.name}
                              </code>
                            ))}
                          </div>
                        </div>
                      </div>

                      <button
                        onClick={handleClearTemplate}
                        className="ml-4 p-1 hover:bg-blue-100 rounded transition-colors"
                        title="Clear template"
                      >
                        <X className="w-5 h-5 text-gray-500" />
                      </button>
                    </div>
                  </div>

                  <div className="flex items-start gap-2 p-3 bg-blue-50 border border-blue-200 rounded-lg mb-4">
                    <AlertCircle className="w-5 h-5 text-blue-600 mt-0.5 flex-shrink-0" />
                    <p className="text-sm text-blue-800">
                      Your CSV file must contain columns that match the variable names shown above. Each row will use the same template structure with different values.
                    </p>
                  </div>

                  <button
                    onClick={downloadTemplateCsv}
                    className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    Download CSV Template with Correct Headers
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Upload Section */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Upload File</h3>

            {/* File Upload Area */}
            <div
              className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                isDragOver
                  ? 'border-blue-400 bg-blue-50'
                  : csvFile
                  ? 'border-green-400 bg-green-50'
                  : 'border-gray-300 bg-gray-50 hover:border-gray-400'
              }`}
              onDragEnter={handleDragEnter}
              onDragLeave={handleDragLeave}
              onDragOver={handleDragOver}
              onDrop={handleDrop}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,.xlsx"
                onChange={(e) => e.target.files?.[0] && handleFileSelect(e.target.files[0])}
                className="hidden"
              />

              {csvFile ? (
                <div className="space-y-2">
                  <FileText className="w-12 h-12 text-green-500 mx-auto" />
                  <p className="text-lg font-medium text-green-700">{csvFile.name}</p>
                  <p className="text-sm text-green-600">
                    {(csvFile.size / 1024).toFixed(1)} KB • Ready to upload
                  </p>
                  <button
                    onClick={() => {
                      setCsvFile(null);
                      if (fileInputRef.current) fileInputRef.current.value = '';
                    }}
                    className="text-sm text-red-600 hover:text-red-700"
                  >
                    Remove file
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  <Upload className="w-12 h-12 text-gray-400 mx-auto" />
                  <p className="text-lg font-medium text-gray-700">
                    Drag and drop your CSV or Excel file here
                  </p>
                  <p className="text-sm text-gray-500">or</p>
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                  >
                    Choose File
                  </button>
                  <p className="text-xs text-gray-400 mt-2">
                    Supported formats: CSV, Excel (.xlsx) • Maximum file size: 5MB
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Start Generation Button */}
          <div className="flex justify-end">
            <button
              onClick={startBulkGeneration}
              disabled={!csvFile || uploading}
              className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-lg transition-colors font-medium"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Starting Generation...
                </>
              ) : (
                <>
                  <FileText className="w-5 h-5" />
                  Start Bulk Generation
                </>
              )}
            </button>
          </div>
        </>
      ) : (
        /* Progress Section */
        <div className="space-y-6">
          {/* Progress Overview */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-lg font-semibold text-gray-900">Generation Progress</h3>
              <div className="flex gap-2">
                <button
                  onClick={cancelBulkJob}
                  disabled={cancelling || progress?.overallStatus === 'completed' || progress?.overallStatus === 'failed'}
                  className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed text-white rounded-lg transition-colors text-sm font-medium"
                >
                  {cancelling ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Cancelling...
                    </>
                  ) : (
                    'Cancel Job'
                  )}
                </button>
                <button
                  onClick={reset}
                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-700 border border-gray-300 rounded-lg"
                >
                  Start New Batch
                </button>
              </div>
            </div>

            {progress && (
              <div className="space-y-4">
                {/* Progress Bar */}
                <div>
                  <div className="flex justify-between text-sm text-gray-600 mb-2">
                    <span>{progress.completedPosts + progress.failedPosts} of {progress.totalPosts} processed</span>
                    <span>{Math.round(((progress.completedPosts + progress.failedPosts) / progress.totalPosts) * 100)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                      style={{
                        width: `${((progress.completedPosts + progress.failedPosts) / progress.totalPosts) * 100}%`
                      }}
                    />
                  </div>
                </div>

                {/* Status Counts */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="text-center">
                    <div className="text-2xl font-bold text-green-600">{progress.completedPosts}</div>
                    <div className="text-sm text-gray-600">Completed</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-blue-600">{progress.runningPosts}</div>
                    <div className="text-sm text-gray-600">Running</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-gray-600">{progress.pendingPosts}</div>
                    <div className="text-sm text-gray-600">Pending</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-red-600">{progress.failedPosts}</div>
                    <div className="text-sm text-gray-600">Failed</div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Individual Post Status */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-gray-900">Individual Post Status</h3>

              {/* Retry Button - only show if there are retriable failed posts */}
              {progress?.postsStatus.some(
                post => post.status === 'failed' &&
                        post.errorType === 'retriable' &&
                        (post.retryCount || 0) < 3
              ) && (
                <button
                  onClick={retryFailedPosts}
                  disabled={uploading}
                  className="flex items-center gap-2 px-4 py-2 bg-orange-600 hover:bg-orange-700 disabled:bg-gray-400 text-white rounded-lg transition-colors text-sm font-medium"
                  title="Retry failed posts with temporary errors"
                >
                  <RefreshCw className={`w-4 h-4 ${uploading ? 'animate-spin' : ''}`} />
                  Retry Failed Posts
                </button>
              )}
            </div>

            <div className="max-h-96 overflow-y-auto">
              {progress?.postsStatus && progress.postsStatus.length > 0 ? (
                progress.postsStatus.map((post) => (
                <div
                  key={post.jobId}
                  className={`p-4 border-b border-gray-100 last:border-b-0 ${getStatusColor(post.status)}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      {getStatusIcon(post.status)}
                      <div>
                        <div className="font-medium truncate max-w-md">
                          {post.topic}
                        </div>
                        {post.progressMessage && (
                          <div className="text-sm opacity-75">
                            {post.progressMessage}
                          </div>
                        )}
                        {post.errorMessage && (
                          <div className="text-sm text-red-600 mt-1">
                            Error: {post.errorMessage}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium capitalize">
                        {post.status}
                        {post.retryCount && post.retryCount > 0 && (
                          <span className="ml-1 text-xs text-gray-500">
                            (Retry {post.retryCount}/3)
                          </span>
                        )}
                      </span>

                      {/* Show error type indicator for failed posts */}
                      {post.status === 'failed' && post.errorType === 'permanent' && (
                        <span
                          className="text-xs bg-red-100 text-red-700 px-2 py-1 rounded"
                          title="This error cannot be resolved by retrying. Please check the configuration."
                        >
                          Permanent
                        </span>
                      )}

                      {post.status === 'failed' && post.errorType === 'retriable' && (post.retryCount || 0) >= 3 && (
                        <span
                          className="text-xs bg-yellow-100 text-yellow-700 px-2 py-1 rounded"
                          title="Maximum retry attempts reached"
                        >
                          Max Retries
                        </span>
                      )}

                      {post.postId && (
                        <a
                          href={`/posts/${post.postId}`}
                          className="text-blue-600 hover:text-blue-700 text-sm"
                        >
                          View Post
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              ))
              ) : (
                <div className="p-8 text-center text-gray-500">
                  <p>No posts to display yet. Posts will appear here once generation starts.</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Template Selector Modal */}
      {showTemplateSelector && (
        <TemplateSelector
          isOpen={showTemplateSelector}
          onClose={() => setShowTemplateSelector(false)}
          onSelect={handleTemplateSelect}
        />
      )}

      {/* CSV Error Modal */}
      {showErrorModal && errorSummary && (
        <CSVErrorModal
          isOpen={showErrorModal}
          onClose={() => setShowErrorModal(false)}
          errors={csvErrors}
          summary={errorSummary}
          docsUrl={errorDocsUrl}
        />
      )}

      {/* Retry Confirmation Modal */}
      <ConfirmationModal
        isOpen={showRetryConfirm}
        onClose={() => setShowRetryConfirm(false)}
        onConfirm={handleConfirmedRetry}
        title="Retry Failed Posts?"
        message={
          <>
            Retry <strong>{retriableCount}</strong> failed post{retriableCount > 1 ? 's' : ''}?
            <br /><br />
            This will charge <strong>{retriableCount}</strong> credit{retriableCount > 1 ? 's' : ''} from your quota.
            If retry fails due to temporary errors, credits will be automatically refunded.
          </>
        }
        variant="warning"
        confirmLabel="Retry Posts"
        cancelLabel="Cancel"
      />
    </div>
  );
}