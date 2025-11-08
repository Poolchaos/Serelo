/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useState } from 'react';

interface AuthFormFieldProps {
  id: string;
  label: string;
  type: 'text' | 'email' | 'password';
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onBlur?: (e: React.FocusEvent<HTMLInputElement>) => void;
  error?: string;
  placeholder?: string;
  required?: boolean;
  disabled?: boolean;
  autoComplete?: string;
  icon?: React.ReactNode;
  helperText?: string;
  name?: string;
}

/**
 * AuthFormField Component
 *
 * Reusable, accessible form input component with validation states.
 * Provides consistent styling, error handling, and accessibility features.
 *
 * Features:
 * - Full ARIA support (labels, descriptions, error announcements)
 * - Visual validation states (error highlighting)
 * - Optional icon prefix
 * - Helper text or error messages
 * - Focus management with visual feedback
 * - Keyboard accessible
 * - Responsive touch targets (min 48px height)
 *
 * Accessibility:
 * - Proper label association (htmlFor + id)
 * - ARIA attributes (aria-invalid, aria-describedby)
 * - Required field indicators
 * - Error icons for visual + semantic meaning
 * - Focus visible states
 *
 * @param id - Unique identifier (required for accessibility)
 * @param label - Field label text
 * @param type - Input type (text, email, password)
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
 */
export const AuthFormField: React.FC<AuthFormFieldProps> = ({
  id,
  label,
  type,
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
  name
}) => {
  const [focused, setFocused] = useState(false);
  const inputRef = React.useRef<HTMLInputElement>(null);

  // Check if field is invalid (either custom error or HTML5 validation)
  const isInvalid = error || (inputRef.current && !inputRef.current.validity.valid);

  return (
    <div className="space-y-2">
      {/* Label */}
      <label
        id={`${id}-label`}
        htmlFor={id}
        className="block text-sm font-semibold text-gray-700"
      >
        {label}
        {required && <span className="text-red-500 ml-1" aria-label="required">*</span>}
      </label>

      {/* Input container */}
      <div className="relative">
        {/* Icon */}
        {icon && (
          <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none">
            {icon}
          </div>
        )}

        {/* Input field */}
        <input
          ref={inputRef}
          id={id}
          name={name || id}
          type={type}
          value={value}
          onChange={onChange}
          onBlur={(e) => {
            setFocused(false);
            onBlur?.(e);
          }}
          onFocus={() => setFocused(true)}
          onInvalid={() => {
            // Force re-render when HTML5 validation fails
            setFocused((prev) => !prev);
            setTimeout(() => setFocused((prev) => !prev), 0);
          }}
          disabled={disabled}
          required={required}
          autoComplete={autoComplete}
          placeholder={placeholder}
          aria-invalid={isInvalid ? 'true' : 'false'}
          aria-labelledby={`${id}-label`}
          aria-describedby={error ? `${id}-error` : helperText ? `${id}-helper` : undefined}
          className={`
            w-full px-3 py-3 min-h-[48px]
            border rounded-lg
            focus:outline-none focus:ring-2
            transition-all duration-200
            disabled:bg-gray-100 disabled:cursor-not-allowed
            ${icon ? 'pl-10' : ''}
            ${error
              ? 'border-red-500 focus:ring-red-500 focus:border-red-500'
              : 'border-gray-300 focus:ring-brand-artemis focus:border-brand-artemis'
            }
            ${focused && !error ? 'ring-2 ring-brand-artemis/20 shadow-sm' : ''}
          `}
        />
      </div>

      {/* Error message */}
      {error && (
        <div
          id={`${id}-error`}
          className="text-sm text-red-600 flex items-center gap-1.5"
          role="alert"
        >
          <svg
            className="w-4 h-4 flex-shrink-0"
            fill="currentColor"
            viewBox="0 0 20 20"
            aria-hidden="true"
          >
            <path
              fillRule="evenodd"
              d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
              clipRule="evenodd"
            />
          </svg>
          <span>{error}</span>
        </div>
      )}

      {/* Helper text */}
      {helperText && !error && (
        <p id={`${id}-helper`} className="text-sm text-gray-500">
          {helperText}
        </p>
      )}
    </div>
  );
};
