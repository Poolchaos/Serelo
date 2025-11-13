/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * FormField Component
 *
 * Unified, accessible form input component with validation states.
 * Migrated and enhanced from AuthFormField with support for multiple input types.
 *
 * Features:
 * - Full ARIA support (labels, descriptions, error announcements)
 * - Visual validation states (error highlighting)
 * - Multiple input types (text, email, password, textarea, select)
 * - Optional icon prefix
 * - Helper text or error messages
 * - Focus management with visual feedback
 * - Keyboard accessible
 * - Responsive touch targets (min 48px height)
 * - Ready for dark mode
 */

import React, { useState } from 'react';
import { AlertCircle } from 'lucide-react';

export type FormFieldType = 'text' | 'email' | 'password' | 'number' | 'tel' | 'url' | 'textarea' | 'select';

export interface FormFieldOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export interface FormFieldProps {
  id: string;
  label: string;
  type?: FormFieldType;
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => void;
  onBlur?: (e: React.FocusEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => void;
  error?: string;
  placeholder?: string;
  required?: boolean;
  disabled?: boolean;
  autoComplete?: string;
  icon?: React.ReactNode;
  helperText?: string;
  name?: string;
  rows?: number; // For textarea
  options?: FormFieldOption[]; // For select
  className?: string;
}

/**
 * FormField Component
 *
 * @param id - Unique identifier (required for accessibility)
 * @param label - Field label text
 * @param type - Input type (text, email, password, number, tel, url, textarea, select)
 * @param value - Current field value
 * @param onChange - Change handler
 * @param onBlur - Blur handler (optional)
 * @param error - Error message to display
 * @param placeholder - Placeholder text
 * @param required - Mark as required field
 * @param disabled - Disable input
 * @param autoComplete - Browser autocomplete hint
 * @param icon - Optional icon element (displayed on left)
 * @param helperText - Helper text shown when no error
 * @param rows - Number of rows for textarea (default: 4)
 * @param options - Options array for select input
 */
export const FormField: React.FC<FormFieldProps> = ({
  id,
  label,
  type = 'text',
  value,
  onChange,
  onBlur,
  error,
  placeholder,
  required = false,
  disabled = false,
  autoComplete,
  icon,
  helperText,
  name,
  rows = 4,
  options = [],
  className = ''
}) => {
  const [focused, setFocused] = useState(false);
  const inputRef = React.useRef<HTMLInputElement>(null);
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);
  const selectRef = React.useRef<HTMLSelectElement>(null);

  // Check if field is invalid
  const currentRef = type === 'textarea' ? textareaRef : type === 'select' ? selectRef : inputRef;
  const isInvalid = error || (currentRef.current && !currentRef.current.validity.valid);

  // Base input classes using design tokens
  const baseInputClasses = `
    form-input
    ${icon && type !== 'textarea' && type !== 'select' ? 'form-input-with-icon' : ''}
    ${error ? 'form-input-error' : ''}
    ${focused && !error ? 'ring-2 ring-primary-500/20 shadow-sm' : ''}
    ${className}
  `;

  // Common props for all input types
  const commonInputProps = {
    id,
    name: name || id,
    value,
    onChange,
    onBlur: (e: React.FocusEvent<HTMLInputElement>) => {
      setFocused(false);
      onBlur?.(e as React.FocusEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>);
    },
    onFocus: () => setFocused(true),
    disabled,
    required,
    autoComplete,
    placeholder,
    'aria-invalid': isInvalid ? ('true' as const) : ('false' as const),
    'aria-labelledby': `${id}-label`,
    'aria-describedby': error ? `${id}-error` : helperText ? `${id}-helper` : undefined,
  };

  const commonTextareaProps = {
    id,
    name: name || id,
    value,
    onChange,
    onBlur: (e: React.FocusEvent<HTMLTextAreaElement>) => {
      setFocused(false);
      onBlur?.(e as React.FocusEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>);
    },
    onFocus: () => setFocused(true),
    disabled,
    required,
    placeholder,
    'aria-invalid': isInvalid ? ('true' as const) : ('false' as const),
    'aria-labelledby': `${id}-label`,
    'aria-describedby': error ? `${id}-error` : helperText ? `${id}-helper` : undefined,
  };

  const commonSelectProps = {
    id,
    name: name || id,
    value,
    onChange,
    onBlur: (e: React.FocusEvent<HTMLSelectElement>) => {
      setFocused(false);
      onBlur?.(e as React.FocusEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>);
    },
    onFocus: () => setFocused(true),
    disabled,
    required,
    'aria-invalid': isInvalid ? ('true' as const) : ('false' as const),
    'aria-labelledby': `${id}-label`,
    'aria-describedby': error ? `${id}-error` : helperText ? `${id}-helper` : undefined,
  };

  return (
    <div className={`space-y-2`}>
      {/* Label */}
      <label
        id={`${id}-label`}
        htmlFor={id}
        className="form-label"
      >
        {label}
        {required && <span className="text-red-500 ml-1" aria-label="required">*</span>}
      </label>

      {/* Input container */}
      <div className="relative">
        {/* Icon (only for standard inputs, not textarea/select) */}
        {icon && type !== 'textarea' && type !== 'select' && (
          <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none z-10">
            {icon}
          </div>
        )}

        {/* Render appropriate input type */}
        {type === 'textarea' ? (
          <textarea
            ref={textareaRef}
            {...commonTextareaProps}
            rows={rows}
            className={`${baseInputClasses} form-textarea`}
          />
        ) : type === 'select' ? (
          <select
            ref={selectRef}
            {...commonSelectProps}
            className={`${baseInputClasses} form-select`}
          >
            {placeholder && (
              <option value="" disabled>
                {placeholder}
              </option>
            )}
            {options.map((option) => (
              <option
                key={option.value}
                value={option.value}
                disabled={option.disabled}
              >
                {option.label}
              </option>
            ))}
          </select>
        ) : (
          <input
            ref={inputRef}
            {...commonInputProps}
            type={type}
            className={baseInputClasses}
          />
        )}
      </div>

      {/* Error message */}
      {error && (
        <div
          id={`${id}-error`}
          className="form-error-message"
          role="alert"
        >
          <AlertCircle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {/* Helper text */}
      {helperText && !error && (
        <p id={`${id}-helper`} className="form-helper-text">
          {helperText}
        </p>
      )}
    </div>
  );
};

/**
 * Usage Examples:
 *
 * // Standard text input with icon
 * <FormField
 *   id="email"
 *   label="Email Address"
 *   type="email"
 *   value={email}
 *   onChange={(e) => setEmail(e.target.value)}
 *   icon={<Mail className="w-5 h-5" />}
 *   required
 * />
 *
 * // Textarea
 * <FormField
 *   id="description"
 *   label="Description"
 *   type="textarea"
 *   value={description}
 *   onChange={(e) => setDescription(e.target.value)}
 *   rows={6}
 *   helperText="Describe your project in detail"
 * />
 *
 * // Select dropdown
 * <FormField
 *   id="plan"
 *   label="Select Plan"
 *   type="select"
 *   value={plan}
 *   onChange={(e) => setPlan(e.target.value)}
 *   options={[
 *     { value: 'free', label: 'Free Plan' },
 *     { value: 'pro', label: 'Pro Plan' },
 *     { value: 'enterprise', label: 'Enterprise Plan' },
 *   ]}
 *   required
 * />
 *
 * // Input with error state
 * <FormField
 *   id="password"
 *   label="Password"
 *   type="password"
 *   value={password}
 *   onChange={(e) => setPassword(e.target.value)}
 *   error="Password must be at least 8 characters"
 *   required
 * />
 */
