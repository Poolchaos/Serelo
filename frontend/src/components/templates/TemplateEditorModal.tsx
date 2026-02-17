/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Template Editor Modal
 *
 * Modal for creating and editing custom content templates
 * Supports defining template structure with dynamic variables
 */

import { useState, useEffect } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'react-hot-toast';
import type {
  TemplateCategory,
  VariableType,
  TemplateVariable,
  CreateTemplateData,
  UpdateTemplateData,
  Template
} from '../../types/template';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'TemplateEditorModal' });

interface TemplateEditorModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (data: CreateTemplateData | UpdateTemplateData) => Promise<void>;
  template?: Template; // If editing existing template
  mode: 'create' | 'edit';
}

const CATEGORIES: { value: TemplateCategory; label: string }[] = [
  { value: 'blog', label: 'Blog Post' },
  { value: 'social_media', label: 'Social Media' },
  { value: 'email', label: 'Email' },
  { value: 'landing_page', label: 'Landing Page' },
  { value: 'product', label: 'Product Description' },
  { value: 'other', label: 'Other' },
];

const VARIABLE_TYPES: { value: VariableType; label: string }[] = [
  { value: 'text', label: 'Text (Short)' },
  { value: 'textarea', label: 'Text (Long)' },
  { value: 'select', label: 'Dropdown Select' },
  { value: 'number', label: 'Number' },
];

export function TemplateEditorModal({
  isOpen,
  onClose,
  onSave,
  template,
  mode,
}: TemplateEditorModalProps) {
  // Form state
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<TemplateCategory>('blog');
  const [tags, setTags] = useState<string>('');
  const [promptTemplate, setPromptTemplate] = useState('');
  const [variables, setVariables] = useState<TemplateVariable[]>([]);

  // UI state
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize form when template changes
  useEffect(() => {
    if (template && mode === 'edit') {
      setName(template.name);
      setDescription(template.description);
      setCategory(template.category);
      setTags(template.tags.join(', '));
      setPromptTemplate(template.structure.promptTemplate);
      setVariables(template.structure.variables || []);
    } else {
      // Reset for create mode
      setName('');
      setDescription('');
      setCategory('blog');
      setTags('');
      setPromptTemplate('');
      setVariables([]);
    }
    setError(null);
  }, [template, mode, isOpen]);

  const handleAddVariable = () => {
    const newVariable: TemplateVariable = {
      name: `variable${variables.length + 1}`,
      label: '',
      type: 'text',
      required: false,
      defaultValue: '',
    };
    setVariables([...variables, newVariable]);
  };

  const handleUpdateVariable = (index: number, updates: Partial<TemplateVariable>) => {
    const updated = [...variables];
    updated[index] = { ...updated[index], ...updates };
    setVariables(updated);
  };

  const handleRemoveVariable = (index: number) => {
    setVariables(variables.filter((_, i) => i !== index));
  };

  const handleInsertVariable = (varName: string) => {
    const placeholder = `{{${varName}}}`;
    setPromptTemplate((prev) => prev + placeholder);
  };

  const validateForm = (): boolean => {
    if (!name.trim()) {
      setError('Template name is required');
      return false;
    }
    if (!description.trim()) {
      setError('Description is required');
      return false;
    }
    if (!promptTemplate.trim()) {
      setError('Prompt template is required');
      return false;
    }

    // Validate variables
    for (let i = 0; i < variables.length; i++) {
      const v = variables[i];
      if (!v.name.trim()) {
        setError(`Variable ${i + 1}: Name is required`);
        return false;
      }
      if (!/^[a-zA-Z][a-zA-Z0-9_]*$/.test(v.name)) {
        setError(`Variable ${i + 1}: Name must start with a letter and contain only letters, numbers, and underscores`);
        return false;
      }
      if (!v.label.trim()) {
        setError(`Variable ${i + 1}: Label is required`);
        return false;
      }
      if (v.type === 'select' && (!v.options || v.options.length === 0)) {
        setError(`Variable ${i + 1}: Select type requires at least one option`);
        return false;
      }
    }

    // Check for duplicate variable names
    const varNames = variables.map((v) => v.name);
    const uniqueNames = new Set(varNames);
    if (varNames.length !== uniqueNames.size) {
      setError('Variable names must be unique');
      return false;
    }

    setError(null);
    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    setIsSaving(true);
    setError(null);

    try {
      const data: CreateTemplateData | UpdateTemplateData = {
        name: name.trim(),
        description: description.trim(),
        category,
        tags: tags.split(',').map((t) => t.trim()).filter(Boolean),
        structure: {
          promptTemplate: promptTemplate.trim(),
          variables,
        },
      };

      await onSave(data);
      // Modal will be closed by parent component after state update
    } catch (err) {
      const error = err as { response?: { data?: { detail?: string } } };
      const message = error.response?.data?.detail || 'Failed to save template. Please try again.';
      toast.error(message);
      log.error('Error saving template', { error: err });
    } finally {
      setIsSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:block sm:p-0">
        {/* Background overlay */}
        <div
          className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75"
          onClick={onClose}
        />

        {/* Modal panel */}
        <div className="inline-block w-full max-w-4xl my-8 overflow-hidden text-left align-middle transition-all transform bg-white rounded-lg shadow-xl">
          {/* Header */}
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h3 className="text-xl font-semibold text-gray-900">
                {mode === 'create' ? 'Create Template' : 'Edit Template'}
              </h3>
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-500 focus:outline-none"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="px-6 py-4 space-y-6 max-h-[calc(100vh-200px)] overflow-y-auto">
            {/* Error Message */}
            {error && (
              <div className="p-4 bg-red-50 border border-red-200 rounded-md">
                <p className="text-sm text-red-800">{error}</p>
              </div>
            )}

            {/* Basic Info */}
            <div className="space-y-4">
              <h4 className="text-lg font-medium text-gray-900">Basic Information</h4>

              <div>
                <label htmlFor="name" className="block text-sm font-medium text-gray-700">
                  Template Name <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  id="name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:ring-blue-500"
                  placeholder="e.g., Product Launch Blog Post"
                  required
                />
              </div>

              <div>
                <label htmlFor="description" className="block text-sm font-medium text-gray-700">
                  Description <span className="text-red-500">*</span>
                </label>
                <textarea
                  id="description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={2}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:ring-blue-500"
                  placeholder="Brief description of what this template is for"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label htmlFor="category" className="block text-sm font-medium text-gray-700">
                    Category <span className="text-red-500">*</span>
                  </label>
                  <select
                    id="category"
                    value={category}
                    onChange={(e) => setCategory(e.target.value as TemplateCategory)}
                    className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:ring-blue-500"
                  >
                    {CATEGORIES.map((cat) => (
                      <option key={cat.value} value={cat.value}>
                        {cat.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="tags" className="block text-sm font-medium text-gray-700">
                    Tags (comma-separated)
                  </label>
                  <input
                    type="text"
                    id="tags"
                    value={tags}
                    onChange={(e) => setTags(e.target.value)}
                    className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-blue-500 focus:ring-blue-500"
                    placeholder="e.g., marketing, product, launch"
                  />
                </div>
              </div>
            </div>

            {/* Variables Section */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h4 className="text-lg font-medium text-gray-900">Variables</h4>
                <button
                  type="button"
                  onClick={handleAddVariable}
                  className="inline-flex items-center px-3 py-1.5 text-sm font-medium text-blue-600 hover:text-blue-700"
                >
                  <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                  Add Variable
                </button>
              </div>

              {variables.length === 0 ? (
                <p className="text-sm text-gray-500 italic">No variables defined yet. Variables allow users to customize the template.</p>
              ) : (
                <div className="space-y-4">
                  {variables.map((variable, index) => (
                    <div key={index} className="p-4 border border-gray-200 rounded-md bg-gray-50">
                      <div className="flex items-start justify-between mb-3">
                        <span className="text-sm font-medium text-gray-700">Variable {index + 1}</span>
                        <button
                          type="button"
                          onClick={() => handleRemoveVariable(index)}
                          className="text-red-600 hover:text-red-700"
                          data-testid="remove-variable-button"
                          aria-label="Remove variable"
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                          </svg>
                        </button>
                      </div>

                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="block text-xs font-medium text-gray-600 mb-1">
                            Variable Name <span className="text-red-500">*</span>
                          </label>
                          <input
                            type="text"
                            value={variable.name}
                            onChange={(e) => handleUpdateVariable(index, { name: e.target.value })}
                            className="block w-full text-sm rounded border border-gray-300 px-2 py-1.5"
                            placeholder="productName"
                            data-testid="variable-name-input"
                          />
                          <button
                            type="button"
                            onClick={() => handleInsertVariable(variable.name)}
                            className="mt-1 text-xs text-blue-600 hover:text-blue-700"
                          >
                            Insert {`{{${variable.name}}}`}
                          </button>
                        </div>

                        <div>
                          <label className="block text-xs font-medium text-gray-600 mb-1">
                            Label <span className="text-red-500">*</span>
                          </label>
                          <input
                            type="text"
                            value={variable.label}
                            onChange={(e) => handleUpdateVariable(index, { label: e.target.value })}
                            className="block w-full text-sm rounded border border-gray-300 px-2 py-1.5"
                            placeholder="Product Name"
                            data-testid="variable-label-input"
                          />
                        </div>

                        <div>
                          <label className="block text-xs font-medium text-gray-600 mb-1">Type</label>
                          <select
                            value={variable.type}
                            onChange={(e) => handleUpdateVariable(index, { type: e.target.value as VariableType })}
                            className="block w-full text-sm rounded border border-gray-300 px-2 py-1.5"
                          >
                            {VARIABLE_TYPES.map((type) => (
                              <option key={type.value} value={type.value}>
                                {type.label}
                              </option>
                            ))}
                          </select>
                        </div>

                        <div>
                          <label className="block text-xs font-medium text-gray-600 mb-1">Default Value</label>
                          <input
                            type="text"
                            value={variable.defaultValue || ''}
                            onChange={(e) => handleUpdateVariable(index, { defaultValue: e.target.value })}
                            className="block w-full text-sm rounded border border-gray-300 px-2 py-1.5"
                            placeholder="Optional"
                          />
                        </div>

                        {variable.type === 'select' && (
                          <div className="col-span-2">
                            <label className="block text-xs font-medium text-gray-600 mb-1">
                              Options (comma-separated) <span className="text-red-500">*</span>
                            </label>
                            <input
                              type="text"
                              value={variable.options?.join(', ') || ''}
                              onChange={(e) => handleUpdateVariable(index, {
                                options: e.target.value.split(',').map(o => o.trim()).filter(Boolean)
                              })}
                              className="block w-full text-sm rounded border border-gray-300 px-2 py-1.5"
                              placeholder="Option 1, Option 2, Option 3"
                            />
                          </div>
                        )}

                        <div className="col-span-2">
                          <label className="flex items-center">
                            <input
                              type="checkbox"
                              checked={variable.required}
                              onChange={(e) => handleUpdateVariable(index, { required: e.target.checked })}
                              className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                            />
                            <span className="ml-2 text-sm text-gray-700">Required field</span>
                          </label>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Prompt Template */}
            <div className="space-y-4">
              <h4 className="text-lg font-medium text-gray-900">
                Prompt Template <span className="text-red-500">*</span>
              </h4>
              <p className="text-sm text-gray-600">
                Write your template prompt. Use {'{{variableName}}'} to insert variable placeholders.
              </p>
              <textarea
                value={promptTemplate}
                onChange={(e) => setPromptTemplate(e.target.value)}
                rows={8}
                className="block w-full rounded-md border border-gray-300 px-3 py-2 font-mono text-sm focus:border-blue-500 focus:ring-blue-500"
                placeholder="Write a blog post about {{productName}}. The target audience is {{targetAudience}}. Include the following key features: {{keyFeatures}}."
                required
                data-testid="prompt-template-textarea"
              />
            </div>
          </form>

          {/* Footer */}
          <div className="px-6 py-4 border-t border-gray-200 bg-gray-50">
            <div className="flex justify-end space-x-3">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                disabled={isSaving}
              >
                Cancel
              </button>
              <button
                type="submit"
                onClick={handleSubmit}
                disabled={isSaving}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
              >
                {isSaving ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Saving...
                  </>
                ) : mode === 'create' ? (
                  'Create Template'
                ) : (
                  'Save Changes'
                )}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
