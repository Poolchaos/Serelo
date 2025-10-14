/**
 * Content Generation Page
 * Main page for creating new content with AI
 */
import { useState } from 'react';
import { useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { UsageGate } from '../components/common/UsageGate';

export function GeneratePage() {
  const [prompt, setPrompt] = useState('');
  const [tone, setTone] = useState('professional');
  const [contentType, setContentType] = useState('blog-post');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedContent, setGeneratedContent] = useState('');

  useEffect(() => {
    document.title = 'Generate Content - Serelo';
  }, []);

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      alert('Please enter a prompt for content generation');
      return;
    }

    setIsGenerating(true);
    try {
      const response = await fetch('/api/v1/generation/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify({
          prompt,
          tone,
          content_type: contentType,
        }),
      });

      if (response.ok) {
        const data = await response.json();
        setGeneratedContent(data.content);
      } else {
        throw new Error('Failed to generate content');
      }
    } catch (error) {
      console.error('Error generating content:', error);
      alert('Failed to generate content. Please try again.');
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <Layout>
      <UsageGate>
        <div className="max-w-4xl mx-auto space-y-8">
          {/* Header */}
          <div className="text-center">
            <h1 className="text-3xl font-bold text-gray-900">Generate Content</h1>
            <p className="text-gray-600 mt-2">
              Create engaging content with AI-powered generation
            </p>
          </div>

          {/* Generation Form */}
          <div className="bg-white rounded-lg border border-gray-200 shadow-sm p-6">
            <div className="space-y-6">
              {/* Content Type */}
              <div>
                <label htmlFor="content-type" className="block text-sm font-medium text-gray-700 mb-2">
                  Content Type
                </label>
                <select
                  id="content-type"
                  value={contentType}
                  onChange={(e) => setContentType(e.target.value)}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value="blog-post">Blog Post</option>
                  <option value="social-media">Social Media Post</option>
                  <option value="product-description">Product Description</option>
                  <option value="email">Email Content</option>
                  <option value="article">Article</option>
                  <option value="news">News Post</option>
                </select>
              </div>

              {/* Tone */}
              <div>
                <label htmlFor="tone" className="block text-sm font-medium text-gray-700 mb-2">
                  Tone
                </label>
                <select
                  id="tone"
                  value={tone}
                  onChange={(e) => setTone(e.target.value)}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value="professional">Professional</option>
                  <option value="casual">Casual</option>
                  <option value="friendly">Friendly</option>
                  <option value="formal">Formal</option>
                  <option value="creative">Creative</option>
                  <option value="humorous">Humorous</option>
                </select>
              </div>

              {/* Prompt */}
              <div>
                <label htmlFor="prompt" className="block text-sm font-medium text-gray-700 mb-2">
                  Content Prompt
                </label>
                <textarea
                  id="prompt"
                  rows={4}
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Describe what you want to create... (e.g., 'Write a blog post about sustainable living tips for beginners')"
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                />
                <p className="mt-1 text-sm text-gray-500">
                  Be specific about your topic, target audience, and key points you want to cover.
                </p>
              </div>

              {/* Generate Button */}
              <div>
                <button
                  onClick={handleGenerate}
                  disabled={isGenerating || !prompt.trim()}
                  className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-medium py-3 px-4 rounded-md transition-colors"
                >
                  {isGenerating ? (
                    <div className="flex items-center justify-center">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      Generating...
                    </div>
                  ) : (
                    'Generate Content'
                  )}
                </button>
              </div>
            </div>
          </div>

          {/* Generated Content */}
          {generatedContent && (
            <div className="bg-white rounded-lg border border-gray-200 shadow-sm p-6">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold text-gray-900">Generated Content</h2>
                <div className="flex space-x-2">
                  <button
                    onClick={() => navigator.clipboard.writeText(generatedContent)}
                    className="text-sm bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-1 rounded-md transition-colors"
                  >
                    Copy
                  </button>
                  <button
                    onClick={() => setGeneratedContent('')}
                    className="text-sm bg-red-100 hover:bg-red-200 text-red-700 px-3 py-1 rounded-md transition-colors"
                  >
                    Clear
                  </button>
                </div>
              </div>
              <div className="prose max-w-none">
                <div className="whitespace-pre-wrap text-gray-800 leading-relaxed">
                  {generatedContent}
                </div>
              </div>
            </div>
          )}

          {/* Tips */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-blue-900 mb-4">Generation Tips</h3>
            <ul className="space-y-2 text-sm text-blue-800">
              <li>• Be specific about your topic and target audience</li>
              <li>• Include key points or requirements you want covered</li>
              <li>• Mention the desired length (snippet, feature, deep-dive, or pillar)</li>
              <li>• Specify any keywords or phrases to include</li>
              <li>• Consider your brand voice and style preferences</li>
            </ul>
          </div>
        </div>
      </UsageGate>
    </Layout>
  );
}