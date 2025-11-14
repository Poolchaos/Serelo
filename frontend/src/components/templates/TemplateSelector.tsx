/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Template Selector Component
 *
 * Modal that allows users to browse and select a template.
 * Shows both system templates and user's personal templates.
 * Integrates with DynamicVariableForm to collect variable values.
 */

import { useState, useEffect } from 'react';
import { Template, TemplateCategory, VariableValues } from '../../types/template';
import { templateService } from '../../services/templateService';
import { TemplateCard } from './TemplateCard';
import { AlertModal } from '../AlertModal';
import { DynamicVariableForm } from './DynamicVariableForm';
import { Skeleton } from '../common/Skeleton';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'TemplateSelector' });

interface TemplateSelectorProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (template: Template, variables: VariableValues) => void;
  className?: string;
}

export function TemplateSelector({
  isOpen,
  onClose,
  onSelect,
  className = '',
}: TemplateSelectorProps) {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [filteredTemplates, setFilteredTemplates] = useState<Template[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null);
  const [variableValues, setVariableValues] = useState<VariableValues>({});
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [alertMessage, setAlertMessage] = useState<string | null>(null);

  // Filters
  const [categoryFilter, setCategoryFilter] = useState<TemplateCategory | 'all'>('all');
  const [searchQuery, setSearchQuery] = useState('');

  // Load templates when modal opens
  useEffect(() => {
    if (isOpen) {
      loadTemplates();
      setSelectedTemplate(null);
      setVariableValues({});
      setSearchQuery('');
      setCategoryFilter('all');
    }
  }, [isOpen]);

  // Apply filters
  useEffect(() => {
    let filtered = [...templates];

    // Category filter
    if (categoryFilter !== 'all') {
      filtered = filtered.filter((t) => t.category === categoryFilter);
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
  }, [templates, categoryFilter, searchQuery]);

  const loadTemplates = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await templateService.getTemplates({ pageSize: 100 });
      setTemplates(response.items);  // Changed from response.templates to response.items
      setFilteredTemplates(response.items);  // Changed from response.templates to response.items
    } catch (err) {
      setError('Failed to load templates. Please try again.');
      log.error('Error loading templates', { error: err });
    } finally {
      setIsLoading(false);
    }
  };

  const handleTemplateSelect = (template: Template) => {
    setSelectedTemplate(template);
    setVariableValues({});
  };

  const handleBack = () => {
    setSelectedTemplate(null);
    setVariableValues({});
  };

  const handleUseTemplate = () => {
    if (!selectedTemplate) return;

    // Validate required variables
    const missingRequired = selectedTemplate.structure.variables
      .filter((v) => v.required)
      .filter((v) => !variableValues[v.name] || variableValues[v.name] === '');

    if (missingRequired.length > 0) {
      setAlertMessage(`Please fill in all required fields: ${missingRequired.map((v) => v.label).join(', ')}`);
      return;
    }

    onSelect(selectedTemplate, variableValues);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto" aria-labelledby="template-selector-title" role="dialog" aria-modal="true">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:block sm:p-0">
        {/* Background overlay */}
        <div
          className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"
          aria-hidden="true"
          onClick={onClose}
        />

        {/* Modal panel */}
        <div className={`inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-4xl sm:w-full ${className}`}>
          {/* Header */}
          <div className="bg-white px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-medium text-gray-900" id="template-selector-title">
                {selectedTemplate ? selectedTemplate.name : 'Select a Template'}
              </h3>
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-500 focus:outline-none"
                aria-label="Close"
              >
                <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            {/* Back button when template is selected */}
            {selectedTemplate && (
              <button
                onClick={handleBack}
                className="mt-3 flex items-center text-sm text-blue-600 hover:text-blue-700"
              >
                <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
                Back to templates
              </button>
            )}
          </div>

          {/* Content */}
          <div className="bg-white px-6 py-4 max-h-[600px] overflow-y-auto">
            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm">
                {error}
              </div>
            )}

            {isLoading ? (
              <div className="space-y-4 py-4">
                {/* Template grid skeleton */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {Array.from({ length: 6 }).map((_, i) => (
                    <div key={i} className="border border-gray-200 rounded-lg p-4 space-y-3">
                      {/* Category badge */}
                      <Skeleton className="h-5 w-20" />

                      {/* Title */}
                      <Skeleton className="h-6 w-3/4" />

                      {/* Description */}
                      <div className="space-y-2">
                        <Skeleton className="h-4 w-full" />
                        <Skeleton className="h-4 w-5/6" />
                      </div>

                      {/* Tags */}
                      <div className="flex gap-2">
                        <Skeleton className="h-6 w-16" />
                        <Skeleton className="h-6 w-20" />
                        <Skeleton className="h-6 w-14" />
                      </div>

                      {/* Select button */}
                      <Skeleton className="h-9 w-full" />
                    </div>
                  ))}
                </div>
              </div>
            ) : selectedTemplate ? (
              /* Variable Form View */
              <div className="space-y-4">
                <p className="text-sm text-gray-600">{selectedTemplate.description}</p>

                {selectedTemplate.structure.variables.length > 0 ? (
                  <>
                    <div className="border-t border-gray-200 pt-4">
                      <h4 className="text-sm font-medium text-gray-900 mb-4">
                        Configure Template Variables
                      </h4>
                      <DynamicVariableForm
                        variables={selectedTemplate.structure.variables}
                        onValuesChange={setVariableValues}
                      />
                    </div>
                  </>
                ) : (
                  <div className="text-sm text-gray-500 italic py-4 border-t border-gray-200">
                    This template has no configurable variables.
                  </div>
                )}
              </div>
            ) : (
              /* Template List View */
              <div className="space-y-4">
                {/* Filters */}
                <div className="flex gap-4">
                  <div className="flex-1">
                    <input
                      type="text"
                      placeholder="Search templates..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                    />
                  </div>
                  <div>
                    <select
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
                </div>

                {/* Template Grid */}
                {filteredTemplates.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    {templates.length === 0 ? (
                      <>
                        <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                        <p className="mt-2">No templates available</p>
                      </>
                    ) : (
                      <>
                        <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                        </svg>
                        <p className="mt-2">No templates match your search</p>
                      </>
                    )}
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {filteredTemplates.map((template) => (
                      <TemplateCard
                        key={template._id}
                        template={template}
                        onSelect={handleTemplateSelect}
                      />
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Footer */}
          {selectedTemplate && (
            <div className="bg-gray-50 px-6 py-4 flex justify-end gap-3 border-t border-gray-200">
              <button
                onClick={onClose}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                Cancel
              </button>
              <button
                onClick={handleUseTemplate}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                Use Template
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Alert Modal */}
      <AlertModal
        isOpen={!!alertMessage}
        onClose={() => setAlertMessage(null)}
        message={alertMessage || ''}
        variant="warning"
      />
    </div>
  );
}
