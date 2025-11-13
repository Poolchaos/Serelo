/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Prompt Template Render Preview Modal
 *
 * Modal for testing prompt templates with sample variable values
 * Shows real-time preview of rendered template
 */

import { useState, useEffect } from 'react';
import { Modal } from '../common/Modal';
import { promptTemplateService } from '../../services/promptTemplateService';
import type { PromptTemplate } from '../../types/promptTemplate';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'PromptTemplateRenderModal' });

interface PromptTemplateRenderModalProps {
  isOpen: boolean;
  onClose: () => void;
  template: PromptTemplate | null;
}

export function PromptTemplateRenderModal({
  isOpen,
  onClose,
  template,
}: PromptTemplateRenderModalProps) {
  const [variableValues, setVariableValues] = useState<Record<string, string>>({});
  const [renderedText, setRenderedText] = useState<string>('');
  const [isRendering, setIsRendering] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize variable values when template changes
  useEffect(() => {
    if (template) {
      const initialValues: Record<string, string> = {};
      template.variables.forEach(variable => {
        initialValues[variable.name] = variable.default_value || '';
      });
      setVariableValues(initialValues);
      setRenderedText('');
      setError(null);
    }
  }, [template]);

  const handleVariableChange = (name: string, value: string) => {
    setVariableValues(prev => ({ ...prev, [name]: value }));
  };

  const handleRender = async () => {
    if (!template) return;

    // Validate required variables
    const missingRequired = template.variables
      .filter(v => v.required && !variableValues[v.name]?.trim())
      .map(v => v.label);

    if (missingRequired.length > 0) {
      setError(`Please provide: ${missingRequired.join(', ')}`);
      return;
    }

    setIsRendering(true);
    setError(null);

    try {
      const response = await promptTemplateService.render(template._id, {
        variable_values: variableValues,
      });
      setRenderedText(response.rendered_text);
      log.info('Rendered template successfully', { id: template._id });
    } catch (err) {
      log.error('Failed to render template', { error: err, id: template._id });
      setError(err instanceof Error ? err.message : 'Failed to render template');
    } finally {
      setIsRendering(false);
    }
  };

  if (!template) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Test Template"
      size="xl"
      loading={isRendering}
      footer={
        <div className="flex justify-between items-center">
          <div className="text-sm text-gray-600">
            Template: <span className="font-medium">{template.name}</span>
          </div>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={onClose}
              disabled={isRendering}
              className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50"
            >
              Close
            </button>
            <button
              type="button"
              onClick={handleRender}
              disabled={isRendering}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
            >
              {isRendering ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent" />
                  Rendering...
                </>
              ) : (
                'Render Template'
              )}
            </button>
          </div>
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

        {/* Template Info */}
        <div className="bg-blue-50 border border-blue-200 p-4 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-sm font-medium text-blue-900">Template Text</h3>
            <span className="text-xs text-blue-600">
              {template.llm_provider && `Provider: ${template.llm_provider}`}
              {template.temperature !== undefined && ` • Temp: ${template.temperature}`}
            </span>
          </div>
          <div className="text-sm text-blue-800 font-mono whitespace-pre-wrap bg-white p-3 rounded border border-blue-200">
            {template.template_text}
          </div>
        </div>

        {/* Variable Inputs */}
        {template.variables.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-900 mb-3">
              Variables
              {template.variables.some(v => v.required) && (
                <span className="text-xs text-gray-500 ml-2">(* = required)</span>
              )}
            </h3>
            <div className="space-y-4">
              {template.variables.map(variable => (
                <div key={variable.name}>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {variable.label}
                    {variable.required && <span className="text-red-500 ml-1">*</span>}
                  </label>

                  {variable.type === 'text' && (
                    <input
                      type="text"
                      value={variableValues[variable.name] || ''}
                      onChange={(e) => handleVariableChange(variable.name, e.target.value)}
                      placeholder={variable.placeholder || `Enter ${variable.label.toLowerCase()}`}
                      disabled={isRendering}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50"
                    />
                  )}

                  {variable.type === 'textarea' && (
                    <textarea
                      value={variableValues[variable.name] || ''}
                      onChange={(e) => handleVariableChange(variable.name, e.target.value)}
                      placeholder={variable.placeholder || `Enter ${variable.label.toLowerCase()}`}
                      rows={4}
                      disabled={isRendering}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50"
                    />
                  )}

                  {variable.type === 'select' && variable.options && (
                    <select
                      value={variableValues[variable.name] || ''}
                      onChange={(e) => handleVariableChange(variable.name, e.target.value)}
                      disabled={isRendering}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50"
                    >
                      <option value="">Select {variable.label.toLowerCase()}</option>
                      {variable.options.map(option => (
                        <option key={option} value={option}>{option}</option>
                      ))}
                    </select>
                  )}

                  {variable.type === 'number' && (
                    <input
                      type="number"
                      value={variableValues[variable.name] || ''}
                      onChange={(e) => handleVariableChange(variable.name, e.target.value)}
                      placeholder={variable.placeholder || `Enter ${variable.label.toLowerCase()}`}
                      min={variable.min_value}
                      max={variable.max_value}
                      disabled={isRendering}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50"
                    />
                  )}

                  {variable.placeholder && variable.type !== 'select' && (
                    <p className="text-xs text-gray-500 mt-1">{variable.placeholder}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Rendered Output */}
        {renderedText && (
          <div>
            <h3 className="text-sm font-medium text-gray-900 mb-3">Rendered Result</h3>
            <div className="bg-green-50 border border-green-200 p-4 rounded-lg">
              <div className="text-sm text-green-900 whitespace-pre-wrap font-mono">
                {renderedText}
              </div>
            </div>
            <div className="flex items-center justify-between mt-3 text-xs text-gray-500">
              <span>Usage count will be incremented</span>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard.writeText(renderedText);
                  log.debug('Copied rendered text to clipboard');
                }}
                className="text-blue-600 hover:text-blue-700"
              >
                Copy to Clipboard
              </button>
            </div>
          </div>
        )}

        {/* Empty State */}
        {!renderedText && !isRendering && (
          <div className="text-center py-8 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
            <p className="text-gray-500">
              {template.variables.length === 0 
                ? 'This template has no variables. Click "Render Template" to see the output.'
                : 'Fill in the variables above and click "Render Template" to see the result.'}
            </p>
          </div>
        )}
      </div>
    </Modal>
  );
}
