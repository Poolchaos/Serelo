/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { forwardRef, useId } from 'react';
import { useAriaAttributes } from '../hooks/useAccessibility';

export interface AccessibleInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  helpText?: string;
  required?: boolean;
  hideLabel?: boolean;
}

export const AccessibleInput = forwardRef<HTMLInputElement, AccessibleInputProps>(
  ({ label, error, helpText, required, hideLabel, className, ...props }, ref) => {
    const inputId = useId();
    const errorId = useId();
    const helpId = useId();
    const { createAriaProps } = useAriaAttributes();

    const describedBy = [
      helpText ? helpId : null,
      error ? errorId : null,
    ].filter(Boolean).join(' ');

    const ariaProps = createAriaProps({
      required,
      invalid: !!error,
      describedBy: describedBy || undefined,
    });

    return (
      <div className="space-y-1">
        <label
          htmlFor={inputId}
          className={`block text-sm font-medium text-gray-700 ${
            hideLabel ? 'sr-only' : ''
          } ${required ? "after:content-['*'] after:text-red-500 after:ml-1" : ''}`}
        >
          {label}
        </label>

        {helpText && (
          <p id={helpId} className="text-sm text-gray-600">
            {helpText}
          </p>
        )}

        <input
          ref={ref}
          id={inputId}
          className={`
            block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm
            focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500
            disabled:bg-gray-50 disabled:text-gray-500 disabled:cursor-not-allowed
            ${error ? 'border-red-500 focus:ring-red-500 focus:border-red-500' : ''}
            ${className || ''}
          `}
          {...ariaProps}
          {...props}
        />

        {error && (
          <p id={errorId} className="text-sm text-red-600" role="alert">
            {error}
          </p>
        )}
      </div>
    );
  }
);

AccessibleInput.displayName = 'AccessibleInput';

export interface AccessibleTextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  error?: string;
  helpText?: string;
  required?: boolean;
  hideLabel?: boolean;
}

export const AccessibleTextarea = forwardRef<HTMLTextAreaElement, AccessibleTextareaProps>(
  ({ label, error, helpText, required, hideLabel, className, ...props }, ref) => {
    const textareaId = useId();
    const errorId = useId();
    const helpId = useId();
    const { createAriaProps } = useAriaAttributes();

    const describedBy = [
      helpText ? helpId : null,
      error ? errorId : null,
    ].filter(Boolean).join(' ');

    const ariaProps = createAriaProps({
      required,
      invalid: !!error,
      describedBy: describedBy || undefined,
    });

    return (
      <div className="space-y-1">
        <label
          htmlFor={textareaId}
          className={`block text-sm font-medium text-gray-700 ${
            hideLabel ? 'sr-only' : ''
          } ${required ? "after:content-['*'] after:text-red-500 after:ml-1" : ''}`}
        >
          {label}
        </label>

        {helpText && (
          <p id={helpId} className="text-sm text-gray-600">
            {helpText}
          </p>
        )}

        <textarea
          ref={ref}
          id={textareaId}
          className={`
            block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm
            focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500
            disabled:bg-gray-50 disabled:text-gray-500 disabled:cursor-not-allowed
            ${error ? 'border-red-500 focus:ring-red-500 focus:border-red-500' : ''}
            ${className || ''}
          `}
          {...ariaProps}
          {...props}
        />

        {error && (
          <p id={errorId} className="text-sm text-red-600" role="alert">
            {error}
          </p>
        )}
      </div>
    );
  }
);

AccessibleTextarea.displayName = 'AccessibleTextarea';

export interface AccessibleSelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  error?: string;
  helpText?: string;
  required?: boolean;
  hideLabel?: boolean;
  options: { value: string; label: string; disabled?: boolean }[];
  placeholder?: string;
}

export const AccessibleSelect = forwardRef<HTMLSelectElement, AccessibleSelectProps>(
  ({ label, error, helpText, required, hideLabel, options, placeholder, className, ...props }, ref) => {
    const selectId = useId();
    const errorId = useId();
    const helpId = useId();
    const { createAriaProps } = useAriaAttributes();

    const describedBy = [
      helpText ? helpId : null,
      error ? errorId : null,
    ].filter(Boolean).join(' ');

    const ariaProps = createAriaProps({
      required,
      invalid: !!error,
      describedBy: describedBy || undefined,
    });

    return (
      <div className="space-y-1">
        <label
          htmlFor={selectId}
          className={`block text-sm font-medium text-gray-700 ${
            hideLabel ? 'sr-only' : ''
          } ${required ? "after:content-['*'] after:text-red-500 after:ml-1" : ''}`}
        >
          {label}
        </label>

        {helpText && (
          <p id={helpId} className="text-sm text-gray-600">
            {helpText}
          </p>
        )}

        <select
          ref={ref}
          id={selectId}
          className={`
            block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm
            focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500
            disabled:bg-gray-50 disabled:text-gray-500 disabled:cursor-not-allowed
            ${error ? 'border-red-500 focus:ring-red-500 focus:border-red-500' : ''}
            ${className || ''}
          `}
          {...ariaProps}
          {...props}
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

        {error && (
          <p id={errorId} className="text-sm text-red-600" role="alert">
            {error}
          </p>
        )}
      </div>
    );
  }
);

AccessibleSelect.displayName = 'AccessibleSelect';

export interface AccessibleCheckboxProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: string;
  error?: string;
  helpText?: string;
  required?: boolean;
}

export const AccessibleCheckbox = forwardRef<HTMLInputElement, AccessibleCheckboxProps>(
  ({ label, error, helpText, required, className, ...props }, ref) => {
    const checkboxId = useId();
    const errorId = useId();
    const helpId = useId();
    const { createAriaProps } = useAriaAttributes();

    const describedBy = [
      helpText ? helpId : null,
      error ? errorId : null,
    ].filter(Boolean).join(' ');

    const ariaProps = createAriaProps({
      required,
      invalid: !!error,
      describedBy: describedBy || undefined,
    });

    return (
      <div className="space-y-1">
        <div className="flex items-start">
          <input
            ref={ref}
            id={checkboxId}
            type="checkbox"
            className={`
              h-4 w-4 text-blue-600 border-gray-300 rounded
              focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
              disabled:opacity-50 disabled:cursor-not-allowed
              ${error ? 'border-red-500' : ''}
              ${className || ''}
            `}
            {...ariaProps}
            {...props}
          />
          <label
            htmlFor={checkboxId}
            className={`ml-2 block text-sm text-gray-700 ${
              required ? "after:content-['*'] after:text-red-500 after:ml-1" : ''
            }`}
          >
            {label}
          </label>
        </div>

        {helpText && (
          <p id={helpId} className="text-sm text-gray-600 ml-6">
            {helpText}
          </p>
        )}

        {error && (
          <p id={errorId} className="text-sm text-red-600 ml-6" role="alert">
            {error}
          </p>
        )}
      </div>
    );
  }
);

AccessibleCheckbox.displayName = 'AccessibleCheckbox';

export interface AccessibleRadioGroupProps {
  label: string;
  name: string;
  options: { value: string; label: string; disabled?: boolean }[];
  value?: string;
  onChange?: (value: string) => void;
  error?: string;
  helpText?: string;
  required?: boolean;
  orientation?: 'horizontal' | 'vertical';
}

export const AccessibleRadioGroup: React.FC<AccessibleRadioGroupProps> = ({
  label,
  name,
  options,
  value,
  onChange,
  error,
  helpText,
  required,
  orientation = 'vertical',
}) => {
  const groupId = useId();
  const errorId = useId();
  const helpId = useId();
  const { createAriaProps } = useAriaAttributes();

  const describedBy = [
    helpText ? helpId : null,
    error ? errorId : null,
  ].filter(Boolean).join(' ');

  const groupAriaProps = createAriaProps({
    required,
    invalid: !!error,
    describedBy: describedBy || undefined,
  });

  return (
    <fieldset className="space-y-2">
      <legend
        className={`block text-sm font-medium text-gray-700 ${
          required ? "after:content-['*'] after:text-red-500 after:ml-1" : ''
        }`}
      >
        {label}
      </legend>

      {helpText && (
        <p id={helpId} className="text-sm text-gray-600">
          {helpText}
        </p>
      )}

      <div
        role="radiogroup"
        className={`space-${orientation === 'vertical' ? 'y' : 'x'}-2 ${
          orientation === 'horizontal' ? 'flex flex-wrap' : ''
        }`}
        {...groupAriaProps}
      >
        {options.map((option) => {
          const optionId = `${groupId}-${option.value}`;
          return (
            <div key={option.value} className="flex items-center">
              <input
                id={optionId}
                name={name}
                type="radio"
                value={option.value}
                checked={value === option.value}
                onChange={(e) => onChange?.(e.target.value)}
                disabled={option.disabled}
                className={`
                  h-4 w-4 text-blue-600 border-gray-300
                  focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
                  disabled:opacity-50 disabled:cursor-not-allowed
                  ${error ? 'border-red-500' : ''}
                `}
              />
              <label
                htmlFor={optionId}
                className={`ml-2 block text-sm text-gray-700 ${
                  option.disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
                }`}
              >
                {option.label}
              </label>
            </div>
          );
        })}
      </div>

      {error && (
        <p id={errorId} className="text-sm text-red-600" role="alert">
          {error}
        </p>
      )}
    </fieldset>
  );
};