/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * GenerationLoader Component
 *
 * Reusable loading modal for post generation and regeneration.
 * Shows progress, elapsed time, status messages, and cancellation option.
 */

import React, { useEffect, useState } from 'react';
import { Loader2, AlertCircle, X } from 'lucide-react';

interface GenerationLoaderProps {
  isOpen: boolean;
  progress: number;
  message: string;
  startTime: Date | null;
  onCancel?: () => void;
  title?: string;
  subtitle?: string;
  showCancelButton?: boolean;
  preventNavigation?: boolean;
}

export const GenerationLoader: React.FC<GenerationLoaderProps> = ({
  isOpen,
  progress,
  message,
  startTime,
  onCancel,
  title = 'Generating Post',
  subtitle = 'This may take a few minutes',
  showCancelButton = true,
  preventNavigation = true,
}) => {
  const [elapsedTime, setElapsedTime] = useState('0:00');

  // Update elapsed time every second
  useEffect(() => {
    if (!isOpen || !startTime) return;

    const interval = setInterval(() => {
      const now = new Date();
      const diff = Math.floor((now.getTime() - startTime.getTime()) / 1000);
      const minutes = Math.floor(diff / 60);
      const seconds = diff % 60;
      setElapsedTime(`${minutes}:${seconds.toString().padStart(2, '0')}`);
    }, 1000);

    return () => clearInterval(interval);
  }, [isOpen, startTime]);

  // Prevent scrolling when modal is open
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
    };
  }, [isOpen]);

  // Warn user before leaving page
  useEffect(() => {
    if (!isOpen || !preventNavigation) return;

    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = 'Generation in progress. Are you sure you want to leave?';
      return e.returnValue;
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isOpen, preventNavigation]);

  if (!isOpen) return null;

  return (
    <>
      {/* Full-screen backdrop - not dismissible */}
      <div className="fixed inset-0 bg-black/70 z-50 backdrop-blur-sm" />

      {/* Modal Content */}
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none">
        <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl max-w-lg w-full p-8 pointer-events-auto">
          {/* Header */}
          <div className="flex items-start justify-between mb-6">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-blue-100 dark:bg-blue-900/30 rounded-full">
                <Loader2 className="w-8 h-8 text-blue-600 dark:text-blue-400 animate-spin" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white">{title}</h2>
                <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">{subtitle}</p>
              </div>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="mb-6">
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Progress</span>
              <span className="text-sm font-semibold text-blue-600 dark:text-blue-400">{Math.round(progress)}%</span>
            </div>
            <div className="w-full h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-500 to-blue-600 dark:from-blue-400 dark:to-blue-500 transition-all duration-500 ease-out rounded-full"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {/* Status Message */}
          <div className="mb-6 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-100 dark:border-blue-800">
            <p className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed">
              {message || 'Preparing generation...'}
            </p>
          </div>

          {/* Elapsed Time */}
          <div className="flex items-center justify-center gap-2 mb-6 text-sm text-gray-500 dark:text-gray-400">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>Elapsed time: {elapsedTime}</span>
          </div>

          {/* Warning Notice */}
          {preventNavigation && (
            <div className="mb-6 p-4 bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg">
              <div className="flex gap-3">
                <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                <div className="text-sm text-amber-800 dark:text-amber-200">
                  <p className="font-semibold mb-1">Please do not navigate away</p>
                  <p>Refreshing or closing this page will interrupt the generation process.</p>
                </div>
              </div>
            </div>
          )}

          {/* Cancel Button */}
          {showCancelButton && onCancel && (
            <button
              onClick={onCancel}
              className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 border-2 border-gray-300 dark:border-gray-600 rounded-lg font-semibold hover:bg-gray-50 dark:hover:bg-gray-600 hover:border-gray-400 dark:hover:border-gray-500 transition-all"
            >
              <X className="w-5 h-5" />
              Cancel Generation
            </button>
          )}

          {/* Footer Note */}
          <p className="text-xs text-center text-gray-500 dark:text-gray-400 mt-4">
            Your post will be ready shortly
          </p>
        </div>
      </div>
    </>
  );
};
