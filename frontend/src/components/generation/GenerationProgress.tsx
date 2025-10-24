/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * GenerationProgress Component
 *
 * Enhanced progress visualization for post generation with:
 * - Stage indicators (Outline → Drafting → Metadata)
 * - Progress ring/circle visualization
 * - Estimated time remaining
 * - Cancel generation button
 * - Detailed status messages
 */

import { useState, useEffect } from 'react';
import {
  Loader2,
  CheckCircle,
  Circle,
  X,
  Clock,
  FileText,
  Sparkles,
  AlertCircle
} from 'lucide-react';

interface GenerationProgressProps {
  progress: number; // 0-100
  message: string;
  onCancel?: () => void;
  startTime?: Date;
}

type Stage = {
  name: string;
  icon: typeof FileText;
  range: [number, number]; // Progress range for this stage
  description: string;
};

const STAGES: Stage[] = [
  {
    name: 'Outline',
    icon: FileText,
    range: [0, 30],
    description: 'Creating content structure'
  },
  {
    name: 'Drafting',
    icon: Sparkles,
    range: [30, 80],
    description: 'Writing sections'
  },
  {
    name: 'Metadata',
    icon: CheckCircle,
    range: [80, 100],
    description: 'Generating SEO data'
  }
];

export function GenerationProgress({
  progress,
  message,
  onCancel,
  startTime = new Date()
}: GenerationProgressProps) {
  const [elapsedTime, setElapsedTime] = useState(0);
  const [estimatedRemaining, setEstimatedRemaining] = useState<number | null>(null);

  // Update elapsed time every second
  useEffect(() => {
    const interval = setInterval(() => {
      const elapsed = Math.floor((Date.now() - startTime.getTime()) / 1000);
      setElapsedTime(elapsed);

      // Estimate remaining time based on progress
      if (progress > 5 && progress < 100) {
        const totalEstimated = (elapsed / progress) * 100;
        const remaining = Math.ceil(totalEstimated - elapsed);
        setEstimatedRemaining(remaining);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [startTime, progress]);

  // Determine current stage
  const getCurrentStage = (): number => {
    for (let i = 0; i < STAGES.length; i++) {
      const [min, max] = STAGES[i].range;
      if (progress >= min && progress < max) {
        return i;
      }
    }
    return STAGES.length - 1;
  };

  const currentStageIndex = getCurrentStage();
  const currentStage = STAGES[currentStageIndex];

  // Calculate stage progress (0-100 within current stage)
  const getStageProgress = (stageIndex: number): number => {
    const stage = STAGES[stageIndex];
    const [min, max] = stage.range;

    if (progress < min) return 0;
    if (progress >= max) return 100;

    return ((progress - min) / (max - min)) * 100;
  };

  const formatTime = (seconds: number): string => {
    if (seconds < 60) return `${seconds}s`;
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}m ${secs}s`;
  };

  // Progress ring calculation
  const circumference = 2 * Math.PI * 54; // radius = 54
  const strokeDashoffset = circumference - (progress / 100) * circumference;

  return (
    <div className="mt-4 p-6 bg-gradient-to-br from-blue-50 to-indigo-50 border-2 border-blue-200 rounded-xl shadow-lg">
      {/* Header with Cancel */}
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
            <Loader2 className="w-5 h-5 animate-spin text-blue-600" />
            Generating Your Post
          </h3>
          <p className="text-sm text-gray-600 mt-1">
            AI is crafting your content based on your brief
          </p>
        </div>
        {onCancel && (
          <button
            onClick={onCancel}
            className="flex items-center gap-1 px-3 py-1.5 text-sm text-red-600 hover:text-red-700 hover:bg-red-50 rounded-md transition-colors"
            title="Cancel generation"
          >
            <X className="w-4 h-4" />
            Cancel
          </button>
        )}
      </div>

      {/* Main Content: Progress Ring + Stages */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        {/* Left: Progress Ring */}
        <div className="flex flex-col items-center justify-center">
          <div className="relative">
            {/* Background circle */}
            <svg className="transform -rotate-90" width="140" height="140">
              <circle
                cx="70"
                cy="70"
                r="54"
                stroke="#e5e7eb"
                strokeWidth="12"
                fill="none"
              />
              {/* Progress circle */}
              <circle
                cx="70"
                cy="70"
                r="54"
                stroke="#3b82f6"
                strokeWidth="12"
                fill="none"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                className="transition-all duration-300 ease-out"
              />
            </svg>
            {/* Center percentage */}
            <div className="absolute inset-0 flex items-center justify-center">
              <span className="text-3xl font-bold text-gray-900">
                {Math.round(progress)}%
              </span>
            </div>
          </div>

          {/* Time Info */}
          <div className="mt-4 text-center space-y-1">
            <div className="flex items-center justify-center gap-2 text-sm text-gray-600">
              <Clock className="w-4 h-4" />
              <span>Elapsed: {formatTime(elapsedTime)}</span>
            </div>
            {estimatedRemaining !== null && estimatedRemaining > 0 && (
              <div className="text-xs text-gray-500">
                ~{formatTime(estimatedRemaining)} remaining
              </div>
            )}
          </div>
        </div>

        {/* Right: Stage Indicators */}
        <div className="flex flex-col justify-center space-y-4">
          {STAGES.map((stage, index) => {
            const Icon = stage.icon;
            const isActive = index === currentStageIndex;
            const isCompleted = index < currentStageIndex;
            const stageProgress = getStageProgress(index);

            return (
              <div key={stage.name} className="flex items-start gap-3">
                {/* Icon */}
                <div
                  className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center transition-all ${
                    isCompleted
                      ? 'bg-green-500 text-white'
                      : isActive
                      ? 'bg-blue-500 text-white'
                      : 'bg-gray-200 text-gray-400'
                  }`}
                >
                  {isCompleted ? (
                    <CheckCircle className="w-5 h-5" />
                  ) : isActive ? (
                    <Icon className="w-5 h-5 animate-pulse" />
                  ) : (
                    <Circle className="w-5 h-5" />
                  )}
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between mb-1">
                    <span
                      className={`text-sm font-semibold ${
                        isActive ? 'text-blue-900' : isCompleted ? 'text-green-900' : 'text-gray-500'
                      }`}
                    >
                      {stage.name}
                    </span>
                    {isActive && (
                      <span className="text-xs font-medium text-blue-600">
                        {Math.round(stageProgress)}%
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-600">{stage.description}</p>

                  {/* Stage progress bar */}
                  {isActive && (
                    <div className="mt-2 w-full bg-gray-200 rounded-full h-1.5">
                      <div
                        className="bg-blue-500 h-1.5 rounded-full transition-all duration-300"
                        style={{ width: `${stageProgress}%` }}
                      ></div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Current Status Message */}
      <div className="p-4 bg-white rounded-lg border border-blue-200">
        <div className="flex items-start gap-3">
          <div className="flex-shrink-0 mt-0.5">
            {currentStage.icon === Sparkles ? (
              <Sparkles className="w-5 h-5 text-blue-600" />
            ) : currentStage.icon === CheckCircle ? (
              <CheckCircle className="w-5 h-5 text-green-600" />
            ) : (
              <FileText className="w-5 h-5 text-purple-600" />
            )}
          </div>
          <div className="flex-1">
            <p className="text-sm font-medium text-gray-900">
              {currentStage.name} Stage
            </p>
            <p className="text-sm text-gray-600 mt-1">
              {message || currentStage.description}
            </p>
          </div>
        </div>
      </div>

      {/* Info Notice */}
      <div className="mt-4 flex items-start gap-2 text-xs text-gray-500">
        <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
        <p>
          Generation typically takes 30-90 seconds depending on content length.
          You can leave this page and return later - generation continues in the background.
        </p>
      </div>
    </div>
  );
}
