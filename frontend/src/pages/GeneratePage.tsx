/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Content Generation Page
 * Main page for creating new content with AI
 */
import { useState } from 'react';
import { useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { UsageGate } from '../components/common/UsageGate';
import { TemplateSelector } from '../components/templates/TemplateSelector';
import type { Template, VariableValues } from '../types/template';

export function GeneratePage() {
  const [prompt, setPrompt] = useState('');
  const [tone, setTone] = useState('professional');
  const [contentType, setContentType] = useState('blog-post');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedContent, setGeneratedContent] = useState('');

  // Template state
  const [showTemplateSelector, setShowTemplateSelector] = useState(false);
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null);
  const [templateVariables, setTemplateVariables] = useState<VariableValues>({});

  useEffect(() => {
    document.title = 'Generate Content - Serelo';
  }, []);

  const handleTemplateSelect = (template: Template, variables: VariableValues) => {
    setSelectedTemplate(template);
    setTemplateVariables(variables);

    // Apply template variables to create the prompt
    let filledPrompt = template.structure.promptTemplate;
    Object.entries(variables).forEach(([key, value]) => {
      filledPrompt = filledPrompt.replace(new RegExp(`{{${key}}}`, 'g'), String(value));
    });

    setPrompt(filledPrompt);

    // Set tone and content type from template if available
    if (template.structure.tone) {
      setTone(template.structure.tone);
    }
  };

  const handleClearTemplate = () => {
    setSelectedTemplate(null);
    setTemplateVariables({});
    setPrompt('');
  };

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
              {/* Template Section */}
              <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <h3 className="text-sm font-semibold text-gray-900">Content Template</h3>
                  </div>
                  {selectedTemplate && (
                    <button
                      onClick={handleClearTemplate}
                      className="text-xs text-red-600 hover:text-red-700 font-medium"
                    >
                      Clear Template
                    </button>
                  )}
                </div>

                {selectedTemplate ? (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                        {selectedTemplate.name}
                      </span>
                      <span className="text-xs text-gray-500">
                        {selectedTemplate.structure.variables.length} variables configured
                      </span>
                    </div>
                    <p className="text-xs text-gray-600">{selectedTemplate.description}</p>
                  </div>
                ) : (
                  <div>
                    <p className="text-sm text-gray-600 mb-3">
                      Start with a pre-built template to speed up your content creation
                    </p>
                    <button
                      onClick={() => setShowTemplateSelector(true)}
                      className="inline-flex items-center px-4 py-2 text-sm font-medium text-blue-600 bg-white border border-blue-300 rounded-md hover:bg-blue-50 transition-colors"
                    >
                      <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                      </svg>
                      Browse Templates
                    </button>
                  </div>
                )}
              </div>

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
              <li>• Use templates for consistent, structured content</li>
              <li>• Be specific about your topic and target audience</li>
              <li>• Include key points or requirements you want covered</li>
              <li>• Mention the desired length (snippet, feature, deep-dive, or pillar)</li>
              <li>• Specify any keywords or phrases to include</li>
              <li>• Consider your brand voice and style preferences</li>
            </ul>
          </div>
        </div>

        {/* Template Selector Modal */}
        <TemplateSelector
          isOpen={showTemplateSelector}
          onClose={() => setShowTemplateSelector(false)}
          onSelect={handleTemplateSelect}
        />
      </UsageGate>
    </Layout>
  );
}