/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3000,
    proxy: {
      // Proxy API requests to backend
      // Use 127.0.0.1 explicitly to avoid IPv6 issues in CI
      '/api': {
        target: process.env.CI ? 'http://127.0.0.1:8000' : 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      },
    },
  },
})
