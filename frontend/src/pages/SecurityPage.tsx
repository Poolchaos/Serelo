/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Security Hub Page
 * Central page for all security-related information
 */
import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../config/site';

export function SecurityPage() {
  useEffect(() => {
    document.title = `Security - ${siteConfig.productName}`;
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-primary-50 dark:from-gray-900 dark:to-gray-800">
      {/* Header */}
      <div className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <button
            onClick={() => window.close()}
            className="inline-flex items-center text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-100 transition-colors"
          >
            <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
            Close
          </button>
          <Link
            to="/dashboard"
            className="inline-flex items-center text-sm font-medium text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 transition-colors"
          >
            Back to Dashboard
            <svg className="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </Link>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Hero Section */}
        <div className="text-center mb-12">
          <div className="inline-flex items-center justify-center w-20 h-20 bg-primary-100 dark:bg-primary-900/20 rounded-full mb-6">
            <svg className="w-10 h-10 text-primary-600 dark:text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
          </div>
          <h1 className="heading-1 mb-4">Security at {siteConfig.productName}</h1>
          <p className="text-xl text-gray-600 dark:text-gray-400 max-w-3xl mx-auto">
            The security of your data is our highest priority. At {siteConfig.companyName}, we build security
            into every layer of our platform, from our infrastructure to our development practices.
          </p>
        </div>

        {/* Security Pillars Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-12">
          {/* Report a Vulnerability */}
          <Link
            to="/security/policy"
            className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border-2 border-gray-200 dark:border-gray-700 p-6 hover:border-primary-500 dark:hover:border-primary-400 hover:shadow-md transition-all group"
          >
            <div className="flex items-start">
              <div className="inline-flex items-center justify-center w-12 h-12 bg-error-100 dark:bg-error-900/20 rounded-lg mr-4 flex-shrink-0 group-hover:bg-error-200 dark:group-hover:bg-error-900/30 transition-colors">
                <svg className="w-6 h-6 text-error-600 dark:text-error-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-2 group-hover:text-primary-600 dark:group-hover:text-primary-400">Report a Vulnerability</h3>
                <p className="text-gray-600 dark:text-gray-400 text-sm mb-3">
                  Found a security issue? We take all reports seriously and respond promptly. Learn how to report responsibly.
                </p>
                <span className="text-primary-600 dark:text-primary-400 text-sm font-medium group-hover:underline">
                  View Disclosure Policy →
                </span>
              </div>
            </div>
          </Link>

          {/* PGP Key */}
          <a
            href="/pgp-key.txt"
            target="_blank"
            rel="noopener noreferrer"
            className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border-2 border-gray-200 dark:border-gray-700 p-6 hover:border-primary-500 dark:hover:border-primary-400 hover:shadow-md transition-all group"
          >
            <div className="flex items-start">
              <div className="inline-flex items-center justify-center w-12 h-12 bg-success-100 dark:bg-success-900/20 rounded-lg mr-4 flex-shrink-0 group-hover:bg-success-200 dark:group-hover:bg-success-900/30 transition-colors">
                <svg className="w-6 h-6 text-success-600 dark:text-success-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
                </svg>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-2 group-hover:text-primary-600 dark:group-hover:text-primary-400">PGP Public Key</h3>
                <p className="text-gray-600 dark:text-gray-400 text-sm mb-3">
                  Send us encrypted messages using our PGP public key. Essential for secure vulnerability reports.
                </p>
                <span className="text-primary-600 dark:text-primary-400 text-sm font-medium group-hover:underline">
                  Download Key →
                </span>
              </div>
            </div>
          </a>

          {/* Acknowledgments */}
          <Link
            to="/security/acknowledgments"
            className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border-2 border-gray-200 dark:border-gray-700 p-6 hover:border-primary-500 dark:hover:border-primary-400 hover:shadow-md transition-all group"
          >
            <div className="flex items-start">
              <div className="inline-flex items-center justify-center w-12 h-12 bg-warning-100 dark:bg-warning-900/20 rounded-lg mr-4 flex-shrink-0 group-hover:bg-warning-200 dark:group-hover:bg-warning-900/30 transition-colors">
                <svg className="w-6 h-6 text-warning-600 dark:text-warning-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
                </svg>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-2 group-hover:text-primary-600 dark:group-hover:text-primary-400">Security Acknowledgments</h3>
                <p className="text-gray-600 dark:text-gray-400 text-sm mb-3">
                  We're grateful to the security researchers who help us keep our platform safe. View our hall of fame.
                </p>
                <span className="text-primary-600 dark:text-primary-400 text-sm font-medium group-hover:underline">
                  View Acknowledgments →
                </span>
              </div>
            </div>
          </Link>

          {/* Security Contact */}
          <a
            href={`mailto:${siteConfig.emails.security}`}
            className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border-2 border-gray-200 dark:border-gray-700 p-6 hover:border-primary-500 dark:hover:border-primary-400 hover:shadow-md transition-all group"
          >
            <div className="flex items-start">
              <div className="inline-flex items-center justify-center w-12 h-12 bg-info-100 dark:bg-info-900/20 rounded-lg mr-4 flex-shrink-0 group-hover:bg-info-200 dark:group-hover:bg-info-900/30 transition-colors">
                <svg className="w-6 h-6 text-info-600 dark:text-info-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-2 group-hover:text-primary-600 dark:group-hover:text-primary-400">Contact Security Team</h3>
                <p className="text-gray-600 dark:text-gray-400 text-sm mb-3">
                  Have security questions or concerns? Reach out directly to our security team.
                </p>
                <span className="text-primary-600 dark:text-primary-400 text-sm font-medium group-hover:underline">
                  {siteConfig.emails.security} →
                </span>
              </div>
            </div>
          </a>
        </div>

        {/* Our Security Practices */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md border border-gray-200 dark:border-gray-700 p-8 mb-12">
          <h2 className="heading-2 mb-6">Our Security Practices</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="flex items-start">
              <svg className="w-6 h-6 text-success-500 dark:text-success-400 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
              </svg>
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Data Encryption</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">All data is encrypted in transit (TLS 1.3) and at rest (AES-256)</p>
              </div>
            </div>

            <div className="flex items-start">
              <svg className="w-6 h-6 text-success-500 dark:text-success-400 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Access Control</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">Role-based access control with principle of least privilege</p>
              </div>
            </div>

            <div className="flex items-start">
              <svg className="w-6 h-6 text-success-500 dark:text-success-400 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Audit Logging</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">Comprehensive audit trails for all security-relevant events</p>
              </div>
            </div>

            <div className="flex items-start">
              <svg className="w-6 h-6 text-success-500 dark:text-success-400 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V8a2 2 0 00-2-2h-5m-4 0V5a2 2 0 114 0v1m-4 0a2 2 0 104 0m-5 8a2 2 0 100-4 2 2 0 000 4zm0 0c1.306 0 2.417.835 2.83 2M9 14a3.001 3.001 0 00-2.83 2M15 11h3m-3 4h2" />
              </svg>
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Regular Security Audits</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">Periodic security assessments and penetration testing</p>
              </div>
            </div>

            <div className="flex items-start">
              <svg className="w-6 h-6 text-success-500 dark:text-success-400 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01" />
              </svg>
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Secure Development</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">Security-first development practices and code reviews</p>
              </div>
            </div>

            <div className="flex items-start">
              <svg className="w-6 h-6 text-success-500 dark:text-success-400 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Regular Backups</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">Automated encrypted backups with disaster recovery procedures</p>
              </div>
            </div>
          </div>
        </div>

        {/* Compliance */}
        <div className="bg-gradient-to-r from-primary-50 to-info-50 dark:from-primary-900/20 dark:to-info-900/20 rounded-lg border border-primary-200 dark:border-primary-700 p-8">
          <h2 className="heading-2 mb-4">Compliance & Standards</h2>
          <div className="space-y-3 text-gray-700 dark:text-gray-300">
            <div className="flex items-center">
              <svg className="w-5 h-5 text-primary-600 dark:text-primary-400 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span><strong>POPIA Compliant:</strong> Protection of Personal Information Act (South Africa)</span>
            </div>
            <div className="flex items-center">
              <svg className="w-5 h-5 text-primary-600 dark:text-primary-400 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span><strong>GDPR Aligned:</strong> General Data Protection Regulation practices</span>
            </div>
            <div className="flex items-center">
              <svg className="w-5 h-5 text-primary-600 dark:text-primary-400 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span><strong>SOC 2 Principles:</strong> Following security, availability, and confidentiality best practices</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
