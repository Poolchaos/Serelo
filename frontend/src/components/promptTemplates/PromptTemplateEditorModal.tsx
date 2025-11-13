/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Prompt Template Editor Modal
 *
 * Modal for creating and editing custom prompt templates for multi-LLM content generation
 */

import { useState, useEffect } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Modal } from '../common/Modal';
import type {
  PromptTemplate,
  CreatePromptTemplateData,
  UpdatePromptTemplateData,
  PromptVariable,
  PromptVariableType,
  PromptTemplateScope,
  LLMProvider,
} from '../../types/promptTemplate';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'PromptTemplateEditorModal' });

interface PromptTemplateEditorModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (data: CreatePromptTemplateData | UpdatePromptTemplateData) => Promise<void>;
  template?: PromptTemplate;
  mode: 'create' | 'edit';
}

const VARIABLE_TYPES: { value: PromptVariableType; label: string }[] = [
  { value: 'text', label: 'Text (Short)' },
  { value: 'textarea', label: 'Text (Long)' },
  { value: 'select', label: 'Dropdown Select' },
  { value: 'number', label: 'Number' },
];

const LLM_PROVIDERS: { value: LLMProvider; label: string }[] = [
  { value: 'openai', label: 'OpenAI GPT-4o' },
  { value: 'anthropic', label: 'Anthropic Claude' },
  { value: 'google', label: 'Google Gemini' },
];

export function PromptTemplateEditorModal({
  isOpen,
  onClose,
  onSave,
  template,
  mode,
}: PromptTemplateEditorModalProps) {
  // Form state
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [templateText, setTemplateText] = useState('');
  const [scope, setScope] = useState<PromptTemplateScope>('user');
  const [llmProvider, setLlmProvider] = useState<LLMProvider | ''>('');
  const [temperature, setTemperature] = useState<string>('0.7');
  const [maxTokens, setMaxTokens] = useState<string>('');
  const [tags, setTags] = useState<string>('');
  const [variables, setVariables] = useState<PromptVariable[]>([]);

  // UI state
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize form
  useEffect(() => {
    if (template && mode === 'edit') {
      setName(template.name);
      setDescription(template.description);
      setTemplateText(template.template_text);
      setScope(template.scope);
      setLlmProvider(template.llm_provider || '');
      setTemperature(template.temperature?.toString() || '0.7');
      setMaxTokens(template.max_tokens?.toString() || '');
      setTags(template.tags.join(', '));
      setVariables(template.variables || []);
    } else {
      // Reset for create
      setName('');
      setDescription('');
      setTemplateText('');
      setScope('user');
      setLlmProvider('');
      setTemperature('0.7');
      setMaxTokens('');
      setTags('');
      setVariables([]);
    }
    setError(null);
  }, [template, mode, isOpen]);

  const handleAddVariable = () => {
    const newVariable: PromptVariable = {
      name: `var${variables.length + 1}`,
      label: '',
      type: 'text',
      required: true,
      default_value: '',
      placeholder: '',
    };
    setVariables([...variables, newVariable]);
    log.debug('Added new variable', { count: variables.length + 1 });
  };

  const handleRemoveVariable = (index: number) => {
    const updated = variables.filter((_, i) => i !== index);
    setVariables(updated);
    log.debug('Removed variable', { index, remaining: updated.length });
  };

  const handleVariableChange = (index: number, field: keyof PromptVariable, value: string | boolean | number | string[] | undefined) => {
    const updated = [...variables];
    updated[index] = { ...updated[index], [field]: value };
    setVariables(updated);
  };

  const validateForm = (): string | null => {
    if (!name.trim()) return 'Template name is required';
    if (!description.trim()) return 'Description is required';
    if (!templateText.trim()) return 'Template text is required';

    // Validate variables
    for (const variable of variables) {
      if (!variable.name.trim()) return 'All variables must have a name';
      if (!variable.label.trim()) return 'All variables must have a label';
      if (!/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(variable.name)) {
        return `Variable name "${variable.name}" is invalid. Use only letters, numbers, and underscores.`;
      }
      if (variable.type === 'select' && (!variable.options || variable.options.length === 0)) {
        return `Select variable "${variable.name}" must have at least one option`;
      }
    }

    // Check for duplicate variable names
    const varNames = variables.map(v => v.name);
    const duplicates = varNames.filter((name, index) => varNames.indexOf(name) !== index);
    if (duplicates.length > 0) {
      return `Duplicate variable name: ${duplicates[0]}`;
    }

    // Validate temperature
    const tempNum = parseFloat(temperature);
    if (isNaN(tempNum) || tempNum < 0 || tempNum > 2) {
      return 'Temperature must be between 0 and 2';
    }

    // Validate max tokens
    if (maxTokens) {
      const tokensNum = parseInt(maxTokens);
      if (isNaN(tokensNum) || tokensNum < 1) {
        return 'Max tokens must be a positive number';
      }
    }

    return null;
  };

  const handleSubmit = async () => {
    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }

    setIsSaving(true);
    setError(null);

    try {
      const data: CreatePromptTemplateData | UpdatePromptTemplateData = {
        name: name.trim(),
        description: description.trim(),
        template_text: templateText.trim(),
        variables,
        ...(mode === 'create' && { scope }),
        ...(llmProvider && { llm_provider: llmProvider as LLMProvider }),
        temperature: parseFloat(temperature),
        ...(maxTokens && { max_tokens: parseInt(maxTokens) }),
        tags: tags.split(',').map(t => t.trim()).filter(Boolean),
      };

      await onSave(data);
      log.info('Template saved successfully', { mode, name: data.name });
      onClose();
    } catch (err) {
      log.error('Failed to save template', { error: err, mode });
      setError(err instanceof Error ? err.message : 'Failed to save template');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={mode === 'create' ? 'Create Prompt Template' : 'Edit Prompt Template'}
      size="xl"
      loading={isSaving}
      footer={
        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            disabled={isSaving}
            className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleSubmit}
            disabled={isSaving}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
          >
            {isSaving ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent" />
                Saving...
              </>
            ) : (
              mode === 'create' ? 'Create Template' : 'Save Changes'
            )}
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        {/* Error Banner */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
            {error}
          </div>
        )}

        {/* Basic Info */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Template Name *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Blog Post Outline Generator"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              disabled={isSaving}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Scope *
            </label>
            <select
              value={scope}
              onChange={(e) => setScope(e.target.value as PromptTemplateScope)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              disabled={isSaving || mode === 'edit'}
            >
              <option value="user">Personal (Only You)</option>
              <option value="organization">Organization (Team Members)</option>
              <option value="system">System (All Users - Admin Only)</option>
            </select>
            {mode === 'edit' && (
              <p className="text-xs text-gray-500 mt-1">Scope cannot be changed after creation</p>
            )}
          </div>
        </div>

        {/* Description */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Description *
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe what this template does and when to use it"
            rows={2}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            disabled={isSaving}
          />
        </div>

        {/* Template Text */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Template Text *
          </label>
          <textarea
            value={templateText}
            onChange={(e) => setTemplateText(e.target.value)}
            placeholder={`Use {{variable_name}} for dynamic values.\n\nExample:\nGenerate a blog post about {{topic}} for {{audience}}. The tone should be {{tone}}.`}
            rows={8}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono text-sm"
            disabled={isSaving}
          />
          <p className="text-xs text-gray-500 mt-1">
            Use {'{{'} and {'}'} to define variables (e.g., {'{{topic}}'})
          </p>
        </div>

        {/* Variables Section */}
        <div>
          <div className="flex justify-between items-center mb-3">
            <label className="block text-sm font-medium text-gray-700">
              Variables
            </label>
            <button
              type="button"
              onClick={handleAddVariable}
              disabled={isSaving}
              className="flex items-center gap-2 text-sm text-blue-600 hover:text-blue-700 disabled:opacity-50"
            >
              <Plus className="w-4 h-4" />
              Add Variable
            </button>
          </div>

          {variables.length === 0 ? (
            <div className="text-center py-8 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
              <p className="text-gray-500">No variables defined yet</p>
              <p className="text-sm text-gray-400 mt-1">
                Add variables to make your template dynamic
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {variables.map((variable, index) => (
                <div key={index} className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                  <div className="flex justify-between items-start mb-3">
                    <h4 className="text-sm font-medium text-gray-700">Variable {index + 1}</h4>
                    <button
                      type="button"
                      onClick={() => handleRemoveVariable(index)}
                      disabled={isSaving}
                      className="text-red-600 hover:text-red-700 disabled:opacity-50"
                      aria-label="Remove variable"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Name (use in template) *
                      </label>
                      <input
                        type="text"
                        value={variable.name}
                        onChange={(e) => handleVariableChange(index, 'name', e.target.value)}
                        placeholder="topic"
                        className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono"
                        disabled={isSaving}
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Label (shown to user) *
                      </label>
                      <input
                        type="text"
                        value={variable.label}
                        onChange={(e) => handleVariableChange(index, 'label', e.target.value)}
                        placeholder="Topic"
                        className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        disabled={isSaving}
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Type *
                      </label>
                      <select
                        value={variable.type}
                        onChange={(e) => handleVariableChange(index, 'type', e.target.value as PromptVariableType)}
                        className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        disabled={isSaving}
                      >
                        {VARIABLE_TYPES.map(type => (
                          <option key={type.value} value={type.value}>{type.label}</option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Required
                      </label>
                      <label className="flex items-center gap-2 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={variable.required}
                          onChange={(e) => handleVariableChange(index, 'required', e.target.checked)}
                          className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-2 focus:ring-blue-500"
                          disabled={isSaving}
                        />
                        <span className="text-sm text-gray-700">This variable is required</span>
                      </label>
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Placeholder
                      </label>
                      <input
                        type="text"
                        value={variable.placeholder || ''}
                        onChange={(e) => handleVariableChange(index, 'placeholder', e.target.value)}
                        placeholder="e.g., Enter a topic..."
                        className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        disabled={isSaving}
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-gray-600 mb-1">
                        Default Value
                      </label>
                      <input
                        type="text"
                        value={variable.default_value || ''}
                        onChange={(e) => handleVariableChange(index, 'default_value', e.target.value)}
                        placeholder="Optional default"
                        className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        disabled={isSaving}
                      />
                    </div>

                    {variable.type === 'select' && (
                      <div className="md:col-span-2">
                        <label className="block text-xs font-medium text-gray-600 mb-1">
                          Options (comma-separated) *
                        </label>
                        <input
                          type="text"
                          value={variable.options?.join(', ') || ''}
                          onChange={(e) => handleVariableChange(index, 'options', e.target.value.split(',').map(o => o.trim()).filter(Boolean))}
                          placeholder="Option 1, Option 2, Option 3"
                          className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                          disabled={isSaving}
                        />
                      </div>
                    )}

                    {variable.type === 'number' && (
                      <>
                        <div>
                          <label className="block text-xs font-medium text-gray-600 mb-1">
                            Min Value
                          </label>
                          <input
                            type="number"
                            value={variable.min_value ?? ''}
                            onChange={(e) => handleVariableChange(index, 'min_value', e.target.value ? parseInt(e.target.value) : undefined)}
                            placeholder="Minimum"
                            className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            disabled={isSaving}
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-medium text-gray-600 mb-1">
                            Max Value
                          </label>
                          <input
                            type="number"
                            value={variable.max_value ?? ''}
                            onChange={(e) => handleVariableChange(index, 'max_value', e.target.value ? parseInt(e.target.value) : undefined)}
                            placeholder="Maximum"
                            className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            disabled={isSaving}
                          />
                        </div>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* LLM Settings */}
        <div className="border-t border-gray-200 pt-6">
          <h3 className="text-sm font-medium text-gray-700 mb-4">LLM Settings (Optional)</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                LLM Provider
              </label>
              <select
                value={llmProvider}
                onChange={(e) => setLlmProvider(e.target.value as LLMProvider | '')}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={isSaving}
              >
                <option value="">Any Provider</option>
                {LLM_PROVIDERS.map(provider => (
                  <option key={provider.value} value={provider.value}>{provider.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Temperature (0-2)
              </label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="2"
                value={temperature}
                onChange={(e) => setTemperature(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={isSaving}
              />
              <p className="text-xs text-gray-500 mt-1">Higher = more creative</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Tokens
              </label>
              <input
                type="number"
                min="1"
                value={maxTokens}
                onChange={(e) => setMaxTokens(e.target.value)}
                placeholder="Auto"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                disabled={isSaving}
              />
            </div>
          </div>
        </div>

        {/* Tags */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Tags
          </label>
          <input
            type="text"
            value={tags}
            onChange={(e) => setTags(e.target.value)}
            placeholder="blog, seo, marketing (comma-separated)"
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            disabled={isSaving}
          />
        </div>
      </div>
    </Modal>
  );
}
