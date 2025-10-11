/**
 * Cookie Policy Page
 * Detailed explanation of cookie usage for compliance
 */
import { useEffect } from 'react';

export function CookiePolicyPage() {
  useEffect(() => {
    document.title = 'Cookie Policy - Serelo';
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="bg-white shadow-sm rounded-lg p-8">
          <div className="max-w-3xl mx-auto">
            <h1 className="text-3xl font-bold text-gray-900 mb-8">Cookie Policy</h1>

            <div className="prose prose-lg max-w-none">
              <p className="text-gray-600 mb-6">
                <strong>Last updated:</strong> October 11, 2025
              </p>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">1. What Are Cookies?</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Cookies are small text files that are placed on your device when you visit our website.
                  They help us provide you with a better experience by remembering your preferences and
                  understanding how you use our Service.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  This Cookie Policy explains what cookies we use, why we use them, and how you can
                  control them when using Serelo.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">2. Types of Cookies We Use</h2>

                <div className="space-y-6">
                  <div className="border-l-4 border-blue-500 pl-4">
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Essential Cookies</h3>
                    <p className="text-gray-700 leading-relaxed mb-2">
                      These cookies are necessary for the website to function properly and cannot be disabled.
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-1">
                      <li><strong>Authentication cookies:</strong> Keep you logged in during your session</li>
                      <li><strong>Security cookies:</strong> Protect against cross-site request forgery (CSRF)</li>
                      <li><strong>Session cookies:</strong> Maintain your session state and preferences</li>
                    </ul>
                  </div>

                  <div className="border-l-4 border-green-500 pl-4">
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Functional Cookies</h3>
                    <p className="text-gray-700 leading-relaxed mb-2">
                      These cookies enable enhanced functionality and personalization.
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-1">
                      <li><strong>Preference cookies:</strong> Remember your settings and choices</li>
                      <li><strong>UI state cookies:</strong> Maintain interface states between visits</li>
                      <li><strong>Feature cookies:</strong> Enable specific features you've requested</li>
                    </ul>
                  </div>

                  <div className="border-l-4 border-yellow-500 pl-4">
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Analytics Cookies</h3>
                    <p className="text-gray-700 leading-relaxed mb-2">
                      These cookies help us understand how visitors interact with our website.
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-1">
                      <li><strong>Usage analytics:</strong> Track page visits and user flows</li>
                      <li><strong>Performance metrics:</strong> Monitor site speed and errors</li>
                      <li><strong>Feature usage:</strong> Understand which features are most valuable</li>
                    </ul>
                  </div>

                  <div className="border-l-4 border-purple-500 pl-4">
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Third-Party Cookies</h3>
                    <p className="text-gray-700 leading-relaxed mb-2">
                      Some cookies are set by third-party services we use.
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-1">
                      <li><strong>Paystack:</strong> Secure payment processing</li>
                      <li><strong>Email services:</strong> Track email delivery and engagement</li>
                      <li><strong>Support tools:</strong> Provide customer support features</li>
                    </ul>
                  </div>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">3. Detailed Cookie List</h2>

                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Cookie Name
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Purpose
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Duration
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Type
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      <tr>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          refresh_token
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Maintains user authentication
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          30 days
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Essential
                        </td>
                      </tr>
                      <tr>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          csrf_token
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Prevents cross-site request forgery
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Session
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Essential
                        </td>
                      </tr>
                      <tr>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          session_id
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Tracks user session state
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Session
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Essential
                        </td>
                      </tr>
                      <tr>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          user_preferences
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Stores user interface preferences
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          1 year
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Functional
                        </td>
                      </tr>
                      <tr>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          analytics_session
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Tracks usage patterns
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          30 minutes
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          Analytics
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">4. How to Control Cookies</h2>

                <div className="space-y-6">
                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-3">Browser Settings</h3>
                    <p className="text-gray-700 leading-relaxed mb-4">
                      You can control cookies through your browser settings. Here's how to manage cookies
                      in popular browsers:
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-2">
                      <li><strong>Chrome:</strong> Settings → Privacy and security → Cookies and other site data</li>
                      <li><strong>Firefox:</strong> Settings → Privacy & Security → Cookies and Site Data</li>
                      <li><strong>Safari:</strong> Preferences → Privacy → Manage Website Data</li>
                      <li><strong>Edge:</strong> Settings → Cookies and site permissions → Cookies and site data</li>
                    </ul>
                  </div>

                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-3">Cookie Consent</h3>
                    <p className="text-gray-700 leading-relaxed mb-4">
                      When you first visit our website, you'll see a cookie consent banner. You can:
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-2">
                      <li>Accept all cookies for the full experience</li>
                      <li>Accept only essential cookies for basic functionality</li>
                      <li>Customize your preferences for different cookie types</li>
                      <li>Change your preferences at any time in your account settings</li>
                    </ul>
                  </div>

                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-3">Impact of Disabling Cookies</h3>
                    <p className="text-gray-700 leading-relaxed mb-4">
                      If you disable cookies, some features may not work properly:
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-2">
                      <li>You may need to log in each time you visit</li>
                      <li>Your preferences won't be remembered</li>
                      <li>Some features may not function correctly</li>
                      <li>We won't be able to provide personalized experiences</li>
                    </ul>
                  </div>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">5. Third-Party Cookie Policies</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Some cookies are set by third-party services. Please review their cookie policies:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li><strong>Paystack:</strong> <a href="https://paystack.com/privacy" className="text-blue-600 hover:underline">https://paystack.com/privacy</a></li>
                  <li><strong>OpenAI:</strong> <a href="https://openai.com/privacy" className="text-blue-600 hover:underline">https://openai.com/privacy</a></li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">6. Updates to This Policy</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We may update this Cookie Policy from time to time to reflect changes in technology,
                  legal requirements, or our practices.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  We will notify you of significant changes through our website or via email.
                  The "Last updated" date at the top of this policy indicates when it was last revised.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">7. Contact Us</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  If you have questions about our use of cookies, please contact us:
                </p>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <p className="text-gray-700">
                    <strong>Email:</strong> privacy@serelo.com<br/>
                    <strong>Subject:</strong> Cookie Policy Inquiry<br/>
                    <strong>Address:</strong> [Company Address], South Africa
                  </p>
                </div>
              </section>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}