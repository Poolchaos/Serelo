import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import { postService, Post } from '../services/postService';

export function PostDetailPage() {
  const { postId } = useParams<{ postId: string }>();
  const [post, setPost] = useState<Post | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const [viewMode, setViewMode] = useState<'rendered' | 'markdown'>('rendered');

  useEffect(() => {
    if (postId) {
      loadPost();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [postId]);

  const loadPost = async () => {
    if (!postId) return;

    try {
      setLoading(true);
      setError('');
      const data = await postService.getPost(postId);
      setPost(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load post');
    } finally {
      setLoading(false);
    }
  };

  const handleCopyContent = () => {
    if (post && post.bodyMd) {
      navigator.clipboard.writeText(post.bodyMd);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleDownloadMarkdown = () => {
    if (post && post.bodyMd) {
      const blob = new Blob([post.bodyMd], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${post.slug || 'post'}.md`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <p className="text-gray-600">Loading post...</p>
      </div>
    );
  }

  if (error || !post) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-center">
          <p className="error-text mb-4">{error || 'Post not found'}</p>
          <Link to="/dashboard" className="btn btn-primary">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Navigation Bar */}
      <nav className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <Link to={`/projects/${post.projectId}`} className="text-blue-600 hover:text-blue-700 mr-4">
                ← Back to Project
              </Link>
              <h1 className="text-xl font-bold text-gray-900">Post Details</h1>
            </div>
            <div className="flex items-center gap-3">
              {/* View Mode Toggle */}
              <div className="flex rounded-lg border border-gray-300 overflow-hidden">
                <button
                  onClick={() => setViewMode('rendered')}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    viewMode === 'rendered'
                      ? 'bg-blue-600 text-white'
                      : 'bg-white text-gray-700 hover:bg-gray-50'
                  }`}
                >
                  Rendered
                </button>
                <button
                  onClick={() => setViewMode('markdown')}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    viewMode === 'markdown'
                      ? 'bg-blue-600 text-white'
                      : 'bg-white text-gray-700 hover:bg-gray-50'
                  }`}
                >
                  Markdown
                </button>
              </div>

              <button
                onClick={handleCopyContent}
                className="btn btn-secondary"
              >
                {copied ? 'Copied!' : 'Copy Markdown'}
              </button>

              <button
                onClick={handleDownloadMarkdown}
                className="btn btn-secondary"
              >
                Download .md
              </button>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-4xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 py-6 sm:px-0 space-y-6">
          {/* Post Title */}
          <div className="card">
            <h1 className="text-3xl font-bold text-gray-900 mb-4">
              {post.title || 'Untitled Post'}
            </h1>

            {/* Metadata */}
            <div className="flex gap-3 mb-4">
              <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
                {post.status}
              </span>
              <span className="px-3 py-1 bg-gray-100 text-gray-700 rounded-full text-sm">
                {new Date(post.createdAt).toLocaleDateString()}
              </span>
              {post.wordCount > 0 && (
                <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm">
                  {post.wordCount} words
                </span>
              )}
            </div>

            {/* Meta Description */}
            {post.metaDescription && (
              <div className="mb-4">
                <h3 className="font-semibold text-gray-700 mb-1">Meta Description:</h3>
                <p className="text-gray-600 italic">{post.metaDescription}</p>
              </div>
            )}

            {/* Keywords */}
            {post.keywords && post.keywords.length > 0 && (
              <div>
                <h3 className="font-semibold text-gray-700 mb-2">Keywords:</h3>
                <div className="flex flex-wrap gap-2">
                  {post.keywords.map((keyword, index) => (
                    <span
                      key={index}
                      className="px-2 py-1 bg-green-100 text-green-700 rounded text-sm"
                    >
                      {keyword}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Post Content */}
          <div className="card">
            <h2 className="text-xl font-bold text-gray-900 mb-4">Content</h2>

            {viewMode === 'rendered' ? (
              <div className="prose max-w-none">
                <ReactMarkdown
                  components={{
                    h1: ({ children }) => <h1 className="text-3xl font-bold mt-6 mb-4 text-gray-900">{children}</h1>,
                    h2: ({ children }) => <h2 className="text-2xl font-bold mt-5 mb-3 text-gray-800">{children}</h2>,
                    h3: ({ children }) => <h3 className="text-xl font-semibold mt-4 mb-2 text-gray-800">{children}</h3>,
                    p: ({ children }) => <p className="mb-4 text-gray-700 leading-relaxed">{children}</p>,
                    ul: ({ children }) => <ul className="list-disc list-inside mb-4 space-y-2 text-gray-700">{children}</ul>,
                    ol: ({ children }) => <ol className="list-decimal list-inside mb-4 space-y-2 text-gray-700">{children}</ol>,
                    li: ({ children }) => <li className="ml-4">{children}</li>,
                    strong: ({ children }) => <strong className="font-semibold text-gray-900">{children}</strong>,
                    em: ({ children }) => <em className="italic text-gray-800">{children}</em>,
                    code: ({ children }) => <code className="bg-gray-100 px-2 py-1 rounded text-sm font-mono text-red-600">{children}</code>,
                    pre: ({ children }) => <pre className="bg-gray-100 p-4 rounded-lg overflow-x-auto mb-4">{children}</pre>,
                    blockquote: ({ children }) => <blockquote className="border-l-4 border-blue-500 pl-4 italic text-gray-600 my-4">{children}</blockquote>,
                    a: ({ href, children }) => <a href={href} className="text-blue-600 hover:text-blue-800 underline" target="_blank" rel="noopener noreferrer">{children}</a>,
                  }}
                >
                  {post.bodyMd || 'No content available'}
                </ReactMarkdown>
              </div>
            ) : (
              <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                <pre className="text-sm text-gray-800 whitespace-pre-wrap font-mono leading-relaxed overflow-x-auto">
                  {post.bodyMd || 'No content available'}
                </pre>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
