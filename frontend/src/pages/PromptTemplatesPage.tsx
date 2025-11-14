/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Prompt Templates Page
 *
 * Manage custom prompt templates for multi-LLM content generation.
 * Allows users to create, edit, and organize prompt templates with variable substitution.
 */

import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { Skeleton } from '../components/common/Skeleton';
import { Banner } from '../components/common/Banner';
import { AccessibleButton } from '../components/AccessibleButton';
import { AlertModal } from '../components/AlertModal';
import { ConfirmationModal } from '../components/ConfirmationModal';
import { PromptTemplateEditorModal } from '../components/promptTemplates/PromptTemplateEditorModal';
import { PromptTemplateRenderModal } from '../components/promptTemplates/PromptTemplateRenderModal';
import { promptTemplateService } from '../services/promptTemplateService';
import type { PromptTemplate, PromptTemplateScope, LLMProvider, CreatePromptTemplateData, UpdatePromptTemplateData } from '../types/promptTemplate';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'PromptTemplatesPage' });

export function PromptTemplatesPage() {
  const [templates, setTemplates] = useState<PromptTemplate[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modal state
  const [isEditorOpen, setIsEditorOpen] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<PromptTemplate | undefined>(undefined);
  const [editorMode, setEditorMode] = useState<'create' | 'edit'>('create');

  const [isRenderModalOpen, setIsRenderModalOpen] = useState(false);
  const [renderingTemplate, setRenderingTemplate] = useState<PromptTemplate | null>(null);

  // Filters
  const [scopeFilter, setScopeFilter] = useState<PromptTemplateScope | 'all'>('all');
  const [providerFilter, setProviderFilter] = useState<LLMProvider | 'all'>('all');
  const [searchQuery, setSearchQuery] = useState('');

  // Pagination
  const [currentPage, setCurrentPage] = useState(0);
  const [totalCount, setTotalCount] = useState(0);
  const pageSize = 20;

  // Modal states
  const [alertMessage, setAlertMessage] = useState<string | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [templateToDelete, setTemplateToDelete] = useState<string | null>(null);

  useEffect(() => {
    loadTemplates();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeFilter, providerFilter, currentPage]);

  const loadTemplates = async () => {
    try {
      setIsLoading(true);
      setError(null);

      const params: Parameters<typeof promptTemplateService.list>[0] = {
        skip: currentPage * pageSize,
        limit: pageSize,
        include_system: true,
      };

      if (scopeFilter !== 'all') {
        params.scope = scopeFilter;
      }

      if (providerFilter !== 'all') {
        params.llm_provider = providerFilter;
      }

      const response = await promptTemplateService.list(params);
      setTemplates(response.templates);
      setTotalCount(response.total);

      log.debug('Loaded prompt templates', { count: response.templates.length, total: response.total });
    } catch (err) {
      log.error('Failed to load prompt templates', { error: err });
      setError('Failed to load prompt templates. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateTemplate = () => {
    log.info('Opening create template modal');
    setEditingTemplate(undefined);
    setEditorMode('create');
    setIsEditorOpen(true);
  };

  const handleEditTemplate = (template: PromptTemplate) => {
    log.info('Opening edit template modal', { id: template._id });
    setEditingTemplate(template);
    setEditorMode('edit');
    setIsEditorOpen(true);
  };

  const handleSaveTemplate = async (data: CreatePromptTemplateData | UpdatePromptTemplateData) => {
    try {
      if (editorMode === 'create') {
        await promptTemplateService.create(data as CreatePromptTemplateData);
        log.info('Created template', { name: data.name });
      } else if (editingTemplate) {
        await promptTemplateService.update(editingTemplate._id, data);
        log.info('Updated template', { id: editingTemplate._id });
      }
      loadTemplates();
    } catch (err) {
      log.error('Failed to save template', { error: err, mode: editorMode });
      throw err;
    }
  };

  const handleTestTemplate = (template: PromptTemplate) => {
    log.info('Opening render modal', { id: template._id });
    setRenderingTemplate(template);
    setIsRenderModalOpen(true);
  };

  const handleDeleteTemplate = async (id: string) => {
    setTemplateToDelete(id);
    setShowDeleteConfirm(true);
  };

  const handleConfirmedDelete = async () => {
    if (!templateToDelete) return;

    setShowDeleteConfirm(false);

    try {
      await promptTemplateService.delete(templateToDelete);
      log.info('Deleted template', { id: templateToDelete });
      loadTemplates();
    } catch (err) {
      log.error('Failed to delete template', { error: err, id: templateToDelete });
      setAlertMessage('Failed to delete template. Please try again.');
    } finally {
      setTemplateToDelete(null);
    }
  };

  // Filter templates by search query (client-side)
  const filteredTemplates = templates.filter(template => {
    if (!searchQuery) return true;
    const query = searchQuery.toLowerCase();
    return (
      template.name.toLowerCase().includes(query) ||
      template.description.toLowerCase().includes(query) ||
      template.tags.some(tag => tag.toLowerCase().includes(query))
    );
  });

  const totalPages = Math.ceil(totalCount / pageSize);

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Prompt Templates</h1>
            <p className="text-gray-600 mt-2">
              Create and manage custom prompts for multi-LLM content generation
            </p>
          </div>
          <AccessibleButton
            onClick={handleCreateTemplate}
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg"
            aria-label="Create new prompt template"
          >
            + New Template
          </AccessibleButton>
        </div>

        {/* Error Banner */}
        {error && (
          <Banner
            variant="error"
            title="Error"
            message={error}
            onDismiss={() => setError(null)}
            className="mb-4"
          />
        )}

        {/* Filters */}
        <div className="bg-white rounded-lg shadow-sm p-4 mb-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Search */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Search
              </label>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search templates..."
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>

            {/* Scope Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Scope
              </label>
              <select
                value={scopeFilter}
                onChange={(e) => setScopeFilter(e.target.value as PromptTemplateScope | 'all')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="all">All Scopes</option>
                <option value="system">System</option>
                <option value="organization">Organization</option>
                <option value="user">Personal</option>
              </select>
            </div>

            {/* Provider Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                LLM Provider
              </label>
              <select
                value={providerFilter}
                onChange={(e) => setProviderFilter(e.target.value as LLMProvider | 'all')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="all">All Providers</option>
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="google">Google Gemini</option>
              </select>
            </div>
          </div>
        </div>

        {/* Templates List */}
        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map(i => (
              <Skeleton key={i} className="h-[150px]" />
            ))}
          </div>
        ) : filteredTemplates.length === 0 ? (
          <div className="bg-white rounded-lg shadow-sm p-12 text-center">
            <p className="text-gray-500 text-lg">No templates found</p>
            <p className="text-gray-400 mt-2">
              {searchQuery ? 'Try adjusting your search' : 'Create your first prompt template'}
            </p>
          </div>
        ) : (
          <>
            <div className="space-y-4">
              {filteredTemplates.map(template => (
                <div
                  key={template._id}
                  className="bg-white rounded-lg shadow-sm p-6 hover:shadow-md transition-shadow"
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <h3 className="text-xl font-semibold text-gray-900">{template.name}</h3>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          template.scope === 'system' ? 'bg-purple-100 text-purple-800' :
                          template.scope === 'organization' ? 'bg-blue-100 text-blue-800' :
                          'bg-green-100 text-green-800'
                        }`}>
                          {template.scope}
                        </span>
                        {template.llm_provider && (
                          <span className="px-2 py-1 rounded-full text-xs font-medium bg-gray-100 text-gray-700">
                            {template.llm_provider}
                          </span>
                        )}
                      </div>
                      <p className="text-gray-600 mb-3">{template.description}</p>
                      <div className="flex items-center gap-4 text-sm text-gray-500">
                        <span>{template.variables.length} variables</span>
                        <span>•</span>
                        <span>Used {template.usage_count} times</span>
                        {template.tags.length > 0 && (
                          <>
                            <span>•</span>
                            <div className="flex gap-2">
                              {template.tags.slice(0, 3).map(tag => (
                                <span key={tag} className="px-2 py-1 bg-gray-100 rounded text-xs">
                                  {tag}
                                </span>
                              ))}
                            </div>
                          </>
                        )}
                      </div>
                    </div>
                    <div className="flex gap-2 ml-4">
                      <button
                        onClick={() => handleTestTemplate(template)}
                        className="text-green-600 hover:text-green-700 px-3 py-1 rounded hover:bg-green-50"
                        title="Test template with sample values"
                      >
                        Test
                      </button>
                      <button
                        onClick={() => handleEditTemplate(template)}
                        className="text-blue-600 hover:text-blue-700 px-3 py-1 rounded hover:bg-blue-50"
                        disabled={template.scope === 'system'}
                        title={template.scope === 'system' ? 'System templates cannot be edited' : 'Edit template'}
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => handleDeleteTemplate(template._id)}
                        className="text-red-600 hover:text-red-700 px-3 py-1 rounded hover:bg-red-50"
                        disabled={template.scope === 'system'}
                        title={template.scope === 'system' ? 'System templates cannot be deleted' : 'Delete template'}
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex justify-center items-center gap-2 mt-8">
                <button
                  onClick={() => setCurrentPage(p => Math.max(0, p - 1))}
                  disabled={currentPage === 0}
                  className="px-4 py-2 border border-gray-300 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
                >
                  Previous
                </button>
                <span className="text-gray-600">
                  Page {currentPage + 1} of {totalPages}
                </span>
                <button
                  onClick={() => setCurrentPage(p => Math.min(totalPages - 1, p + 1))}
                  disabled={currentPage >= totalPages - 1}
                  className="px-4 py-2 border border-gray-300 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </div>

      {/* Template Editor Modal */}
      <PromptTemplateEditorModal
        isOpen={isEditorOpen}
        onClose={() => setIsEditorOpen(false)}
        onSave={handleSaveTemplate}
        template={editingTemplate}
        mode={editorMode}
      />

      {/* Render Preview Modal */}
      <PromptTemplateRenderModal
        isOpen={isRenderModalOpen}
        onClose={() => setIsRenderModalOpen(false)}
        template={renderingTemplate}
      />

      {/* Alert Modal */}
      <AlertModal
        isOpen={!!alertMessage}
        onClose={() => setAlertMessage(null)}
        message={alertMessage || ''}
        variant="error"
      />

      {/* Delete Confirmation Modal */}
      <ConfirmationModal
        isOpen={showDeleteConfirm}
        onClose={() => {
          setShowDeleteConfirm(false);
          setTemplateToDelete(null);
        }}
        onConfirm={handleConfirmedDelete}
        title="Delete Template?"
        message="Are you sure you want to delete this template?"
        variant="danger"
        confirmLabel="Delete"
        cancelLabel="Cancel"
      />
    </Layout>
  );
}
