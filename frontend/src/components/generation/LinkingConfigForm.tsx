/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * LinkingConfigForm Component
 *
 * Form for configuring automatic internal and external link insertion
 * during post generation.
 */

import React from 'react';
import { AccessibleCheckbox } from '../AccessibleForm';
import { Link as LinkIcon, AlertCircle, ExternalLink, FileText, Lightbulb, AlertTriangle } from 'lucide-react';

export interface LinkingConfig {
  enableInternalLinking: boolean;
  enableExternalLinking: boolean;
  internalLinksPerK: { min: number; max: number };
  externalLinksPerK: { min: number; max: number };
}

interface LinkingConfigFormProps {
  config: LinkingConfig;
  onChange: (config: LinkingConfig) => void;
  disabled?: boolean;
  availablePostsCount?: number; // Number of published posts for internal linking
  hasExternalLinks?: boolean; // Whether project has external URLs configured
}

export const LinkingConfigForm: React.FC<LinkingConfigFormProps> = ({
  config,
  onChange,
  disabled = false,
  availablePostsCount = 0,
  hasExternalLinks = false,
}) => {
  const hasNoLinks = availablePostsCount === 0 && !hasExternalLinks;

  const handleCheckboxChange = (field: 'enableInternalLinking' | 'enableExternalLinking') => {
    onChange({
      ...config,
      [field]: !config[field],
    });
  };

  const handleDensityChange = (
    type: 'internal' | 'external',
    bound: 'min' | 'max',
    value: number
  ) => {
    const field = type === 'internal' ? 'internalLinksPerK' : 'externalLinksPerK';
    const currentConfig = config[field];

    // Validate: min cannot be greater than max
    let newMin = bound === 'min' ? value : currentConfig.min;
    let newMax = bound === 'max' ? value : currentConfig.max;

    // Enforce min <= max
    if (newMin > newMax) {
      if (bound === 'min') {
        newMax = newMin;
      } else {
        newMin = newMax;
      }
    }

    onChange({
      ...config,
      [field]: { min: newMin, max: newMax },
    });
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center gap-2">
        <LinkIcon className="w-5 h-5 text-blue-600" />
        <h3 className="text-lg font-semibold text-gray-900">Automatic Linking</h3>
      </div>

      <p className="text-sm text-gray-600">
        Automatically insert internal and external links during post generation based on your Link Library.
      </p>

      {/* Empty State Warning */}
      {hasNoLinks && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 flex gap-3">
          <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <h4 className="text-sm font-semibold text-amber-900 mb-1">
              No links available yet
            </h4>
            <p className="text-sm text-amber-800 mb-3">
              Your Link Library is empty. To enable automatic link insertion, you need to add content to your Link Library:
            </p>
            <ul className="space-y-2 text-sm text-amber-800">
              <li className="flex items-start gap-2">
                <FileText className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <span>
                  <strong>Add internal links</strong> - Go to the <strong>Links</strong> tab to add your posts with full URLs (e.g., "/blog/api-security-guide") and anchor text variations.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <ExternalLink className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <span>
                  <strong>Add external links</strong> - Add trusted external resources with their URLs and relevant anchor texts in the <strong>Links</strong> tab.
                </span>
              </li>
            </ul>
            <p className="text-xs text-amber-700 mt-3 flex items-start gap-2">
              <Lightbulb className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span><strong>Tip:</strong> Each link in your library needs a full URL (not just a slug), a descriptive name, and anchor text variations for matching.</span>
            </p>
          </div>
        </div>
      )}

      {/* Show status for available links */}
      {!hasNoLinks && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm">
          <div className="flex items-center gap-2 text-blue-900">
            <LinkIcon className="w-4 h-4" />
            <span className="font-medium">Link Library Status:</span>
          </div>
          <div className="mt-2 flex gap-4 text-blue-800">
            {availablePostsCount > 0 && (
              <span className="flex items-center gap-1.5">
                <FileText className="w-4 h-4" />
                <strong>{availablePostsCount}</strong> {availablePostsCount === 1 ? 'link' : 'links'} in your Link Library
              </span>
            )}
            {hasExternalLinks && (
              <span className="flex items-center gap-1.5">
                <ExternalLink className="w-4 h-4" />
                External links configured
              </span>
            )}
          </div>
        </div>
      )}

      {/* Enable/Disable Checkboxes */}
      <div className="space-y-3">
        <AccessibleCheckbox
          label="Enable Internal Linking"
          checked={config.enableInternalLinking}
          onChange={() => handleCheckboxChange('enableInternalLinking')}
          disabled={disabled}
          helpText="Insert links to your own content from the Link Library"
        />

        <AccessibleCheckbox
          label="Enable External Linking"
          checked={config.enableExternalLinking}
          onChange={() => handleCheckboxChange('enableExternalLinking')}
          disabled={disabled}
          helpText="Insert links to external trusted sources"
        />
      </div>

      {/* Density Controls - Internal Links */}
      {config.enableInternalLinking && (
        <div className="space-y-2 pl-6 border-l-2 border-blue-200">
          <label className="block text-sm font-medium text-gray-700">
            Internal Links Density (per 1000 words)
          </label>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="internal-min" className="block text-xs text-gray-600 mb-1">
                Minimum: {config.internalLinksPerK.min}
              </label>
              <input
                id="internal-min"
                type="range"
                min="0"
                max="10"
                step="1"
                value={config.internalLinksPerK.min}
                onChange={(e) => handleDensityChange('internal', 'min', parseInt(e.target.value))}
                disabled={disabled}
                className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
              />
            </div>

            <div>
              <label htmlFor="internal-max" className="block text-xs text-gray-600 mb-1">
                Maximum: {config.internalLinksPerK.max}
              </label>
              <input
                id="internal-max"
                type="range"
                min="0"
                max="10"
                step="1"
                value={config.internalLinksPerK.max}
                onChange={(e) => handleDensityChange('internal', 'max', parseInt(e.target.value))}
                disabled={disabled}
                className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
              />
            </div>
          </div>

          <p className="text-xs text-gray-500 mt-1">
            Recommended: 2-4 internal links per 1000 words
          </p>
        </div>
      )}

      {/* Density Controls - External Links */}
      {config.enableExternalLinking && (
        <div className="space-y-2 pl-6 border-l-2 border-green-200">
          <label className="block text-sm font-medium text-gray-700">
            External Links Density (per 1000 words)
          </label>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="external-min" className="block text-xs text-gray-600 mb-1">
                Minimum: {config.externalLinksPerK.min}
              </label>
              <input
                id="external-min"
                type="range"
                min="0"
                max="10"
                step="1"
                value={config.externalLinksPerK.min}
                onChange={(e) => handleDensityChange('external', 'min', parseInt(e.target.value))}
                disabled={disabled}
                className="w-full h-2 bg-green-200 rounded-lg appearance-none cursor-pointer accent-green-600"
              />
            </div>

            <div>
              <label htmlFor="external-max" className="block text-xs text-gray-600 mb-1">
                Maximum: {config.externalLinksPerK.max}
              </label>
              <input
                id="external-max"
                type="range"
                min="0"
                max="10"
                step="1"
                value={config.externalLinksPerK.max}
                onChange={(e) => handleDensityChange('external', 'max', parseInt(e.target.value))}
                disabled={disabled}
                className="w-full h-2 bg-green-200 rounded-lg appearance-none cursor-pointer accent-green-600"
              />
            </div>
          </div>

          <p className="text-xs text-gray-500 mt-1">
            Recommended: 1-2 external links per 1000 words
          </p>
        </div>
      )}

      {/* Info Box */}
      {!config.enableInternalLinking && !config.enableExternalLinking && (
        <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
          <p className="text-sm text-yellow-800 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
            <span>All linking is currently disabled. Enable at least one type to add links automatically.</span>
          </p>
        </div>
      )}
    </div>
  );
};

export default LinkingConfigForm;
