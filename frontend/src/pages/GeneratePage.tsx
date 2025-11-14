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
import { Banner } from '../components/common';
import { AlertModal } from '../components/AlertModal';
import { TemplateSelector } from '../components/templates/TemplateSelector';
import type { Template, VariableValues } from '../types/template';
import type { PromptTemplate } from '../types/promptTemplate';
import { promptTemplateService } from '../services/promptTemplateService';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'GeneratePage' });

export function GeneratePage() {
  const [prompt, setPrompt] = useState('');
  const [tone, setTone] = useState('professional');
  const [contentType, setContentType] = useState('blog-post');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedContent, setGeneratedContent] = useState('');
  const [alertMessage, setAlertMessage] = useState<string | null>(null);
  const [alertVariant, setAlertVariant] = useState<'success' | 'error' | 'warning' | 'info'>('error');

  // Template state (content templates)
  const [showTemplateSelector, setShowTemplateSelector] = useState(false);
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null);

  // Prompt template state
  const [promptTemplates, setPromptTemplates] = useState<PromptTemplate[]>([]);
  const [selectedPromptTemplate, setSelectedPromptTemplate] = useState<PromptTemplate | null>(null);
  const [promptTemplateVariables, setPromptTemplateVariables] = useState<Record<string, string | number>>({});
  const [isLoadingTemplates, setIsLoadingTemplates] = useState(true);

  useEffect(() => {
    document.title = 'Generate Content - Serelo';
    loadPromptTemplates();
  }, []);

  const loadPromptTemplates = async () => {
    try {
      const templates = await promptTemplateService.list({});
      setPromptTemplates(templates.templates);
    } catch (error) {
      log.error('Error loading prompt templates', { error });
    } finally {
      setIsLoadingTemplates(false);
    }
  };

  const handlePromptTemplateSelect = (templateId: string) => {
    const template = promptTemplates.find(t => t._id === templateId);
    if (template) {
      setSelectedPromptTemplate(template);
      // Initialize variables with default values
      const initialVariables: Record<string, string | number> = {};
      template.variables.forEach(variable => {
        if (variable.default_value !== undefined) {
          initialVariables[variable.name] = variable.default_value;
        } else {
          initialVariables[variable.name] = variable.type === 'number' ? 0 : '';
        }
      });
      setPromptTemplateVariables(initialVariables);
    } else {
      setSelectedPromptTemplate(null);
      setPromptTemplateVariables({});
    }
  };

  const handlePromptTemplateVariableChange = (name: string, value: string | number) => {
    setPromptTemplateVariables(prev => ({ ...prev, [name]: value }));
  };

  const handleApplyPromptTemplate = async () => {
    if (!selectedPromptTemplate) return;

    try {
      const response = await promptTemplateService.render(selectedPromptTemplate._id, {
        variable_values: promptTemplateVariables as Record<string, string>,
      });
      setPrompt(response.rendered_text);
      log.info('Prompt template applied', { templateId: selectedPromptTemplate._id });
    } catch (error) {
      log.error('Error rendering prompt template', { error });
      setAlertMessage('Failed to apply prompt template. Please try again.');
      setAlertVariant('error');
    }
  };

  const handleClearPromptTemplate = () => {
    setSelectedPromptTemplate(null);
    setPromptTemplateVariables({});
  };

  const handleTemplateSelect = (template: Template, variables: VariableValues) => {
    setSelectedTemplate(template);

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
    setPrompt('');
  };

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      setAlertMessage('Please enter a prompt for content generation');
      setAlertVariant('warning');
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
      log.error('Error generating content', { error });
      setAlertMessage('Failed to generate content. Please try again.');
      setAlertVariant('error');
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
            <h1 className="text-3xl font-bold text-neutral-900 dark:text-white">Generate Content</h1>
            <p className="text-neutral-600 dark:text-neutral-400 mt-2">
              Create engaging content with AI-powered generation
            </p>
          </div>

          {/* Generation Form */}
          <div className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 shadow-sm p-6">
            <div className="space-y-6">
              {/* Template Section */}
              <div className="bg-gradient-to-r from-primary-50 to-info-50 dark:from-primary-900/20 dark:to-info-900/20 border border-primary-200 dark:border-primary-700 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <svg className="w-5 h-5 text-primary-600 dark:text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <h3 className="text-sm font-semibold text-neutral-900 dark:text-white">Content Template</h3>
                  </div>
                  {selectedTemplate && (
                    <button
                      onClick={handleClearTemplate}
                      className="text-xs text-error-600 dark:text-error-400 hover:text-error-700 dark:hover:text-error-300 font-medium"
                    >
                      Clear Template
                    </button>
                  )}
                </div>

                {selectedTemplate ? (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 dark:bg-primary-900/30 text-primary-800 dark:text-primary-300">
                        {selectedTemplate.name}
                      </span>
                      <span className="text-xs text-neutral-500 dark:text-neutral-400">
                        {selectedTemplate.structure.variables.length} variables configured
                      </span>
                    </div>
                    <p className="text-xs text-neutral-600 dark:text-neutral-400">{selectedTemplate.description}</p>
                  </div>
                ) : (
                  <div>
                    <p className="text-sm text-neutral-600 dark:text-neutral-400 mb-3">
                      Start with a pre-built template to speed up your content creation
                    </p>
                    <button
                      onClick={() => setShowTemplateSelector(true)}
                      className="inline-flex items-center px-4 py-2 text-sm font-medium text-primary-600 dark:text-primary-400 bg-white dark:bg-neutral-800 border border-primary-300 dark:border-primary-600 rounded-md hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors"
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
                <label htmlFor="content-type" className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                  Content Type
                </label>
                <select
                  id="content-type"
                  value={contentType}
                  onChange={(e) => setContentType(e.target.value)}
                  className="block w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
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
                <label htmlFor="tone" className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                  Tone
                </label>
                <select
                  id="tone"
                  value={tone}
                  onChange={(e) => setTone(e.target.value)}
                  className="block w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                >
                  <option value="professional">Professional</option>
                  <option value="casual">Casual</option>
                  <option value="friendly">Friendly</option>
                  <option value="formal">Formal</option>
                  <option value="creative">Creative</option>
                  <option value="humorous">Humorous</option>
                </select>
              </div>

              {/* Prompt Template Section */}
              <div className="bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-900/20 dark:to-pink-900/20 border border-purple-200 dark:border-purple-700 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <svg className="w-5 h-5 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                    </svg>
                    <h3 className="text-sm font-semibold text-neutral-900 dark:text-white">Custom Prompt Template</h3>
                  </div>
                  {selectedPromptTemplate && (
                    <button
                      onClick={handleClearPromptTemplate}
                      className="text-xs text-error-600 dark:text-error-400 hover:text-error-700 dark:hover:text-error-300 font-medium"
                    >
                      Clear
                    </button>
                  )}
                </div>

                {isLoadingTemplates ? (
                  <div className="flex items-center justify-center py-4">
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-purple-600"></div>
                    <span className="ml-2 text-sm text-neutral-600 dark:text-neutral-400">Loading templates...</span>
                  </div>
                ) : (
                  <>
                    <div className="mb-3">
                      <label htmlFor="prompt-template" className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                        Select Template (Optional)
                      </label>
                      <select
                        id="prompt-template"
                        value={selectedPromptTemplate?._id || ''}
                        onChange={(e) => handlePromptTemplateSelect(e.target.value)}
                        className="block w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md shadow-sm focus:outline-none focus:ring-purple-500 focus:border-purple-500"
                      >
                        <option value="">-- No Template --</option>
                        {promptTemplates.map(template => (
                          <option key={template._id} value={template._id}>
                            {template.name} {template.scope === 'system' ? '(System)' : ''}
                          </option>
                        ))}
                      </select>
                      <p className="mt-1 text-xs text-neutral-500 dark:text-neutral-400">
                        Use a pre-configured prompt template with custom variables
                      </p>
                    </div>

                    {selectedPromptTemplate && selectedPromptTemplate.variables.length > 0 && (
                      <div className="space-y-3 mt-4 p-3 bg-white dark:bg-neutral-800 rounded-md border border-neutral-200 dark:border-neutral-700">
                        <h4 className="text-sm font-medium text-neutral-900 dark:text-white mb-2">Template Variables</h4>
                        {selectedPromptTemplate.variables.map(variable => (
                          <div key={variable.name}>
                            <label htmlFor={`var-${variable.name}`} className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                              {variable.label} {variable.required && <span className="text-error-500">*</span>}
                            </label>
                            {variable.type === 'text' && (
                              <input
                                id={`var-${variable.name}`}
                                type="text"
                                value={promptTemplateVariables[variable.name] || ''}
                                onChange={(e) => handlePromptTemplateVariableChange(variable.name, e.target.value)}
                                placeholder={variable.placeholder}
                                className="block w-full px-2 py-1.5 text-sm border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md focus:outline-none focus:ring-purple-500 focus:border-purple-500"
                              />
                            )}
                            {variable.type === 'textarea' && (
                              <textarea
                                id={`var-${variable.name}`}
                                rows={3}
                                value={promptTemplateVariables[variable.name] || ''}
                                onChange={(e) => handlePromptTemplateVariableChange(variable.name, e.target.value)}
                                placeholder={variable.placeholder}
                                className="block w-full px-2 py-1.5 text-sm border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md focus:outline-none focus:ring-purple-500 focus:border-purple-500"
                              />
                            )}
                            {variable.type === 'select' && (
                              <select
                                id={`var-${variable.name}`}
                                value={promptTemplateVariables[variable.name] || ''}
                                onChange={(e) => handlePromptTemplateVariableChange(variable.name, e.target.value)}
                                className="block w-full px-2 py-1.5 text-sm border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md focus:outline-none focus:ring-purple-500 focus:border-purple-500"
                              >
                                <option value="">-- Select --</option>
                                {variable.options?.map(option => (
                                  <option key={option} value={option}>{option}</option>
                                ))}
                              </select>
                            )}
                            {variable.type === 'number' && (
                              <input
                                id={`var-${variable.name}`}
                                type="number"
                                value={promptTemplateVariables[variable.name] || 0}
                                onChange={(e) => handlePromptTemplateVariableChange(variable.name, Number(e.target.value))}
                                min={variable.min_value}
                                max={variable.max_value}
                                placeholder={variable.placeholder}
                                className="block w-full px-2 py-1.5 text-sm border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md focus:outline-none focus:ring-purple-500 focus:border-purple-500"
                              />
                            )}
                          </div>
                        ))}
                        <button
                          onClick={handleApplyPromptTemplate}
                          className="w-full mt-2 bg-purple-600 hover:bg-purple-700 text-white text-sm font-medium py-2 px-4 rounded-md transition-colors"
                        >
                          Apply Template to Prompt
                        </button>
                      </div>
                    )}
                  </>
                )}
              </div>

              {/* Prompt */}
              <div>
                <label htmlFor="prompt" className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">
                  Content Prompt
                </label>
                <textarea
                  id="prompt"
                  rows={4}
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Describe what you want to create... (e.g., 'Write a blog post about sustainable living tips for beginners')"
                  className="block w-full px-3 py-2 border border-neutral-300 dark:border-neutral-600 bg-white dark:bg-neutral-700 text-neutral-900 dark:text-white rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                />
                <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">
                  Be specific about your topic, target audience, and key points you want to cover.
                </p>
              </div>

              {/* Generate Button */}
              <div>
                <button
                  onClick={handleGenerate}
                  disabled={isGenerating || !prompt.trim()}
                  className="w-full bg-primary-600 hover:bg-primary-700 disabled:bg-neutral-300 dark:disabled:bg-neutral-600 disabled:cursor-not-allowed text-white font-medium py-3 px-4 rounded-md transition-colors"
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
            <div className="bg-white dark:bg-neutral-800 rounded-lg border border-neutral-200 dark:border-neutral-700 shadow-sm p-6">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold text-neutral-900 dark:text-white">Generated Content</h2>
                <div className="flex space-x-2">
                  <button
                    onClick={() => navigator.clipboard.writeText(generatedContent)}
                    className="text-sm bg-neutral-100 dark:bg-neutral-700 hover:bg-neutral-200 dark:hover:bg-neutral-600 text-neutral-700 dark:text-neutral-300 px-3 py-1 rounded-md transition-colors"
                  >
                    Copy
                  </button>
                  <button
                    onClick={() => setGeneratedContent('')}
                    className="text-sm bg-error-100 dark:bg-error-900/30 hover:bg-error-200 dark:hover:bg-error-900/50 text-error-700 dark:text-error-300 px-3 py-1 rounded-md transition-colors"
                  >
                    Clear
                  </button>
                </div>
              </div>
              <div className="prose dark:prose-invert max-w-none">
                <div className="whitespace-pre-wrap text-neutral-800 dark:text-neutral-200 leading-relaxed">
                  {generatedContent}
                </div>
              </div>
            </div>
          )}

          {/* Tips */}
          <Banner
            variant="info"
            title="Generation Tips"
            message={
              <ul className="space-y-2 text-sm list-disc list-inside">
                <li>Use templates for consistent, structured content</li>
                <li>Be specific about your topic and target audience</li>
                <li>Include key points or requirements you want covered</li>
                <li>Mention the desired length (snippet, feature, deep-dive, or pillar)</li>
                <li>Specify any keywords or phrases to include</li>
                <li>Consider your brand voice and style preferences</li>
              </ul>
            }
          />
        </div>

        {/* Template Selector Modal */}
        <TemplateSelector
          isOpen={showTemplateSelector}
          onClose={() => setShowTemplateSelector(false)}
          onSelect={handleTemplateSelect}
        />

        {/* Alert Modal */}
        <AlertModal
          isOpen={!!alertMessage}
          onClose={() => setAlertMessage(null)}
          message={alertMessage || ''}
          variant={alertVariant}
        />
      </UsageGate>
    </Layout>
  );
}