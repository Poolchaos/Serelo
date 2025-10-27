/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useState, useCallback, useRef } from 'react';
import { Upload, Download, FileText, CheckCircle, Clock, XCircle, Loader2, Lock } from 'lucide-react';
import toast from 'react-hot-toast';
import { getVoiceOptions, VoicePreset } from '../config/voices';
import { useUserPlan } from '../hooks/useUserPlan';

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
}

interface BulkJobProgress {
  bulkJobId: string;
  totalPosts: number;
  completedPosts: number;
  failedPosts: number;
  runningPosts: number;
  pendingPosts: number;
  postsStatus: BulkPostStatus[];
  overallStatus: 'pending' | 'running' | 'completed' | 'failed';
}

interface BulkGenerationComponentProps {
  projectId: string;
  onJobCreated?: (jobResponse: BulkJobResponse) => void;
}

export function BulkGenerationComponent({ projectId, onJobCreated }: BulkGenerationComponentProps) {
  const [isDragOver, setIsDragOver] = useState(false);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [currentJob, setCurrentJob] = useState<BulkJobResponse | null>(null);
  const [progress, setProgress] = useState<BulkJobProgress | null>(null);
  const [sseSource, setSseSource] = useState<EventSource | null>(null);

  // User plan for voice gating
  const { subscription } = useUserPlan();

  // Form defaults
  const [defaultVoice, setDefaultVoice] = useState<string>(VoicePreset.PROFESSIONAL);
  const [defaultTargetLength, setDefaultTargetLength] = useState<'snippet' | 'feature' | 'deep-dive' | 'pillar'>('feature');

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Handle file selection
  const handleFileSelect = useCallback((file: File) => {
    if (!file.name.endsWith('.csv')) {
      toast.error('Please select a CSV file');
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
      const response = await fetch('/api/v1/posts/bulk-template');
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

      toast.success('Template downloaded successfully');
    } catch (error) {
      console.error('Error downloading template:', error);
      toast.error('Failed to download template');
    }
  };

  // Start bulk generation
  const startBulkGeneration = async () => {
    if (!csvFile) {
      toast.error('Please select a CSV file');
      return;
    }

    setUploading(true);

    try {
      const formData = new FormData();
      formData.append('csv_file', csvFile);
      formData.append('default_voice', defaultVoice);
      formData.append('default_target_length', defaultTargetLength);

      const response = await fetch(`/api/v1/posts/projects/${projectId}/generate-bulk`, {
        method: 'POST',
        body: formData,
        credentials: 'include', // Include cookies for auth
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail?.message || errorData.detail || 'Failed to start bulk generation');
      }

      const jobResponse: BulkJobResponse = await response.json();
      setCurrentJob(jobResponse);
      onJobCreated?.(jobResponse);

      // Start SSE for progress tracking
      startProgressTracking(jobResponse.bulkJobId);

      toast.success(`Bulk generation started for ${jobResponse.totalPosts} posts`);

    } catch (error) {
      console.error('Error starting bulk generation:', error);
      toast.error(error instanceof Error ? error.message : 'Failed to start bulk generation');
    } finally {
      setUploading(false);
    }
  };

  // Start progress tracking with SSE
  const startProgressTracking = (bulkJobId: string) => {
    // Close existing SSE connection
    if (sseSource) {
      sseSource.close();
    }

    const eventSource = new EventSource(`/api/v1/posts/bulk-jobs/${bulkJobId}/progress/stream`, {
      withCredentials: true,
    });

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        if (data.type === 'progress') {
          setProgress(data);

          // Check if job is completed
          if (data.overallStatus === 'completed') {
            toast.success('Bulk generation completed!');
            eventSource.close();
            setSseSource(null);
          }
        } else if (data.type === 'error') {
          toast.error(`Progress tracking error: ${data.message}`);
          eventSource.close();
          setSseSource(null);
        }
      } catch (error) {
        console.error('Error parsing SSE data:', error);
      }
    };

    eventSource.onerror = (error) => {
      console.error('SSE connection error:', error);
      toast.error('Lost connection to progress updates');
      eventSource.close();
      setSseSource(null);
    };

    setSseSource(eventSource);
  };

  // Stop progress tracking
  const stopProgressTracking = () => {
    if (sseSource) {
      sseSource.close();
      setSseSource(null);
    }
  };

  // Reset component state
  const reset = () => {
    setCsvFile(null);
    setCurrentJob(null);
    setProgress(null);
    stopProgressTracking();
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
          <button
            onClick={downloadTemplate}
            className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
          >
            <Download className="w-4 h-4" />
            Download Template
          </button>
        </div>
      </div>

      {!currentJob ? (
        <>
          {/* Upload Section */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Upload CSV File</h3>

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
                accept=".csv"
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
                    Drag and drop your CSV file here
                  </p>
                  <p className="text-sm text-gray-500">or</p>
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                  >
                    Choose File
                  </button>
                  <p className="text-xs text-gray-400 mt-2">
                    Maximum file size: 5MB • Supported format: CSV
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Settings Section */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Default Settings</h3>
            <p className="text-sm text-gray-600 mb-4">
              These settings will be used for posts that don't specify their own values in the CSV.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Default Voice
                </label>
                <select
                  value={defaultVoice}
                  onChange={(e) => {
                    const selectedVoice = e.target.value;
                    const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                    const voiceOptions = getVoiceOptions(userPlan);
                    const option = voiceOptions.find(v => v.value === selectedVoice);

                    if (option?.locked) {
                      toast.error(`${option.label} voice requires ${option.planRequired} plan or higher. Upgrade to unlock.`);
                      return;
                    }

                    setDefaultVoice(selectedVoice);
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                >
                  {(() => {
                    const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                    return getVoiceOptions(userPlan).map((option) => (
                      <option
                        key={option.value}
                        value={option.value}
                        disabled={option.locked}
                      >
                        {option.locked && '[Locked] '}
                        {option.icon} {option.label}
                      </option>
                    ));
                  })()}
                </select>
                {(() => {
                  const userPlan = (subscription?.plan_type?.toUpperCase() || 'FREE') as 'FREE' | 'STARTER' | 'PRO';
                  const hasLockedVoices = getVoiceOptions(userPlan).some(v => v.locked);
                  return hasLockedVoices && (
                    <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                      <Lock className="w-3 h-3" />
                      Some voices require Starter plan. <a href="/settings/billing" className="text-blue-600 hover:underline">Upgrade</a>
                    </p>
                  );
                })()}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Default Target Length
                </label>
                <select
                  value={defaultTargetLength}
                  onChange={(e) => setDefaultTargetLength(e.target.value as 'snippet' | 'feature' | 'deep-dive' | 'pillar')}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value="snippet">Snippet (300-500 words) - Quick insight</option>
                  <option value="feature">Feature (800-1200 words) - Standard article</option>
                  <option value="deep-dive">Deep Dive (1500-2000 words) - Comprehensive guide</option>
                  <option value="pillar">Pillar (2500+ words) - Evergreen content</option>
                </select>
              </div>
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
              <button
                onClick={reset}
                className="text-sm text-gray-600 hover:text-gray-700"
              >
                Start New Batch
              </button>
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
            <div className="p-6 border-b border-gray-200">
              <h3 className="text-lg font-semibold text-gray-900">Individual Post Status</h3>
            </div>

            <div className="max-h-96 overflow-y-auto">
              {progress?.postsStatus.map((post) => (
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
                      </span>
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
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}