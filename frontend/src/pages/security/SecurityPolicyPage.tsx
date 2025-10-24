/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Security Vulnerability Disclosure Policy Page
 * Guidelines for security researchers to report vulnerabilities responsibly
 */
import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../../config/site';
import { Mail, Lock } from 'lucide-react';

export function SecurityPolicyPage() {
  useEffect(() => {
    document.title = `Security Disclosure Policy - ${siteConfig.productName}`;
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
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
          <div className="bg-gradient-to-r from-red-600 to-orange-600 px-8 py-8">
            <h1 className="text-4xl font-bold text-white mb-2">Security Vulnerability Disclosure Policy</h1>
            <p className="text-red-100 text-sm">Responsible disclosure guidelines for security researchers</p>
          </div>

          {/* Content */}
          <div className="px-8 py-10 space-y-10">
            {/* Introduction */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4">Our Commitment</h2>
              <div className="space-y-4 text-gray-700">
                <p>
                  <strong>{siteConfig.companyLegalName}</strong> is committed to working with security researchers
                  to resolve security vulnerabilities in our systems promptly and responsibly.
                </p>
                <p>
                  We recognize the valuable role that independent security research plays in keeping our users safe.
                  This policy sets forth our definition of good faith in the context of finding and reporting
                  vulnerabilities, as well as what you can expect from us in return.
                </p>
              </div>
            </section>

            {/* Scope */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                Scope
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>This policy applies to the following systems and applications:</p>
                <div className="bg-green-50 border-l-4 border-green-600 p-4 rounded">
                  <p className="font-semibold text-green-900 mb-2">In Scope:</p>
                  <ul className="list-disc list-inside space-y-1 text-green-800">
                    <li>The {siteConfig.productName} application at <code className="bg-green-100 px-1 rounded">{siteConfig.appUrl}</code></li>
                    <li>Our API endpoints under <code className="bg-green-100 px-1 rounded">{siteConfig.appUrl}/api/*</code></li>
                    <li>Authentication and authorization mechanisms</li>
                    <li>Data storage and encryption systems</li>
                    <li>User-facing features and functionality</li>
                  </ul>
                </div>
                <div className="bg-red-50 border-l-4 border-red-600 p-4 rounded">
                  <p className="font-semibold text-red-900 mb-2">Out of Scope:</p>
                  <ul className="list-disc list-inside space-y-1 text-red-800">
                    <li>Third-party services and integrations (OAuth providers, payment processors, etc.)</li>
                    <li>Social engineering attacks (phishing, vishing, etc.)</li>
                    <li>Physical security testing</li>
                    <li>Denial of Service (DoS/DDoS) attacks</li>
                    <li>Spam or automated testing at scale</li>
                  </ul>
                </div>
              </div>
            </section>

            {/* How to Report */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                How to Report a Vulnerability
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>If you believe you've discovered a security vulnerability, please report it to us as follows:</p>

                <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
                  <h3 className="font-semibold text-blue-900 mb-3">Reporting Details:</h3>
                  <div className="space-y-3 text-sm">
                    <div>
                      <p className="font-medium text-gray-900 mb-1 flex items-center gap-2">
                        <Mail className="w-4 h-4" />
                        <span>Email:</span>
                      </p>
                      <a href={`mailto:${siteConfig.emails.security}`} className="text-blue-600 hover:text-blue-700 underline font-mono">
                        {siteConfig.emails.security}
                      </a>
                    </div>
                    <div>
                      <p className="font-medium text-gray-900 mb-1 flex items-center gap-2">
                        <Lock className="w-4 h-4" />
                        <span>PGP Encrypted (Optional but Recommended):</span>
                      </p>
                      <p className="text-gray-600">
                        For sensitive disclosures, please use our{' '}
                        <a href="/pgp-key.txt" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:text-blue-700 underline">
                          PGP public key
                        </a>
                        {' '}to encrypt your report.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="bg-gradient-to-r from-yellow-50 to-orange-50 border border-yellow-200 rounded-lg p-6">
                  <h3 className="font-semibold text-gray-900 mb-3">Please Include:</h3>
                  <ul className="space-y-2 text-sm text-gray-700">
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-yellow-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      <span><strong>Detailed description</strong> of the vulnerability</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-yellow-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      <span><strong>Steps to reproduce</strong> the issue (proof of concept)</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-yellow-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      <span><strong>Potential impact</strong> of the vulnerability</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-yellow-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      <span><strong>Any supporting materials</strong> (screenshots, logs, videos)</span>
                    </li>
                    <li className="flex items-start">
                      <svg className="w-5 h-5 text-yellow-600 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      <span><strong>Your contact information</strong> for follow-up</span>
                    </li>
                  </ul>
                </div>
              </div>
            </section>

            {/* Safe Harbor */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                Safe Harbor
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  We will <strong>not pursue legal action</strong> against you if you:
                </p>
                <ul className="list-disc list-inside space-y-2 ml-4">
                  <li>Make a good faith effort to comply with this policy</li>
                  <li>Do not access, modify, or delete user data beyond what is necessary to demonstrate the vulnerability</li>
                  <li>Do not intentionally harm our users or degrade our services</li>
                  <li>Do not publicly disclose the vulnerability before we've had a reasonable time to address it</li>
                  <li>Do not exploit the vulnerability for personal gain (financial, reputational, or otherwise)</li>
                </ul>
                <div className="bg-green-50 border-l-4 border-green-600 p-4 rounded mt-4">
                  <p className="font-semibold text-green-900 mb-2">Legal Protection:</p>
                  <p className="text-green-800">
                    When you report a vulnerability in good faith, we consider your research to be authorized conduct under
                    South African law, and we will not initiate legal action against you for your security research.
                  </p>
                </div>
              </div>
            </section>

            {/* Our Promise */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                What You Can Expect From Us
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>When you report a vulnerability to us, we commit to:</p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-blue-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Prompt Response</p>
                      <p className="text-sm text-gray-600">Acknowledge receipt within <strong>72 hours</strong></p>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-blue-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Regular Updates</p>
                      <p className="text-sm text-gray-600">Keep you informed of our progress</p>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-blue-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Fair Treatment</p>
                      <p className="text-sm text-gray-600">Handle your report professionally and confidentially</p>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-blue-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Public Recognition</p>
                      <p className="text-sm text-gray-600">Credit you in our{' '}
                        <Link to="/security/acknowledgments" className="text-blue-600 hover:text-blue-700 underline">
                          security acknowledgments
                        </Link>
                        {' '}(if desired)
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            {/* Responsible Disclosure Timeline */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                Responsible Disclosure Timeline
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>We ask that you:</p>
                <ul className="list-disc list-inside space-y-2 ml-4">
                  <li>Allow us a <strong>reasonable timeframe</strong> to investigate and address the vulnerability before public disclosure</li>
                  <li>Coordinate with us on the timing and content of any public disclosure</li>
                  <li>Avoid disclosing the vulnerability to others until it has been resolved</li>
                </ul>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 mt-4">
                  <h3 className="font-semibold text-blue-900 mb-3">Typical Timeline:</h3>
                  <div className="space-y-2 text-sm">
                    <p><strong>Day 0:</strong> You report the vulnerability</p>
                    <p><strong>Day 1-3:</strong> We acknowledge receipt and begin investigation</p>
                    <p><strong>Day 7-30:</strong> We develop and test a fix</p>
                    <p><strong>Day 30-90:</strong> Fix deployed to production, coordinated disclosure</p>
                  </div>
                  <p className="text-sm text-gray-600 mt-3">
                    <em>Timeline may vary based on vulnerability severity and complexity</em>
                  </p>
                </div>
              </div>
            </section>

            {/* Contact */}
            <section className="pb-0">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                Questions About This Policy?
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>If you have questions about our security vulnerability disclosure policy:</p>
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-6 rounded-lg border border-blue-200">
                  <p className="text-gray-800">
                    <strong className="text-blue-900">Security Team:</strong> {siteConfig.emails.security}<br/>
                    <strong className="text-blue-900">Company:</strong> {siteConfig.companyLegalName}<br/>
                    <strong className="text-blue-900">Address:</strong> {siteConfig.address.full}
                  </p>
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
              <Link to="/security/acknowledgments" className="text-gray-600 hover:text-blue-600 font-medium">
                Acknowledgments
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
