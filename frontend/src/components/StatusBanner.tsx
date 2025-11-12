import React, { useEffect, useState } from 'react';
import { AlertCircle, X } from 'lucide-react';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'StatusBanner' });

interface ServiceStatus {
  status: 'operational' | 'degraded' | 'major_outage' | 'unknown';
  message?: string;
  since?: string;
}

interface SystemStatus {
  services: {
    openai: ServiceStatus;
    database: ServiceStatus;
    redis: ServiceStatus;
  };
}

export const StatusBanner: React.FC = () => {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [visible, setVisible] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    // Poll status API every 30 seconds
    const pollStatus = async () => {
      try {
        const response = await fetch('/api/v1/status');
        if (!response.ok) {
          log.error('Failed to fetch system status', { status: response.statusText });
          return;
        }

        const data: SystemStatus = await response.json();
        setStatus(data);

        // Show banner if any service is degraded
        const hasIssues = Object.values(data.services).some(
          (service) => service.status !== 'operational'
        );

        // Only show if there are issues AND user hasn't dismissed
        setVisible(hasIssues && !dismissed);
      } catch (error) {
        log.error('Failed to fetch system status', { error });
      }
    };

    pollStatus(); // Initial check
    const interval = setInterval(pollStatus, 30000); // Every 30 seconds

    return () => clearInterval(interval);
  }, [dismissed]);

  const handleDismiss = () => {
    setDismissed(true);
    setVisible(false);
  };

  if (!visible || !status) {
    return null;
  }

  // Determine banner severity and styling
  const openaiStatus = status.services.openai.status;
  const isOpenAIDegraded = openaiStatus !== 'operational';

  // Use OpenAI status as primary indicator (most critical for content generation)
  const severity = openaiStatus === 'major_outage' ? 'critical' : 'warning';

  const styles = {
    warning: {
      bg: 'bg-amber-50 border-amber-200',
      text: 'text-amber-900',
      icon: 'text-amber-600',
      button: 'text-amber-700 hover:text-amber-900',
    },
    critical: {
      bg: 'bg-red-50 border-red-200',
      text: 'text-red-900',
      icon: 'text-red-600',
      button: 'text-red-700 hover:text-red-900',
    },
  };

  const currentStyle = styles[severity];

  return (
    <div className={`${currentStyle.bg} border-b px-4 py-3`}>
      <div className="max-w-7xl mx-auto flex items-start gap-3">
        <AlertCircle className={`${currentStyle.icon} mt-0.5 flex-shrink-0`} size={20} />
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1">
              <p className={`text-sm font-medium ${currentStyle.text}`}>
                {isOpenAIDegraded ? (
                  status.services.openai.message || 'Service experiencing issues'
                ) : (
                  'Some services are experiencing issues'
                )}
              </p>
              <p className={`text-xs ${currentStyle.text} mt-1 opacity-80`}>
                {isOpenAIDegraded ? (
                  <>
                    Your content generation requests are being queued and will process automatically
                    when service is restored. No action required.
                  </>
                ) : (
                  <>
                    We're monitoring the situation. Your content generation may experience delays.
                  </>
                )}
              </p>
            </div>
            <button
              onClick={handleDismiss}
              className={`${currentStyle.button} flex-shrink-0 p-1 rounded hover:bg-black/5 transition-colors`}
              aria-label="Dismiss banner"
            >
              <X size={18} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
