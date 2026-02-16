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

  return (
    <aside className="hidden lg:block w-56 flex-shrink-0">
      <div className="sticky top-24 space-y-3">
        {/* Actions */}
        <div className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 p-3 space-y-2">
          <h3 className="text-xs font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide mb-2">
            Actions
          </h3>

          <button
            onClick={onPublish}
            className="w-full btn btn-primary flex items-center gap-2 text-sm px-3 py-2 justify-center"
            title="Publish to social media"
          >
            <Send className="w-4 h-4" />
            Publish
          </button>

          <button
            onClick={onWordPress}
            className="w-full btn btn-secondary flex items-center gap-2 text-sm px-3 py-2 justify-center"
            title="Publish to WordPress"
            data-testid="wordpress-publish-button"
          >
            <Globe className="w-4 h-4" />
            WordPress
          </button>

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
