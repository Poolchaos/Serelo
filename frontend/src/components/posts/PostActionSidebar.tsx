/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * Right-hand sidebar with post action buttons:
 * view mode toggle, publish, WordPress, regenerate, versions, export dropdown.
 */

import { useState } from 'react';
import {
  Send,
  Globe,
  Share2,
  RefreshCw,
  History,
  Download,
  ChevronDown,
  FileText,
  FileCode,
  Code2,
  FileType,
  FileSpreadsheet,
} from 'lucide-react';
import { Post } from '../../services/postService';

interface PostActionSidebarProps {
  post: Post;
  onPublish: () => void;
  onWordPress: () => void;
  onRegenerate: () => void;
  onVersionHistory: () => void;
  onDownloadMarkdown: () => void;
  onDownloadHTML: () => void;
  onDownloadTXT: () => void;
  onCopyHTML: () => void;
  onDownloadPDF: () => void;
  onDownloadDOCX: () => void;
}

export function PostActionSidebar({
  post,
  onPublish,
  onWordPress,
  onRegenerate,
  onVersionHistory,
  onDownloadMarkdown,
  onDownloadHTML,
  onDownloadTXT,
  onCopyHTML,
  onDownloadPDF,
  onDownloadDOCX,
}: PostActionSidebarProps) {
  const [exportOpen, setExportOpen] = useState(false);
  const [publishOpen, setPublishOpen] = useState(false);

  return (
    <aside className="hidden lg:block w-56 flex-shrink-0">
      <div className="sticky top-24 space-y-3">
        {/* Actions */}
        <div className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 p-3 space-y-2">
          <h3 className="text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-2">
            Actions
          </h3>

          {/* Unified Publish dropdown */}
          <div className="relative">
            <button
              onClick={() => setPublishOpen(!publishOpen)}
              className="w-full btn btn-primary flex items-center gap-2 text-sm px-3 py-2 justify-center"
              title="Publish your post"
            >
              <Send className="w-4 h-4" />
              Publish
              <ChevronDown className={`w-3 h-3 transition-transform ${publishOpen ? 'rotate-180' : ''}`} />
            </button>

            {publishOpen && (
              <>
                {/* Backdrop */}
                <div className="fixed inset-0 z-10" onClick={() => setPublishOpen(false)} />
                <div className="absolute left-0 right-0 mt-1 bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 shadow-lg z-20 overflow-hidden">
                  <button
                    onClick={() => { setPublishOpen(false); onPublish(); }}
                    className="w-full text-left px-3 py-2.5 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-2.5 transition-colors"
                  >
                    <Share2 className="w-4 h-4 text-primary-600" />
                    <div>
                      <div className="text-sm font-medium text-neutral-900 dark:text-white">Social Media</div>
                      <div className="text-xs text-neutral-500 dark:text-neutral-400">LinkedIn, Facebook, etc.</div>
                    </div>
                  </button>
                  <div className="border-t border-neutral-200 dark:border-neutral-700" />
                  <button
                    onClick={() => { setPublishOpen(false); onWordPress(); }}
                    className="w-full text-left px-3 py-2.5 hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-2.5 transition-colors"
                    data-testid="wordpress-publish-button"
                  >
                    <Globe className="w-4 h-4 text-primary-600" />
                    <div>
                      <div className="text-sm font-medium text-neutral-900 dark:text-white">WordPress</div>
                      <div className="text-xs text-neutral-500 dark:text-neutral-400">Blog or website</div>
                    </div>
                  </button>
                </div>
              </>
            )}
          </div>

          {post.generationConfig && (
            <button
              onClick={onRegenerate}
              className="w-full btn btn-secondary flex items-center gap-2 text-sm px-3 py-2 justify-center"
              title="Regenerate with modified settings"
            >
              <RefreshCw className="w-4 h-4" />
              Regenerate
            </button>
          )}

          <button
            data-testid="versions-button"
            onClick={onVersionHistory}
            className="w-full btn btn-secondary flex items-center gap-2 text-sm px-3 py-2 justify-center"
            title="View version history"
            aria-label="View version history"
          >
            <History className="w-4 h-4" />
            Versions
          </button>
        </div>

        {/* Export */}
        <div className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 p-3">
          <button
            onClick={() => setExportOpen(!exportOpen)}
            className="w-full btn btn-primary flex items-center gap-2 text-sm px-3 py-2 justify-center"
          >
            <Download className="w-4 h-4" />
            Export
            <ChevronDown className={`w-3 h-3 transition-transform ${exportOpen ? 'rotate-180' : ''}`} />
          </button>

          {exportOpen && (
            <div className="mt-2 space-y-1">
              <ExportItem icon={FileText} label="Markdown (.md)" sub="GitHub, Dev.to" onClick={onDownloadMarkdown} />
              <ExportItem icon={Globe} label="HTML (.html)" sub="Standalone page" onClick={onDownloadHTML} />
              <ExportItem icon={FileCode} label="Plain Text (.txt)" sub="No formatting" onClick={onDownloadTXT} />
              <div className="border-t border-neutral-200 dark:border-neutral-700 my-1" />
              <ExportItem icon={Code2} label="Copy as HTML" sub="For rich editors" onClick={onCopyHTML} />
              <div className="border-t border-neutral-200 dark:border-neutral-700 my-1" />
              <ExportItem icon={FileType} label="PDF (.pdf)" sub="Portable doc" onClick={onDownloadPDF} />
              <ExportItem icon={FileSpreadsheet} label="Word (.docx)" sub="Microsoft Word" onClick={onDownloadDOCX} />
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}

/* ── tiny helper ── */
function ExportItem({
  icon: Icon,
  label,
  sub,
  onClick,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  sub: string;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className="w-full text-left px-3 py-2 rounded-md hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-2"
    >
      <Icon className="w-4 h-4 text-neutral-500 dark:text-neutral-400 flex-shrink-0" />
      <div className="min-w-0">
        <div className="text-sm font-medium text-neutral-900 dark:text-white truncate">{label}</div>
        <div className="text-xs text-neutral-500 dark:text-neutral-400">{sub}</div>
      </div>
    </button>
  );
}
