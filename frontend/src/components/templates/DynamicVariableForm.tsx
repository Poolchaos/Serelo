/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Dynamic Variable Form Component
 *
 * Renders form inputs dynamically based on template variable definitions.
 * Supports text, textarea, select, and number input types.
 *
 * This is the CRITICAL component that makes templates work - it takes
 * a template's variable definitions and renders the appropriate form
 * inputs, then collects the values for template application.
 */

import { useState, useEffect, useRef } from 'react';
import type { TemplateVariable, VariableValues } from '../../types/template';

interface DynamicVariableFormProps {
  variables: TemplateVariable[];
  onValuesChange: (values: VariableValues) => void;
  initialValues?: VariableValues;
  className?: string;
}

export function DynamicVariableForm({
  variables,
  onValuesChange,
  initialValues = {},
  className = '',
}: DynamicVariableFormProps) {
  const [values, setValues] = useState<VariableValues>(initialValues);

  // Initialize form with default values
  useEffect(() => {
    const defaultValues: VariableValues = {};
    variables.forEach((variable) => {
      if (initialValues[variable.name] !== undefined) {
        defaultValues[variable.name] = initialValues[variable.name];
      } else if (variable.defaultValue !== undefined) {
        defaultValues[variable.name] = variable.defaultValue;
      } else if (variable.type === 'number') {
        defaultValues[variable.name] = variable.min || 0;
      } else if (variable.type === 'select' && variable.options && variable.options.length > 0) {
        defaultValues[variable.name] = variable.options[0];
      } else {
        defaultValues[variable.name] = '';
      }
    });
    setValues(defaultValues);
    // Call onValuesChange immediately after setting default values
    onValuesChange(defaultValues);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [variables]); // Only re-run when variables change, not initialValues or onValuesChange

  // Notify parent when values change (but skip the initial render to avoid double-call)
  const isInitialMount = useRef(true);
  useEffect(() => {
    if (isInitialMount.current) {
      isInitialMount.current = false;
      return;
    }
    onValuesChange(values);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [values]); // Only depend on values, not onValuesChange (parent function may be unstable)

  const handleChange = (name: string, value: string | number) => {
    setValues((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const renderInput = (variable: TemplateVariable) => {
    const commonClasses =
      'block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm';
    const value = values[variable.name] ?? '';

    switch (variable.type) {
      case 'text':
        return (
          <input
            type="text"
            id={variable.name}
            name={variable.name}
            value={value as string}
            onChange={(e) => handleChange(variable.name, e.target.value)}
            placeholder={variable.placeholder}
            required={variable.required}
            className={commonClasses}
            aria-required={variable.required}
            aria-describedby={`${variable.name}-description`}
          />
        );

      case 'textarea':
        return (
          <textarea
            id={variable.name}
            name={variable.name}
            rows={4}
            value={value as string}
            onChange={(e) => handleChange(variable.name, e.target.value)}
            placeholder={variable.placeholder}
            required={variable.required}
            className={commonClasses}
            aria-required={variable.required}
            aria-describedby={`${variable.name}-description`}
          />
        );

      case 'select':
        if (!variable.options || variable.options.length === 0) {
          return (
            <div className="text-red-600 text-sm">
              Error: No options provided for select field
            </div>
          );
        }
        return (
          <select
            id={variable.name}
            name={variable.name}
            value={value as string}
            onChange={(e) => handleChange(variable.name, e.target.value)}
            required={variable.required}
            className={commonClasses}
            aria-required={variable.required}
            aria-describedby={`${variable.name}-description`}
          >
            {variable.options.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        );

      case 'number':
        return (
          <input
            type="number"
            id={variable.name}
            name={variable.name}
            value={value as number}
            onChange={(e) => handleChange(variable.name, parseFloat(e.target.value) || 0)}
            placeholder={variable.placeholder}
            required={variable.required}
            min={variable.min}
            max={variable.max}
            className={commonClasses}
            aria-required={variable.required}
            aria-describedby={`${variable.name}-description`}
          />
        );

      default:
        return (
          <div className="text-red-600 text-sm">
            Unsupported variable type: {variable.type}
          </div>
        );
    }
  };

  if (variables.length === 0) {
    return (
      <div className="text-gray-500 text-sm italic">
        This template has no configurable variables.
      </div>
    );
  }

  return (
    <div className={`space-y-4 ${className}`}>
      {variables.map((variable) => (
        <div key={variable.name}>
          <label
            htmlFor={variable.name}
            className="block text-sm font-medium text-gray-700 mb-1"
          >
            {variable.label}
            {variable.required && (
              <span className="text-red-500 ml-1" aria-label="required">
                *
              </span>
            )}
          </label>

          {renderInput(variable)}

          {variable.placeholder && variable.type !== 'text' && variable.type !== 'textarea' && (
            <p
              id={`${variable.name}-description`}
              className="mt-1 text-sm text-gray-500"
            >
              {variable.placeholder}
            </p>
          )}

          {/* Show constraints for number inputs */}
          {variable.type === 'number' && (variable.min !== undefined || variable.max !== undefined) && (
            <p
              id={`${variable.name}-description`}
              className="mt-1 text-sm text-gray-500"
            >
              {variable.min !== undefined && variable.max !== undefined
                ? `Range: ${variable.min} - ${variable.max}`
                : variable.min !== undefined
                ? `Minimum: ${variable.min}`
                : `Maximum: ${variable.max}`}
            </p>
          )}
        </div>
      ))}
    </div>
  );
}
