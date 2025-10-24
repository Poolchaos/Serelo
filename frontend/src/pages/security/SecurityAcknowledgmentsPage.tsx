/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Security Acknowledgments Page
 * Hall of fame for security researchers who help keep Serelo secure
 */
import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../../config/site';

export function SecurityAcknowledgmentsPage() {
  useEffect(() => {
    document.title = `Security Acknowledgments - ${siteConfig.productName}`;
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-yellow-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <button
            onClick={() => window.close()}
            className="inline-flex items-center text-sm text-gray-600 hover:text-gray-900 transition-colors"
          >
            <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
            Close
          </button>
          <Link
            to="/security"
            className="inline-flex items-center text-sm font-medium text-blue-600 hover:text-blue-700 transition-colors"
          >
            Back to Security Hub
            <svg className="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </Link>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="bg-white shadow-lg rounded-lg overflow-hidden">
          {/* Title */}
          <div className="bg-gradient-to-r from-yellow-500 to-amber-600 px-8 py-8">
            <div className="flex items-center">
              <svg className="w-12 h-12 text-white mr-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
              </svg>
              <div>
                <h1 className="text-4xl font-bold text-white mb-1">Security Acknowledgments</h1>
                <p className="text-yellow-100 text-sm">Hall of Fame for Security Researchers</p>
              </div>
            </div>
          </div>

          {/* Content */}
          <div className="px-8 py-10 space-y-10">
            {/* Introduction */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4">Our Gratitude</h2>
              <div className="space-y-4 text-gray-700">
                <p>
                  <strong>{siteConfig.companyLegalName}</strong> is deeply grateful to the security research community
                  for their contributions in helping us keep {siteConfig.productName} safe and secure.
                </p>
                <p>
                  This page honors the individuals and organizations who have responsibly disclosed security vulnerabilities
                  to us, allowing us to fix issues before they could be exploited.
                </p>
                <div className="bg-gradient-to-r from-yellow-50 to-amber-50 border-l-4 border-yellow-500 p-6 rounded">
                  <p className="text-yellow-900 font-semibold mb-2">Thank You!</p>
                  <p className="text-yellow-800">
                    Your work makes the internet safer for everyone. We are committed to recognizing your efforts
                    and collaborating with the security community to build trust and transparency.
                  </p>
                </div>
              </div>
            </section>

            {/* Hall of Fame */}
            <section className="pb-10">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-yellow-500 inline-block">
                Hall of Fame
              </h2>

              {/* Empty State */}
              <div className="mt-8 text-center py-12">
                <div className="inline-flex items-center justify-center w-20 h-20 bg-yellow-100 rounded-full mb-6">
                  <svg className="w-10 h-10 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
                  </svg>
                </div>
                <h3 className="text-2xl font-bold text-gray-900 mb-3">No Acknowledgments Yet</h3>
                <p className="text-gray-600 max-w-2xl mx-auto mb-8">
                  We haven't received any security vulnerability reports yet. Be the first to help us improve
                  our security and earn recognition in our Hall of Fame!
                </p>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 max-w-2xl mx-auto">
                  <p className="text-blue-900 font-semibold mb-3">Want to be featured here?</p>
                  <p className="text-blue-800 mb-4">
                    If you discover a security vulnerability, please report it responsibly following our disclosure policy.
                  </p>
                  <Link
                    to="/security/policy"
                    className="inline-flex items-center px-6 py-3 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    View Disclosure Policy
                    <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                    </svg>
                  </Link>
                </div>
              </div>

              {/* Future Table Structure (commented out for when we have data) */}
              {/*
              <div className="mt-6 overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200 border border-gray-200 rounded-lg">
                  <thead className="bg-gradient-to-r from-yellow-50 to-amber-50">
                    <tr>
                      <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-700 uppercase tracking-wider">
                        Date
                      </th>
                      <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-700 uppercase tracking-wider">
                        Researcher
                      </th>
                      <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-700 uppercase tracking-wider">
                        Contribution
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    <tr>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        2024-12-01
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <div className="flex-shrink-0 h-10 w-10 bg-yellow-100 rounded-full flex items-center justify-center">
                            <span className="text-yellow-800 font-semibold text-sm">JD</span>
                          </div>
                          <div className="ml-4">
                            <div className="text-sm font-medium text-gray-900">Jane Doe</div>
                            <div className="text-sm text-gray-500">@janedoe</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-700">
                        Reported SQL injection vulnerability in user search endpoint
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
              */}
            </section>

            {/* How to Get Recognized */}
            <section className="pb-10 border-t border-gray-200 pt-10">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-yellow-500 inline-block">
                How to Get Recognized
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>To be acknowledged on this page:</p>
                <ol className="list-decimal list-inside space-y-3 ml-4">
                  <li className="text-gray-800">
                    <strong>Report responsibly:</strong> Follow our{' '}
                    <Link to="/security/policy" className="text-blue-600 hover:text-blue-700 underline">
                      vulnerability disclosure policy
                    </Link>
                  </li>
                  <li className="text-gray-800">
                    <strong>Allow time for remediation:</strong> Give us a reasonable timeframe to fix the issue
                  </li>
                  <li className="text-gray-800">
                    <strong>Coordinate disclosure:</strong> Work with us on timing and content of any public disclosure
                  </li>
                  <li className="text-gray-800">
                    <strong>Opt-in:</strong> Let us know if you'd like to be publicly acknowledged (include your preferred name/handle)
                  </li>
                </ol>
                <div className="bg-green-50 border-l-4 border-green-500 p-6 rounded mt-6">
                  <p className="font-semibold text-green-900 mb-2">Recognition Options:</p>
                  <ul className="space-y-2 text-green-800">
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span>Your name or pseudonym listed on this page</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span>Link to your website, blog, or social media profile</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span>Brief description of your contribution</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-green-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span>Anonymous credit (if you prefer)</span>
                    </li>
                  </ul>
                </div>
              </div>
            </section>

            {/* Contact */}
            <section className="pb-0 bg-gradient-to-r from-blue-50 to-indigo-50 -mx-8 px-8 py-8 -mb-10">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Questions or Want to Report a Vulnerability?</h2>
              <div className="space-y-3 text-gray-700">
                <p>
                  Contact our security team at{' '}
                  <a href={`mailto:${siteConfig.emails.security}`} className="text-blue-600 hover:text-blue-700 underline font-medium">
                    {siteConfig.emails.security}
                  </a>
                </p>
                <div className="flex flex-wrap gap-4 mt-6">
                  <Link
                    to="/security/policy"
                    className="inline-flex items-center px-5 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    View Disclosure Policy
                    <svg className="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                    </svg>
                  </Link>
                  <a
                    href="/pgp-key.txt"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center px-5 py-2 bg-green-600 text-white font-medium rounded-lg hover:bg-green-700 transition-colors"
                  >
                    PGP Public Key
                    <svg className="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                  </a>
                </div>
              </div>
            </section>
          </div>

          {/* Footer */}
          <div className="bg-gray-50 border-t border-gray-200 px-8 py-6">
            <div className="flex flex-wrap gap-6 justify-center text-sm">
              <Link to="/security" className="text-gray-600 hover:text-blue-600 font-medium">
                Security Hub
              </Link>
              <span className="text-gray-300">•</span>
              <Link to="/security/policy" className="text-gray-600 hover:text-blue-600 font-medium">
                Disclosure Policy
              </Link>
              <span className="text-gray-300">•</span>
              <Link to="/contact" className="text-gray-600 hover:text-blue-600 font-medium">
                Contact Us
              </Link>
            </div>
            <div className="mt-4 text-center text-xs text-gray-500">
              <p>© {new Date().getFullYear()} {siteConfig.companyLegalName}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
