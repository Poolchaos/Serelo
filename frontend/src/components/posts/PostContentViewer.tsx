/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * Renders post body content in rendered (ReactMarkdown) or raw markdown mode,
 * with a copy-to-clipboard button.
 */

import { RefObject, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Copy, Check, ChevronDown, FileText, Code2, Type } from 'lucide-react';
import { BrokenLinkIndicator } from './BrokenLinkIndicator';
import { PostLinkHealth, LinkValidationResult } from '../../services/linkService';

interface PostContentViewerProps {
  bodyMd: string;
  viewMode: 'rendered' | 'markdown';
  onViewModeChange: (mode: 'rendered' | 'markdown') => void;
  copied: boolean;
  onCopyMarkdown: () => void;
  onCopyPlainText: () => void;
  onCopyHTML: () => void;
  contentRef: RefObject<HTMLDivElement>;
  linkHealth: PostLinkHealth | null;
}

export function PostContentViewer({
  bodyMd,
  viewMode,
  onViewModeChange,
  copied,
  onCopyMarkdown,
  onCopyPlainText,
  onCopyHTML,
  contentRef,
  linkHealth,
}: PostContentViewerProps) {
  const [copyMenuOpen, setCopyMenuOpen] = useState(false);

  const handleCopy = (fn: () => void) => {
    fn();
    setCopyMenuOpen(false);
  };

  return (
    <div
      ref={contentRef}
      data-testid="post-content"
      className="bg-white dark:bg-neutral-800 shadow-sm rounded-lg border border-neutral-200 dark:border-neutral-700 p-8 md:p-12 relative"
    >
      {/* Toolbar: view mode toggle (left) + copy dropdown (right) */}
      <div className="absolute top-4 right-4 flex items-center gap-2">
        {/* View mode toggle */}
        <div className="flex rounded-lg border border-neutral-300 dark:border-neutral-600 overflow-hidden shadow-sm">
          <button
            onClick={() => onViewModeChange('rendered')}
            className={`px-3 py-1.5 text-sm font-medium transition-colors ${
              viewMode === 'rendered'
                ? 'bg-primary-600 text-white dark:bg-primary-500'
                : 'bg-white dark:bg-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-50 dark:hover:bg-neutral-600'
            }`}
          >
            Rendered
          </button>
          <button
            onClick={() => onViewModeChange('markdown')}
            className={`px-3 py-1.5 text-sm font-medium transition-colors border-l border-neutral-300 dark:border-neutral-600 ${
              viewMode === 'markdown'
                ? 'bg-primary-600 text-white dark:bg-primary-500'
                : 'bg-white dark:bg-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-50 dark:hover:bg-neutral-600'
            }`}
          >
            Markdown
          </button>
        </div>

        {/* Copy dropdown */}
        <div className="relative">
          <button
            onClick={() => setCopyMenuOpen(!copyMenuOpen)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-700 dark:text-neutral-200 hover:bg-neutral-50 dark:hover:bg-neutral-600 transition-colors shadow-sm"
          >
            {copied ? (
              <>
                <Check className="w-4 h-4 text-green-600 dark:text-green-400" />
                <span className="text-green-600 dark:text-green-400">Copied!</span>
              </>
            ) : (
              <>
                <Copy className="w-4 h-4" />
                <span>Copy</span>
                <ChevronDown className="w-3 h-3" />
              </>
            )}
          </button>

          {copyMenuOpen && (
            <>
              <div className="fixed inset-0 z-10" onClick={() => setCopyMenuOpen(false)} />
              <div className="absolute right-0 mt-1 w-48 bg-white dark:bg-neutral-800 rounded-lg shadow-lg border border-neutral-200 dark:border-neutral-700 z-20 py-1">
                <button
                  onClick={() => handleCopy(onCopyMarkdown)}
                  className="w-full text-left px-3 py-2 text-sm hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-2"
                >
                  <FileText className="w-4 h-4 text-neutral-500" />
                  <div>
                    <div className="font-medium text-neutral-900 dark:text-white">Markdown</div>
                    <div className="text-xs text-neutral-500">Raw markdown source</div>
                  </div>
                </button>
                <button
                  onClick={() => handleCopy(onCopyPlainText)}
                  className="w-full text-left px-3 py-2 text-sm hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-2"
                >
                  <Type className="w-4 h-4 text-neutral-500" />
                  <div>
                    <div className="font-medium text-neutral-900 dark:text-white">Plain Text</div>
                    <div className="text-xs text-neutral-500">No formatting</div>
                  </div>
                </button>
                <button
                  onClick={() => handleCopy(onCopyHTML)}
                  className="w-full text-left px-3 py-2 text-sm hover:bg-neutral-100 dark:hover:bg-neutral-700 flex items-center gap-2"
                >
                  <Code2 className="w-4 h-4 text-neutral-500" />
                  <div>
                    <div className="font-medium text-neutral-900 dark:text-white">HTML</div>
                    <div className="text-xs text-neutral-500">For rich editors</div>
                  </div>
                </button>
              </div>
            </>
          )}
        </div>
      </div>

      {viewMode === 'rendered' ? (
        <div className="prose prose-slate dark:prose-invert max-w-none">
          <ReactMarkdown
            components={{
              h1: ({ children }) => (
                <h1 className="text-3xl font-bold mt-8 mb-4 text-neutral-900 dark:text-white border-b border-neutral-200 dark:border-neutral-700 pb-2">
                  {children}
                </h1>
              ),
              h2: ({ children }) => (
                <h2 className="text-2xl font-bold mt-8 mb-4 text-neutral-900 dark:text-white">
                  {children}
                </h2>
              ),
              h3: ({ children }) => (
                <h3 className="text-xl font-semibold mt-6 mb-3 text-neutral-800 dark:text-neutral-200">
                  {children}
                </h3>
              ),
              h4: ({ children }) => (
                <h4 className="text-lg font-semibold mt-4 mb-2 text-neutral-800 dark:text-neutral-200">
                  {children}
                </h4>
              ),
              p: ({ children }) => (
                <p className="mb-4 text-neutral-700 dark:text-neutral-300 leading-relaxed text-lg">
                  {children}
                </p>
              ),
              ul: ({ children }) => (
                <ul className="list-disc pl-6 mb-6 space-y-2 text-neutral-700 dark:text-neutral-300 text-lg">
                  {children}
                </ul>
              ),
              ol: ({ children }) => (
                <ol className="list-decimal pl-6 mb-6 space-y-2 text-neutral-700 dark:text-neutral-300 text-lg">
                  {children}
                </ol>
              ),
              li: ({ children }) => <li className="leading-relaxed">{children}</li>,
              strong: ({ children }) => (
                <strong className="font-semibold text-neutral-900 dark:text-white">{children}</strong>
              ),
              em: ({ children }) => (
                <em className="italic text-neutral-800 dark:text-neutral-200">{children}</em>
              ),
              code: ({ children, className }) => {
                if (!className) {
                  return (
                    <code className="bg-primary-50 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 px-2 py-0.5 rounded text-base font-mono">
                      {children}
                    </code>
                  );
                }
                return <code className={className}>{children}</code>;
              },
              pre: ({ children }) => (
                <pre className="bg-neutral-50 dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 p-4 rounded-lg my-6 overflow-x-auto">
                  <code className="text-sm text-neutral-800 dark:text-neutral-200 font-mono block">
                    {children}
                  </code>
                </pre>
              ),
              blockquote: ({ children }) => (
                <blockquote className="border-l-4 border-primary-500 dark:border-primary-400 bg-primary-50 dark:bg-primary-900/20 pl-4 pr-4 py-3 my-6 italic text-neutral-700 dark:text-neutral-300">
                  {children}
                </blockquote>
              ),
              a: ({ href, children }) => {
                const brokenLink = linkHealth?.validationResults?.find(
                  (r: LinkValidationResult) => r.url === href && !r.valid
                );
                const isBroken = !!brokenLink;

                return (
                  <span className="inline">
                    <a
                      href={href}
                      className={`font-medium underline ${
                        isBroken
                          ? 'text-red-600 dark:text-red-400 decoration-wavy decoration-red-500'
                          : 'text-primary-600 dark:text-primary-400 hover:text-primary-800 dark:hover:text-primary-300'
                      }`}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-invalid={isBroken || undefined}
                      aria-describedby={
                        isBroken ? `link-error-${href?.replace(/[^a-zA-Z0-9]/g, '-')}` : undefined
                      }
                    >
                      {children}
                    </a>
                    {isBroken && (
                      <BrokenLinkIndicator
                        url={href || ''}
                        error={brokenLink?.errorMessage}
                        statusCode={brokenLink?.statusCode}
                        id={`link-error-${href?.replace(/[^a-zA-Z0-9]/g, '-')}`}
                      />
                    )}
                  </span>
                );
              },
              hr: () => <hr className="my-8 border-t border-neutral-300 dark:border-neutral-700" />,
            }}
          >
            {bodyMd || 'No content available'}
          </ReactMarkdown>
        </div>
      ) : (
        <div className="bg-neutral-50 dark:bg-neutral-900 p-6 rounded-lg border border-neutral-200 dark:border-neutral-700">
          <pre className="text-sm text-neutral-800 dark:text-neutral-200 whitespace-pre-wrap font-mono leading-relaxed">
            {bodyMd || 'No content available'}
          </pre>
        </div>
      )}
    </div>
  );
}
