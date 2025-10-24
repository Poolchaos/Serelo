/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Cookie Policy Page - Comprehensive & Compliant
 */
import { useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { siteConfig } from '../../config/site';
import { AlertTriangle } from 'lucide-react';

export function CookiePolicyPage() {
  useEffect(() => {
    document.title = `Cookie Policy - ${siteConfig.productName}`;
  }, []);

  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
      {/* Skip to content for accessibility */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 bg-white text-blue-700 px-3 py-2 rounded shadow"
      >
        Skip to content
      </a>
      {/* Header */}
      <div className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <button
            onClick={() => {
              try {
                if (window.history.length > 1) {
                  navigate(-1);
                } else {
                  navigate('/');
                }
              } catch (e) {
                navigate('/');
              }
            }}
            className="inline-flex items-center text-sm text-gray-600 hover:text-gray-900 transition-colors"
          >
            <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
            Close
          </button>
          <Link to="/" className="text-sm text-blue-600 hover:text-blue-700 font-medium">
            ← Back to Serelo
          </Link>
        </div>
      </div>

      {/* Content */}
      <div id="main-content" role="main" className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="bg-white shadow-lg rounded-lg overflow-hidden">
          {/* Title */}
          <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-8 py-8">
            <h1 className="text-4xl font-bold text-white mb-2">Cookie Policy</h1>
            <p className="text-blue-100 text-sm">Last updated: October 22, 2025 | GDPR & POPIA Compliant</p>
          </div>

          {/* Sections */}
          <div className="px-8 py-10 space-y-10">
            {/* Section 1 */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                1. What Are Cookies?
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  Cookies are small text files stored on your device when you visit our website.
                  They help us provide a better, faster, and safer experience.
                </p>
                <p>
                  This policy explains which specific cookies we use, why we use them, and how you can control them.
                </p>
              </div>
            </section>

            {/* Section 2 */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                2. Types of Cookies We Use
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div className="bg-green-50 border-l-4 border-green-600 p-4 rounded">
                  <p className="font-semibold text-green-900 mb-2">Essential Cookies (Required)</p>
                  <p className="text-green-800 mb-2">These cookies are necessary for the Service to function. They cannot be disabled.</p>
                  <ul className="space-y-1 text-green-800 list-disc list-inside">
                    <li><strong>Authentication:</strong> Keep you logged in securely (e.g., <code className="bg-green-100 px-1 rounded text-xs">refresh_token</code>; access token stored in memory, not a cookie)</li>
                    <li><strong>CSRF Protection:</strong> Prevent cross-site attacks (e.g., <code className="bg-green-100 px-1 rounded text-xs">csrf_token</code>)</li>
                    <li><strong>Session Management:</strong> Maintain your active session (e.g., <code className="bg-green-100 px-1 rounded text-xs">session_id</code>)</li>
                  </ul>
                </div>

                <div className="bg-blue-50 border-l-4 border-blue-600 p-4 rounded">
                  <p className="font-semibold text-blue-900 mb-2">Functional Cookies (Optional)</p>
                  <p className="text-blue-800 mb-2">These cookies enhance your experience by remembering your preferences.</p>
                  <ul className="space-y-1 text-blue-800 list-disc list-inside">
                    <li><strong>Preferences:</strong> Remember your settings (e.g., <code className="bg-blue-100 px-1 rounded text-xs">theme_preference</code>)</li>
                    <li><strong>Cookie Consent:</strong> Remember your choices (e.g., <code className="bg-blue-100 px-1 rounded text-xs">cookie_consent</code>)</li>
                  </ul>
                </div>

                <div className="bg-purple-50 border-l-4 border-purple-600 p-4 rounded">
                  <p className="font-semibold text-purple-900 mb-2">Analytics & Performance Cookies (Optional)</p>
                  <p className="text-purple-800 mb-2">Help us understand how visitors interact with our Service by collecting information anonymously.</p>
                  <ul className="space-y-1 text-purple-800 list-disc list-inside">
                    <li><strong>Services:</strong> Plausible Analytics (cookieless)</li>
                    <li><strong>Purpose:</strong> Measure traffic, analyze behavior, improve features</li>
                  </ul>
                </div>
              </div>
            </section>

            {/* Section 3: Consent */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                3. Cookie Consent
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  When you first visit Serelo, we display a cookie consent banner.
                  You can accept or decline optional cookies at any time.
                </p>
                <p>
                  <strong>Default‑deny:</strong> Non‑essential cookies are <strong>disabled by default</strong> until you provide consent.
                  <strong> Essential cookies</strong> are required for the Service to function and cannot be disabled.
                  <strong> Functional</strong> and <strong>Analytics</strong> cookies are optional and require your consent.
                </p>
              </div>
            </section>

            {/* Section 4: Managing */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                4. Managing Cookies
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>You can manage your cookie preferences in several ways:</p>

                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-6 rounded-lg border border-blue-200">
                  <p className="font-semibold text-blue-900 mb-3">Cookie Preferences:</p>
                  <button
                    onClick={() => {
                      try {
                        window.dispatchEvent(new CustomEvent('open-cookie-settings'));
                      } catch (e) {
                        // no-op
                      }
                    }}
                    className="bg-blue-600 hover:bg-blue-700 text-white font-medium py-2 px-6 rounded-lg transition-colors"
                  >
                    Manage Your Cookie Preferences
                  </button>
                  <p className="text-sm text-blue-700 mt-2">Click to review and update your cookie consent choices</p>
                </div>

                <div className="bg-yellow-50 border-l-4 border-yellow-600 p-4 rounded">
                  <p className="text-yellow-800 flex items-start gap-2">
                    <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
                    <span><strong>Important:</strong> If you disable all cookies, you will not be able to log in or use most features of Serelo.</span>
                  </p>
                </div>
              </div>
            </section>

            {/* Section 5: Detailed List - PART 1 */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                5. Cookies We Set
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>Below is a comprehensive list of cookies set by Serelo and certain third parties when applicable:</p>

                <div className="overflow-x-auto -mx-2">
                  <table className="min-w-full divide-y divide-gray-200 border border-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Cookie</th>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Provider</th>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Purpose</th>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Type</th>
                        <th className="px-3 py-2 text-left text-xs font-semibold text-gray-700 uppercase">Expiry</th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200 text-sm">
                      <tr>
                        <td className="px-3 py-2 font-mono text-xs">refresh_token</td>
                        <td className="px-3 py-2">Serelo</td>
                        <td className="px-3 py-2">Refresh login session (HttpOnly, Secure, SameSite=Strict; rotated)</td>
                        <td className="px-3 py-2"><span className="px-2 py-0.5 bg-green-100 text-green-800 rounded text-xs">Essential</span></td>
                        <td className="px-3 py-2">30 days</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-mono text-xs">csrf_token</td>
                        <td className="px-3 py-2">Serelo</td>
                        <td className="px-3 py-2">CSRF protection</td>
                        <td className="px-3 py-2"><span className="px-2 py-0.5 bg-green-100 text-green-800 rounded text-xs">Essential</span></td>
                        <td className="px-3 py-2">Session</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-mono text-xs">session_id</td>
                        <td className="px-3 py-2">Serelo</td>
                        <td className="px-3 py-2">Track active session</td>
                        <td className="px-3 py-2"><span className="px-2 py-0.5 bg-green-100 text-green-800 rounded text-xs">Essential</span></td>
                        <td className="px-3 py-2">Session</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-mono text-xs">cookie_consent</td>
                        <td className="px-3 py-2">Serelo</td>
                        <td className="px-3 py-2">Remember consent preferences</td>
                        <td className="px-3 py-2"><span className="px-2 py-0.5 bg-blue-100 text-blue-800 rounded text-xs">Functional</span></td>
                        <td className="px-3 py-2">1 year</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-mono text-xs">theme_preference</td>
                        <td className="px-3 py-2">Serelo</td>
                        <td className="px-3 py-2">UI theme choice (light/dark)</td>
                        <td className="px-3 py-2"><span className="px-2 py-0.5 bg-blue-100 text-blue-800 rounded text-xs">Functional</span></td>
                        <td className="px-3 py-2">1 year</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-mono text-xs">sentry_session</td>
                        <td className="px-3 py-2">Sentry</td>
                        <td className="px-3 py-2">Error monitoring/session correlation (set during app usage)</td>
                        <td className="px-3 py-2"><span className="px-2 py-0.5 bg-blue-100 text-blue-800 rounded text-xs">Functional</span></td>
                        <td className="px-3 py-2">Session</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
                <div className="mt-4 text-sm text-gray-600">
                  <p><strong>Plausible Analytics:</strong> configured in cookieless mode; no cookies set on your device.</p>
                  <p><strong>Google Analytics:</strong> not used at launch. If added in future, we will implement Consent Mode v2.</p>
                </div>
              </div>
            </section>

            {/* Section 6: Third-Party */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                6. Third-Party Cookies
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  Some features use third-party services, which may set their own cookies.
                  <strong> We do not control the use of these cookies.</strong>
                </p>

                <div className="space-y-3">
                  <div className="bg-gray-50 p-4 rounded border border-gray-200">
                    <p className="font-semibold text-gray-900 mb-1">Payment Processing:</p>
                    <p className="text-sm mb-2">
                      <strong>Paystack</strong> may set cookies to process payments securely and prevent fraud.
                    </p>
                    <a
                      href="https://paystack.com/terms/privacy-policy"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-600 hover:underline text-sm"
                    >
                      Paystack's Privacy Policy →
                    </a>
                  </div>

                  <div className="bg-gray-50 p-4 rounded border border-gray-200">
                    <p className="font-semibold text-gray-900 mb-1">Analytics:</p>
                    <p className="text-sm mb-2">
                      <strong>Plausible Analytics</strong> (cookieless) helps us analyze usage without storing cookies on your device.
                    </p>
                    <div className="flex gap-3 text-sm">
                      <a href="https://plausible.io/data-policy" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
                        Plausible →
                      </a>
                    </div>
                  </div>

                  <div className="bg-gray-50 p-4 rounded border border-gray-200">
                    <p className="font-semibold text-gray-900 mb-1">OAuth Authentication:</p>
                    <p className="text-sm mb-2">
                      <strong>Google</strong> and <strong>GitHub</strong> may set cookies when you sign in.
                    </p>
                    <div className="flex gap-3 text-sm">
                      <a href="https://policies.google.com/technologies/cookies" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
                        Google →
                      </a>
                      <a href="https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement#cookies" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
                        GitHub →
                      </a>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            {/* Section 7: Global Privacy Control (GPC) */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                7. Global Privacy Control (GPC)
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  We do not currently respond to Global Privacy Control (GPC) signals automatically. We prioritize privacy by disabling all non‑essential
                  cookies by default until you provide consent. You can change your preferences at any time via the persistent “Cookie Settings” control in the footer.
                </p>
              </div>
            </section>

            {/* Section 8: Contact */}
            <section className="pb-0">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                8. Questions?
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>If you have questions about our use of cookies, please contact us:</p>
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-6 rounded-lg border border-blue-200">
                  <p className="text-gray-800">
                    <strong className="text-blue-900">Company:</strong> {siteConfig.companyLegalName}<br/>
                    <strong className="text-blue-900">Email:</strong> {siteConfig.emails.privacy}<br/>
                    <strong className="text-blue-900">Address:</strong> {siteConfig.address.full}
                  </p>
                </div>
              </div>
            </section>
          </div>

          {/* Footer */}
          <div className="bg-gray-50 border-t border-gray-200 px-8 py-6">
            <div className="flex flex-wrap gap-6 justify-center text-sm">
              <Link to="/legal/terms" className="text-gray-600 hover:text-blue-600 font-medium">
                Terms of Service
              </Link>
              <span className="text-gray-300">•</span>
              <Link to="/legal/privacy" className="text-gray-600 hover:text-blue-600 font-medium">
                Privacy Policy
              </Link>
              <span className="text-gray-300">•</span>
              <Link to="/legal/cookies" className="text-blue-600 hover:text-blue-700 font-medium">
                Cookie Policy
              </Link>
            </div>
            <div className="mt-4 text-center text-xs text-gray-500">
              <p>Made in South Africa | © {new Date().getFullYear()} {siteConfig.companyLegalName}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
