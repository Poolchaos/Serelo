/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';

interface PasswordStrengthMeterProps {
  password: string;
  email?: string;
  showRequirements?: boolean;
}

interface StrengthResult {
  score: number; // 0-6
  label: 'Very Weak' | 'Weak' | 'Fair' | 'Good' | 'Strong' | 'Very Strong';
  color: string;
  textColor: string;
  percentage: number;
  checks: {
    length: boolean;
    hasUpper: boolean;
    hasLower: boolean;
    hasNumber: boolean;
    hasSpecial: boolean;
    noEmail: boolean;
  };
}

/**
 * Calculate password strength based on multiple criteria
 *
 * Scoring system:
 * - Length >= 12 chars: +1 point
 * - Uppercase letter: +1 point
 * - Lowercase letter: +1 point
 * - Number: +1 point
 * - Special character: +1 point
 * - Not similar to email: +1 point
 *
 * Total: 0-6 points
 */
const calculateStrength = (password: string, email?: string): StrengthResult => {
  const checks = {
    length: password.length >= 12,
    hasUpper: /[A-Z]/.test(password),
    hasLower: /[a-z]/.test(password),
    hasNumber: /\d/.test(password),
    hasSpecial: /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?]/.test(password),
    noEmail: !email || !password.toLowerCase().includes(email.split('@')[0].toLowerCase())
  };

  const score = Object.values(checks).filter(Boolean).length;
  const percentage = (score / 6) * 100;

  const labels: Array<StrengthResult['label']> = [
    'Very Weak', 'Very Weak', 'Weak', 'Fair', 'Good', 'Strong', 'Very Strong'
  ];

  const colors = [
    'bg-red-500', 'bg-red-500', 'bg-orange-500', 'bg-yellow-500',
    'bg-green-400', 'bg-green-500', 'bg-green-600'
  ];

  const textColors = [
    'text-red-600', 'text-red-600', 'text-orange-600', 'text-yellow-600',
    'text-green-600', 'text-green-600', 'text-green-700'
  ];

  return {
    score,
    label: labels[score],
    color: colors[score],
    textColor: textColors[score],
    percentage,
    checks
  };
};

/**
 * PasswordStrengthMeter Component
 *
 * Real-time password strength visualization with requirement checklist.
 * Helps users create secure passwords by providing immediate feedback.
 *
 * Features:
 * - Real-time strength calculation
 * - Visual progress bar with color coding
 * - Detailed requirements checklist
 * - Email similarity detection
 * - Smooth animations
 * - Accessible labels and colors
 *
 * Strength Levels:
 * - Very Weak (0-1): Red
 * - Weak (2): Orange
 * - Fair (3): Yellow
 * - Good (4): Light Green
 * - Strong (5): Green
 * - Very Strong (6): Dark Green
 *
 * @param password - Current password value
 * @param email - User's email (for similarity check)
 * @param showRequirements - Display detailed requirements checklist
 */
export const PasswordStrengthMeter: React.FC<PasswordStrengthMeterProps> = ({
  password,
  email,
  showRequirements = true
}) => {
  // Don't show meter if password is empty
  if (!password) return null;

  const strength = calculateStrength(password, email);

  return (
    <div className="space-y-3 mt-2">
      {/* Strength bar */}
      <div className="space-y-1">
        <div className="flex justify-between items-center text-xs">
          <span className="text-gray-600 font-medium">Password Strength:</span>
          <span className={`font-semibold ${strength.textColor}`}>
            {strength.label}
          </span>
        </div>

        {/* Progress bar */}
        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className={`h-full ${strength.color} transition-all duration-300 ease-out`}
            style={{ width: `${strength.percentage}%` }}
            role="progressbar"
            aria-valuenow={strength.score}
            aria-valuemin={0}
            aria-valuemax={6}
            aria-label={`Password strength: ${strength.label}`}
          />
        </div>
      </div>

      {/* Requirements checklist */}
      {showRequirements && (
        <div className="bg-gray-50 rounded-lg p-3 space-y-1.5 text-xs">
          <p className="font-semibold text-gray-700 mb-2">Requirements:</p>
          <RequirementItem met={strength.checks.length} text="At least 12 characters" />
          <RequirementItem met={strength.checks.hasUpper} text="One uppercase letter (A-Z)" />
          <RequirementItem met={strength.checks.hasLower} text="One lowercase letter (a-z)" />
          <RequirementItem met={strength.checks.hasNumber} text="One number (0-9)" />
          <RequirementItem met={strength.checks.hasSpecial} text="One special character (!@#$%...)" />
          {email && <RequirementItem met={strength.checks.noEmail} text="Not similar to email" />}
        </div>
      )}
    </div>
  );
};

/**
 * RequirementItem Sub-component
 *
 * Individual requirement with check/cross icon
 */
interface RequirementItemProps {
  met: boolean;
  text: string;
}

const RequirementItem: React.FC<RequirementItemProps> = ({ met, text }) => (
  <div className="flex items-center gap-2">
    {met ? (
      <svg
        className="w-4 h-4 text-green-600 flex-shrink-0"
        fill="currentColor"
        viewBox="0 0 20 20"
        aria-hidden="true"
      >
        <path
          fillRule="evenodd"
          d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
          clipRule="evenodd"
        />
      </svg>
    ) : (
      <svg
        className="w-4 h-4 text-gray-400 flex-shrink-0"
        fill="currentColor"
        viewBox="0 0 20 20"
        aria-hidden="true"
      >
        <path
          fillRule="evenodd"
          d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
          clipRule="evenodd"
        />
      </svg>
    )}
    <span className={met ? 'text-gray-700' : 'text-gray-500'}>{text}</span>
  </div>
);
