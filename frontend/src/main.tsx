/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import './index.css'
import { csrfService } from './services/csrfService'
import { logger } from './utils/logger'
import { initSentry } from './services/sentry'
import { initPostHog } from './services/analytics'

const log = logger.child({ component: 'main' });

// Initialize Sentry error tracking (before React initialization)
initSentry();

// Initialize PostHog analytics (before React initialization)
initPostHog();

// Initialize CSRF token on app load
csrfService.fetchToken().catch((error) => {
  log.error('Failed to initialize CSRF token', { error })
})

// Load accessibility development tools in development
if (import.meta.env.DEV) {
  import('./services/a11yDevTools').then(() => {
    log.info('Accessibility development tools loaded');
  });
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
