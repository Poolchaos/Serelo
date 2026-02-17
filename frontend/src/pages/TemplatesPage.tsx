/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Templates List Page
 *
 * Browse and manage content templates.
 * - FREE users: View system templates only (max 5)
 * - STARTER+ users: View all templates + create custom templates
 */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Layout } from '../components/layout/Layout';
import { TemplateCard, TemplateEditorModal } from '../components/templates';
import { Skeleton } from '../components/common/Skeleton';
import { AlertModal } from '../components/AlertModal';
import { ConfirmationModal } from '../components/ConfirmationModal';
import { Banner } from '../components/common/Banner';
import { AccessibleButton } from '../components/AccessibleButton';
import { templateService } from '../services/templateService';
import { useUserPlan } from '../hooks/useUserPlan';
import type { Template, TemplateCategory, CreateTemplateData, UpdateTemplateData } from '../types/template';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'TemplatesPage' });

export function TemplatesPage() {
  const navigate = useNavigate();
  const { subscription, isLoading: subscriptionLoading } = useUserPlan();
  const [templates, setTemplates] = useState<Template[]>([]);
  const [filteredTemplates, setFilteredTemplates] = useState<Template[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Editor modal state
  const [isEditorOpen, setIsEditorOpen] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<Template | undefined>(undefined);
  const [editorMode, setEditorMode] = useState<'create' | 'edit'>('create');

  // Filters
  const [categoryFilter, setCategoryFilter] = useState<TemplateCategory | 'all'>('all');
  const [typeFilter, setTypeFilter] = useState<'all' | 'system' | 'personal'>('all');
  const [searchQuery, setSearchQuery] = useState('');

  // Modal states
  const [alertMessage, setAlertMessage] = useState<string | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [templateToDelete, setTemplateToDelete] = useState<Template | null>(null);

  // Template quota state
  const [personalTemplateCount, setPersonalTemplateCount] = useState(0);
  const [templateLimit, setTemplateLimit] = useState(0);

  // Check if user can create templates (STARTER+ plans)
  const canCreateTemplates = subscription?.plan_type !== 'free' && subscription?.plan_type !== undefined;
  const isAtTemplateLimit = templateLimit !== -1 && personalTemplateCount >= templateLimit && canCreateTemplates;

  useEffect(() => {
    document.title = 'Content Templates - Serelo';
    loadTemplates();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    applyFilters();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [templates, categoryFilter, typeFilter, searchQuery]);

  const loadTemplates = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await templateService.getTemplates({ pageSize: 100 });
      setTemplates(response.items);  // Changed from response.templates to response.items
      // Update template quota info
      if (response.personal_template_count !== undefined) {
        setPersonalTemplateCount(response.personal_template_count);
      }
      if (response.template_limit !== undefined) {
        setTemplateLimit(response.template_limit);
      }
    } catch (err) {
      setError('Failed to load templates. Please try again.');
      log.error('Error loading templates', { error: err });
    } finally {
      setIsLoading(false);
    }
  };

  const applyFilters = () => {
    if (!templates) {
      setFilteredTemplates([]);
      return;
    }

    let filtered = [...templates];

    // Category filter
    if (categoryFilter !== 'all') {
      filtered = filtered.filter((t) => t.category === categoryFilter);
    }

    // Type filter
    if (typeFilter !== 'all') {
      filtered = filtered.filter((t) => t.type === typeFilter);
    }

    // Search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (t) =>
          t.name.toLowerCase().includes(query) ||
          t.description.toLowerCase().includes(query) ||
          t.tags.some((tag) => tag.toLowerCase().includes(query))
      );
    }

    setFilteredTemplates(filtered);
  };

  const handleCreateTemplate = () => {
    setEditingTemplate(undefined);
    setEditorMode('create');
    setIsEditorOpen(true);
  };

  const handleEditTemplate = (template: Template) => {
    setEditingTemplate(template);
    setEditorMode('edit');
    setIsEditorOpen(true);
  };

  const handleSaveTemplate = async (data: CreateTemplateData | UpdateTemplateData) => {
    if (editorMode === 'create') {
      const newTemplate = await templateService.createTemplate(data as CreateTemplateData);
      setTemplates((prev) => [...(prev || []), newTemplate]);
      setPersonalTemplateCount((prev) => prev + 1);
    } else if (editingTemplate) {
      const updated = await templateService.updateTemplate(editingTemplate._id, data as UpdateTemplateData);
      setTemplates((prev) => prev?.map((t) => (t._id === updated._id ? updated : t)) || []);
    }
    // Close modal after state update (only reached if no error thrown)
    setIsEditorOpen(false);
  };

  const handleDeleteTemplate = async (template: Template) => {
    setTemplateToDelete(template);
    setShowDeleteConfirm(true);
  };

  const handleConfirmedDelete = async () => {
    if (!templateToDelete) return;

    setShowDeleteConfirm(false);

    try {
      await templateService.deleteTemplate(templateToDelete._id);
      setTemplates((prev) => prev?.filter((t) => t._id !== templateToDelete._id) || []);
      if (templateToDelete.type === 'personal') {
        setPersonalTemplateCount((prev) => Math.max(0, prev - 1));
      }
    } catch (err) {
      setAlertMessage('Failed to delete template. Please try again.');
      log.error('Error deleting template', { error: err, templateId: templateToDelete._id });
    } finally {
      setTemplateToDelete(null);
    }
  };

  return (
    <Layout>
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Content Templates</h1>
            <p className="text-gray-600 mt-2">
              Browse pre-built templates or create your own custom templates
            </p>
          </div>

          <div className="flex items-center gap-3">
            {/* Template quota badge */}
            {canCreateTemplates && templateLimit !== 0 && (
              <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${
                isAtTemplateLimit
                  ? 'bg-red-100 text-red-700'
                  : 'bg-gray-100 text-gray-600'
              }`}>
                {templateLimit === -1
                  ? `${personalTemplateCount} custom`
                  : `${personalTemplateCount} / ${templateLimit} custom`}
              </span>
            )}

            {canCreateTemplates ? (
              isAtTemplateLimit ? (
                <AccessibleButton
                  onClick={() => navigate('/billing')}
                  variant="primary"
                  size="md"
                  className="bg-gradient-to-r from-amber-500 to-orange-600 hover:from-amber-600 hover:to-orange-700"
                >
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  Upgrade for More Templates
                </AccessibleButton>
              ) : (
                <AccessibleButton
                  onClick={handleCreateTemplate}
                  variant="primary"
                  size="md"
                >
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                  Create Template
                </AccessibleButton>
              )
            ) : (
              <AccessibleButton
                onClick={() => navigate('/billing')}
                variant="primary"
                size="md"
                className="bg-gradient-to-r from-primary-500 to-purple-600 hover:from-primary-600 hover:to-purple-700"
              >
                <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Upgrade to Create Templates
              </AccessibleButton>
            )}
          </div>
        </div>

        {/* Filters */}
        <div className="bg-white rounded-lg border border-gray-200 shadow-sm p-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Search */}
            <div className="md:col-span-1">
              <input
                type="text"
                placeholder="Search templates..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              />
            </div>

            {/* Category Filter */}
            <div>
              <select
                name="category"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value as TemplateCategory | 'all')}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              >
                <option value="all">All Categories</option>
                <option value="blog">Blog</option>
                <option value="social_media">Social Media</option>
                <option value="email">Email</option>
                <option value="landing_page">Landing Page</option>
                <option value="product">Product</option>
                <option value="other">Other</option>
              </select>
            </div>

            {/* Type Filter */}
            <div>
              <select
                name="type"
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value as typeof typeFilter)}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              >
                <option value="all">All Types</option>
                <option value="system">System Templates</option>
                <option value="personal">My Templates</option>
              </select>
            </div>
          </div>
        </div>

        {/* Error State */}
        {error && (
          <Banner
            variant="error"
            title="Error Loading Templates"
            message={error}
          />
        )}

        {/* Loading State */}
        {(isLoading || subscriptionLoading) ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="bg-white rounded-lg border border-gray-200 shadow-sm p-6">
                <div className="space-y-4">
                  <div className="flex items-start justify-between">
                    <Skeleton className="h-6 w-2/3" />
                    <Skeleton className="h-8 w-16 rounded-full" />
                  </div>
                  <Skeleton className="h-4 w-full" />
                  <Skeleton className="h-4 w-4/5" />
                  <div className="flex gap-2 mt-4">
                    <Skeleton className="h-6 w-16 rounded-full" />
                    <Skeleton className="h-6 w-20 rounded-full" />
                    <Skeleton className="h-6 w-14 rounded-full" />
                  </div>
                  <div className="flex gap-2 pt-4 border-t border-gray-100">
                    <Skeleton className="h-10 flex-1" />
                    <Skeleton className="h-10 flex-1" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <>
            {/* Results Count */}
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-600">
                Showing {filteredTemplates?.length || 0} of {templates?.length || 0} templates
              </p>
            </div>

            {/* Templates Grid */}
            {(filteredTemplates?.length || 0) === 0 ? (
              <div className="text-center py-12 bg-white rounded-lg border border-gray-200">
                <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p className="mt-4 text-gray-500">
                  {(templates?.length || 0) === 0
                    ? 'No templates available'
                    : 'No templates match your search'}
                </p>
                {searchQuery && (
                  <button
                    onClick={() => {
                      setSearchQuery('');
                      setCategoryFilter('all');
                      setTypeFilter('all');
                    }}
                    className="mt-4 text-sm text-blue-600 hover:text-blue-700 font-medium"
                  >
                    Clear all filters
                  </button>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredTemplates?.map((template) => (
                  <TemplateCard
                    key={template._id}
                    template={template}
                    showActions={template.type === 'personal'}
                    onEdit={handleEditTemplate}
                    onDelete={handleDeleteTemplate}
                  />
                ))}
              </div>
            )}
          </>
        )}

        {/* Upgrade Prompt for FREE users */}
        {!canCreateTemplates && (
          <div className="bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-lg p-6">
            <div className="flex items-start">
              <svg className="h-6 w-6 text-blue-600 flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              <div className="ml-4 flex-1">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  Unlock Custom Templates
                </h3>
                <p className="text-sm text-gray-700 mb-4">
                  Create unlimited custom templates tailored to your specific needs. Save time by defining reusable content structures with dynamic variables.
                </p>
                <ul className="text-sm text-gray-600 space-y-2 mb-4">
                  <li className="flex items-center">
                    <svg className="w-4 h-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                    Create unlimited custom templates
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                    Define custom variables for flexibility
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                    Access all system templates
                  </li>
                </ul>
                <button
                  onClick={() => navigate('/billing')}
                  className="inline-flex items-center px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-blue-500 to-purple-600 border border-transparent rounded-md hover:from-blue-600 hover:to-purple-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500"
                >
                  View Plans & Pricing
                  <svg className="ml-2 w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Template Editor Modal */}
      <TemplateEditorModal
        isOpen={isEditorOpen}
        onClose={() => setIsEditorOpen(false)}
        onSave={handleSaveTemplate}
        template={editingTemplate}
        mode={editorMode}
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
        message={
          templateToDelete
            ? `Are you sure you want to delete "${templateToDelete.name}"? This action cannot be undone.`
            : ''
        }
        variant="danger"
        confirmLabel="Delete"
        cancelLabel="Cancel"
      />
    </Layout>
  );
}
