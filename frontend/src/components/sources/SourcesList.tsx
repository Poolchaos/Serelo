/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * SourcesList Component
 *
 * Enhanced sources management with:
 * - Drag & drop upload
 * - File type icons
 * - Parsing status badges
 * - Download functionality
 * - Delete confirmation
 * - Selection for generation
 */

import { useState } from 'react';
import {
  Upload,
  FileText,
  File,
  Trash2,
  Download,
  Check,
  Loader2,
  AlertCircle,
  CheckCircle
} from 'lucide-react';
import toast from 'react-hot-toast';
import { Source, sourceService } from '../../services/sourceService';

interface SourcesListProps {
  projectId: string;
  sources: Source[];
  selectedSources: string[];
  onSourcesChange: (sources: Source[]) => void;
  onSelectionChange: (selectedIds: string[]) => void;
  uploading: boolean;
  setUploading: (uploading: boolean) => void;
}

export function SourcesList({
  projectId,
  sources,
  selectedSources,
  onSourcesChange,
  onSelectionChange,
  uploading,
  setUploading,
}: SourcesListProps) {
  const [dragActive, setDragActive] = useState(false);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;

    const file = files[0];
    const maxSize = 10 * 1024 * 1024; // 10MB

    if (file.size > maxSize) {
      toast.error('File size must be less than 10MB');
      return;
    }

    // Validate file type
    const allowedExtensions = ['.pdf', '.docx', '.md', '.csv', '.txt', '.doc'];
    const fileExtension = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();

    if (!allowedExtensions.includes(fileExtension)) {
      toast.error('File type not supported. Please upload PDF, DOCX, MD, CSV, or TXT files.');
      return;
    }

    try {
      setUploading(true);
      const newSource = await sourceService.uploadSource(projectId, file);
      onSourcesChange([...sources, newSource]);
      toast.success(`Uploaded ${file.name} - parsing in progress...`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to upload file');
    } finally {
      setUploading(false);
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files);
    }
  };

  const handleDelete = async (sourceId: string) => {
    try {
      await sourceService.deleteSource(sourceId);
      onSourcesChange(sources.filter(s => s.id !== sourceId));
      onSelectionChange(selectedSources.filter(id => id !== sourceId));
      toast.success('Source deleted');
      setDeleteConfirmId(null);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to delete source');
    }
  };

  const handleDownload = async (source: Source) => {
    setDownloadingId(source.id);
    try {
      // Get presigned URL from API
      const { downloadUrl } = await sourceService.downloadSource(source.id);

      // Open presigned URL directly - browser will handle download
      // Using window.open ensures the download dialog appears
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = source.filename;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      toast.success('Download started');
    } catch (err) {
      console.error('Download error:', err);
      toast.error(err instanceof Error ? err.message : 'Failed to download file');
    } finally {
      setDownloadingId(null);
    }
  };

  const toggleSelection = (sourceId: string) => {
    const newSelection = selectedSources.includes(sourceId)
      ? selectedSources.filter(id => id !== sourceId)
      : [...selectedSources, sourceId];
    onSelectionChange(newSelection);
  };

  const getFileIcon = (filename: string, contentType: string) => {
    const ext = filename.substring(filename.lastIndexOf('.')).toLowerCase();

    if (['.pdf'].includes(ext) || contentType.includes('pdf')) {
      return <FileText className="w-5 h-5 text-red-600" />;
    }
    if (['.docx', '.doc'].includes(ext) || contentType.includes('word')) {
      return <FileText className="w-5 h-5 text-blue-600" />;
    }
    if (['.md', '.markdown'].includes(ext) || contentType.includes('markdown')) {
      return <FileText className="w-5 h-5 text-gray-700" />;
    }
    if (['.csv'].includes(ext) || contentType.includes('csv')) {
      return <FileText className="w-5 h-5 text-green-600" />;
    }
    if (['.txt'].includes(ext) || contentType.includes('text')) {
      return <FileText className="w-5 h-5 text-gray-500" />;
    }

    return <File className="w-5 h-5 text-gray-500" />;
  };

  const getStatusBadge = (parseStatus?: Source['parseStatus']) => {
    switch (parseStatus) {
      case 'pending':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-yellow-700 bg-yellow-100 rounded-md">
            <Loader2 className="w-3 h-3 animate-spin" />
            Pending
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-blue-700 bg-blue-100 rounded-md">
            <Loader2 className="w-3 h-3 animate-spin" />
            Parsing...
          </span>
        );
      case 'completed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-green-700 bg-green-100 rounded-md">
            <CheckCircle className="w-3 h-3" />
            Parsed
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-red-700 bg-red-100 rounded-md">
            <AlertCircle className="w-3 h-3" />
            Failed
          </span>
        );
      default:
        return null;
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <div className="card">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h2 className="text-lg font-bold text-gray-900">Source Files</h2>
          <p className="text-sm text-gray-600 mt-1">
            Upload documents to ground your posts with factual content
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Supported: PDF, DOCX, MD, CSV, TXT (max 10MB)
          </p>
        </div>
      </div>

      {/* Upload Area */}
      <div
        className={`mb-6 border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
          dragActive
            ? 'border-blue-500 bg-blue-50'
            : 'border-gray-300 bg-gray-50 hover:bg-gray-100'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <Upload className={`w-12 h-12 mx-auto mb-3 ${dragActive ? 'text-blue-600' : 'text-gray-400'}`} />
        <p className="text-sm font-medium text-gray-900 mb-1">
          {dragActive ? 'Drop file here' : 'Drag & drop file or click to upload'}
        </p>
        <p className="text-xs text-gray-500 mb-4">
          PDF, DOCX, MD, CSV, TXT up to 10MB
        </p>
        <label className="btn btn-secondary cursor-pointer inline-flex items-center gap-2">
          {uploading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Uploading...
            </>
          ) : (
            <>
              <Upload className="w-4 h-4" />
              Choose File
            </>
          )}
          <input
            type="file"
            className="hidden"
            accept=".pdf,.docx,.doc,.md,.markdown,.csv,.txt"
            onChange={(e) => handleFileUpload(e.target.files)}
            disabled={uploading}
          />
        </label>
      </div>

      {/* Sources List */}
      {sources.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <FileText className="w-16 h-16 mx-auto mb-3 text-gray-400" />
          <p className="font-medium">No sources yet</p>
          <p className="text-sm mt-1">Upload your first document to get started</p>
        </div>
      ) : (
        <>
          <div className="space-y-3">
            {sources.map((source) => (
              <div
                key={source.id}
                className={`relative p-4 rounded-lg border-2 transition-all ${
                  selectedSources.includes(source.id)
                    ? 'border-blue-500 bg-blue-50'
                    : 'border-gray-200 bg-white hover:border-gray-300'
                }`}
              >
                {/* Delete Confirmation Overlay */}
                {deleteConfirmId === source.id && (
                  <div className="absolute inset-0 bg-white bg-opacity-95 rounded-lg flex items-center justify-center z-10 p-4">
                    <div className="text-center">
                      <p className="text-sm font-medium text-gray-900 mb-3">
                        Delete "{source.filename}"?
                      </p>
                      <div className="flex gap-2 justify-center">
                        <button
                          onClick={() => handleDelete(source.id)}
                          className="px-3 py-1.5 text-sm bg-red-600 text-white rounded-md hover:bg-red-700"
                        >
                          Delete
                        </button>
                        <button
                          onClick={() => setDeleteConfirmId(null)}
                          className="px-3 py-1.5 text-sm bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                <div className="flex items-start gap-4">
                  {/* Selection Checkbox */}
                  <input
                    type="checkbox"
                    checked={selectedSources.includes(source.id)}
                    onChange={() => toggleSelection(source.id)}
                    className="mt-1 w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    title="Select to use this source in generation"
                  />

                  {/* File Icon */}
                  <div className="mt-0.5">
                    {getFileIcon(source.filename, source.contentType)}
                  </div>

                  {/* File Info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-gray-900 truncate" title={source.filename}>
                          {source.filename}
                        </p>
                        <div className="flex items-center gap-3 mt-1 text-xs text-gray-500">
                          <span>{formatFileSize(source.fileSize)}</span>
                          {source.wordCount && (
                            <>
                              <span>•</span>
                              <span>{source.wordCount.toLocaleString()} words</span>
                            </>
                          )}
                          {source.uploadedAt && (
                            <>
                              <span>•</span>
                              <span>{new Date(source.uploadedAt).toLocaleDateString()}</span>
                            </>
                          )}
                        </div>
                      </div>

                      {/* Status Badge */}
                      <div className="flex-shrink-0">
                        {getStatusBadge(source.parseStatus)}
                      </div>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-1 flex-shrink-0">
                    <button
                      onClick={() => handleDownload(source)}
                      disabled={downloadingId === source.id}
                      className="p-2 text-gray-600 hover:text-blue-600 hover:bg-blue-50 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                      title="Download file"
                    >
                      {downloadingId === source.id ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <Download className="w-4 h-4" />
                      )}
                    </button>
                    <button
                      onClick={() => setDeleteConfirmId(source.id)}
                      className="p-2 text-gray-600 hover:text-red-600 hover:bg-red-50 rounded-md transition-colors"
                      title="Delete file"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Selection Summary */}
          {selectedSources.length > 0 && (
            <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
              <p className="text-sm text-blue-800 font-medium flex items-center gap-2">
                <Check className="w-4 h-4" />
                {selectedSources.length} source{selectedSources.length !== 1 ? 's' : ''} selected for post generation
              </p>
              <p className="text-xs text-blue-700 mt-1">
                Selected sources will be used to ground the generated content
              </p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
