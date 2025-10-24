/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Application Footer
 * Contains legal links, company information, and compliance elements
 */
import { siteConfig } from '../../config/site';

interface FooterProps {
  className?: string;
}

export function Footer({ className = '' }: FooterProps) {
  const currentYear = new Date().getFullYear();

  return (
    <footer className={`bg-gray-50 border-t border-gray-200 ${className}`}>
      <div className="max-w-7xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Company Info */}
          <div className="col-span-1 md:col-span-2">
            <h3 className="text-2xl font-bold text-gray-900 mb-4">Serelo</h3>
            <p className="text-gray-600 mb-4 max-w-md">
              AI-powered content generation platform helping businesses create
              SEO-optimized content with verifiable accuracy.
            </p>
            <p className="text-sm text-gray-500">
              Made in South Africa
            </p>
          </div>

          {/* Legal & Security */}
          <div>
            <h4 className="text-sm font-semibold text-gray-900 tracking-wider uppercase mb-4">
              Legal & Security
            </h4>
            <ul className="space-y-2">
              <li>
                <a
                  href="/legal/terms"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Terms of Service
                </a>
              </li>
              <li>
                <a
                  href="/legal/privacy"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Privacy Policy
                </a>
              </li>
              <li>
                <a
                  href="/legal/cookies"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Cookie Policy
                </a>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => {
                    try {
                      window.dispatchEvent(new CustomEvent('open-cookie-settings'));
                    } catch (e) {
                      // no-op
                    }
                  }}
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors underline-offset-2 hover:underline"
                >
                  Cookie Settings
                </button>
              </li>
              <li>
                <a
                  href="/legal/paia-manual"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  PAIA Manual
                </a>
              </li>
              <li>
                <a
                  href="/security"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Security
                </a>
              </li>
            </ul>
          </div>

          {/* Support & Company */}
          <div>
            <h4 className="text-sm font-semibold text-gray-900 tracking-wider uppercase mb-4">
              Support & Company
            </h4>
            <ul className="space-y-2">
              <li>
                <a
                  href="/help"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Help Center
                </a>
              </li>
              <li>
                <a
                  href="/contact"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Contact Us
                </a>
              </li>
              <li>
                <a
                  href="/careers"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Careers
                </a>
              </li>
              <li>
                <a
                  href="/billing"
                  className="text-gray-600 hover:text-gray-900 text-sm transition-colors"
                >
                  Billing
                </a>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-8 pt-8 border-t border-gray-200">
          <div className="flex flex-col md:flex-row justify-between items-center">
            <p className="text-gray-500 text-sm">
              © {currentYear} {siteConfig.companyLegalName}. All rights reserved.
            </p>

            <div className="mt-4 md:mt-0 flex items-center space-x-6">
              {/* Compliance Badges */}
              <div className="flex items-center space-x-2 text-xs text-gray-500">
                <span className="bg-green-100 text-green-800 px-2 py-1 rounded">
                  POPIA Compliant
                </span>
                <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded">
                  GDPR Ready
                </span>
              </div>

              {/* Social Links (if needed) */}
              <div className="flex space-x-3">
                <a
                  href="https://twitter.com/serelo"
                  className="text-gray-400 hover:text-gray-500"
                  aria-label="Twitter"
                >
                  <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M8.29 20.251c7.547 0 11.675-6.253 11.675-11.675 0-.178 0-.355-.012-.53A8.348 8.348 0 0022 5.92a8.19 8.19 0 01-2.357.646 4.118 4.118 0 001.804-2.27 8.224 8.224 0 01-2.605.996 4.107 4.107 0 00-6.993 3.743 11.65 11.65 0 01-8.457-4.287 4.106 4.106 0 001.27 5.477A4.072 4.072 0 012.8 9.713v.052a4.105 4.105 0 003.292 4.022 4.095 4.095 0 01-1.853.07 4.108 4.108 0 003.834 2.85A8.233 8.233 0 012 18.407a11.616 11.616 0 006.29 1.84" />
                  </svg>
                </a>
                <a
                  href="https://linkedin.com/company/serelo"
                  className="text-gray-400 hover:text-gray-500"
                  aria-label="LinkedIn"
                >
                  <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
                  </svg>
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}