/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Contact Us Page
 * Contact form and information
 */
import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../config/site';

export function ContactPage() {
  useEffect(() => {
    document.title = `Contact Us - ${siteConfig.productName}`;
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
        <div className="text-center mb-12">
          <h1 className="heading-1 mb-4">Get in Touch</h1>
          <p className="text-xl text-gray-600 dark:text-gray-400">We'd love to hear from you. Choose your preferred way to reach us.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-12">
          {/* Contact Information */}
          <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
              <h2 className="heading-2 mb-6">Contact Information</h2>

              {/* Company */}
              <div className="mb-6">
                <div className="flex items-start">
                  <svg className="w-6 h-6 text-primary-600 dark:text-primary-400 mr-3 flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                  </svg>
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Company</h3>
                    <p className="text-gray-600 dark:text-gray-400">{siteConfig.companyLegalName}</p>
                    <p className="text-sm text-gray-500 dark:text-gray-500">Registration: {siteConfig.registrationNumber}</p>
                  </div>
                </div>
              </div>

              {/* Email */}
              <div className="mb-6">
                <div className="flex items-start">
                  <svg className="w-6 h-6 text-primary-600 dark:text-primary-400 mr-3 flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                  </svg>
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-2">Email Us</h3>
                    <div className="space-y-1 text-sm">
                      <p>
                        <span className="text-gray-600 dark:text-gray-400">Support: </span>
                        <a href={`mailto:${siteConfig.emails.support}`} className="text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 underline">
                          {siteConfig.emails.support}
                        </a>
                      </p>
                      <p>
                        <span className="text-gray-600 dark:text-gray-400">Privacy: </span>
                        <a href={`mailto:${siteConfig.emails.privacy}`} className="text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 underline">
                          {siteConfig.emails.privacy}
                        </a>
                      </p>
                      <p>
                        <span className="text-gray-600 dark:text-gray-400">Security: </span>
                        <a href={`mailto:${siteConfig.emails.security}`} className="text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 underline">
                          {siteConfig.emails.security}
                        </a>
                      </p>
                      <p>
                        <span className="text-gray-600 dark:text-gray-400">Billing: </span>
                        <a href={`mailto:${siteConfig.emails.billing}`} className="text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 underline">
                          {siteConfig.emails.billing}
                        </a>
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Address */}
              <div>
                <div className="flex items-start">
                  <svg className="w-6 h-6 text-primary-600 dark:text-primary-400 mr-3 flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Office Address</h3>
                    <p className="text-gray-600 dark:text-gray-400">{siteConfig.address.full}</p>
                    <p className="text-sm text-gray-500 dark:text-gray-500 mt-1">South Africa</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Quick Links */}
            <div className="bg-gradient-to-r from-primary-50 to-info-50 dark:from-primary-900/20 dark:to-info-900/20 rounded-lg border border-primary-200 dark:border-primary-700 p-6">
              <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-4">Quick Links</h3>
              <div className="space-y-2">
                <Link to="/help" className="flex items-center text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300">
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  Help Center
                </Link>
                <Link to="/legal/terms" className="flex items-center text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300">
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  Terms of Service
                </Link>
                <Link to="/legal/privacy" className="flex items-center text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300">
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  Privacy Policy
                </Link>
                <a href="/.well-known/security.txt" target="_blank" rel="noopener noreferrer" className="flex items-center text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300">
                  <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  Security Policy
                </a>
              </div>
            </div>
          </div>

          {/* Contact Categories */}
          <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
              <h2 className="heading-2 mb-6">What can we help with?</h2>

              <div className="space-y-4">
                {/* Support */}
                <div className="border-l-4 border-info-500 dark:border-info-400 pl-4 py-2">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Technical Support</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Having trouble with the platform? Need help with a feature?</p>
                  <a
                    href={`mailto:${siteConfig.emails.support}?subject=Technical Support Request`}
                    className="inline-flex items-center text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 font-medium"
                  >
                    Email Support
                    <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                  </a>
                </div>

                {/* Billing */}
                <div className="border-l-4 border-success-500 dark:border-success-400 pl-4 py-2">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Billing & Payments</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Questions about your subscription, invoices, or payments?</p>
                  <a
                    href={`mailto:${siteConfig.emails.billing}?subject=Billing Inquiry`}
                    className="inline-flex items-center text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 font-medium"
                  >
                    Email Billing
                    <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                  </a>
                </div>

                {/* Privacy */}
                <div className="border-l-4 border-primary-500 dark:border-primary-400 pl-4 py-2">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Privacy & Data</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Questions about your data, privacy rights, or POPIA/GDPR?</p>
                  <a
                    href={`mailto:${siteConfig.emails.privacy}?subject=Privacy Inquiry`}
                    className="inline-flex items-center text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 font-medium"
                  >
                    Email Privacy Team
                    <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                  </a>
                </div>

                {/* Security */}
                <div className="border-l-4 border-error-500 dark:border-error-400 pl-4 py-2">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Security Issues</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Found a security vulnerability? Report it responsibly.</p>
                  <a
                    href={`mailto:${siteConfig.emails.security}?subject=Security Report`}
                    className="inline-flex items-center text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 font-medium"
                  >
                    Email Security Team
                    <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                  </a>
                </div>

                {/* General */}
                <div className="border-l-4 border-gray-500 dark:border-gray-400 pl-4 py-2">
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">General Inquiries</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Business partnerships, media, or other questions?</p>
                  <a
                    href={`mailto:${siteConfig.emails.support}?subject=General Inquiry`}
                    className="inline-flex items-center text-sm text-primary-600 dark:text-primary-400 hover:text-primary-700 dark:hover:text-primary-300 font-medium"
                  >
                    Email Us
                    <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                  </a>
                </div>
              </div>
            </div>

            {/* Response Time */}
            <div className="bg-warning-50 dark:bg-warning-900/20 border border-warning-200 dark:border-warning-700 rounded-lg p-6">
              <div className="flex items-start">
                <svg className="w-6 h-6 text-warning-600 dark:text-warning-400 mr-3 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div>
                  <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-1">Response Time</h3>
                  <p className="text-sm text-gray-700 dark:text-gray-300">
                    We typically respond within <strong>24-48 hours</strong> during business days.
                    For urgent security issues, we aim to respond within <strong>4 hours</strong>.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
