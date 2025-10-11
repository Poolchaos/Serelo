import React from 'react';
import { AnalyticsDashboard } from '../components/AnalyticsDashboard';
import { AppLayout, PageHeader } from '../components/accessibility';
import { useAuditLogger } from '../hooks/useAuditLogger';

export const AnalyticsPage: React.FC = () => {
  const { logPageView } = useAuditLogger();

  React.useEffect(() => {
    logPageView('/analytics');
  }, [logPageView]);

  return (
    <AppLayout>
      <PageHeader
        title="Analytics & Audit Logs"
        description="Monitor system activity, user interactions, and performance metrics."
      />

      <AnalyticsDashboard
        showRealTime={true}
        maxEvents={1000}
      />
    </AppLayout>
  );
};