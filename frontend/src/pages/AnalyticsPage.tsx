/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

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
        title="Usage Analytics"
        description="Track your content generation usage, quotas, and projections."
      />

      <AnalyticsDashboard />
    </AppLayout>
  );
};