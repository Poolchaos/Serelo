/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

﻿/**
 * Terms of Service Page
 */
import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../../config/site';

export function TermsOfServicePage() {
  useEffect(() => {
    document.title = `Terms of Service - ${siteConfig.productName}`;
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
      {/* Skip to content for accessibility */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 bg-white text-blue-700 px-3 py-2 rounded shadow"
      >
        Skip to content
      </a>
      {/* Header with Close Button */}
      <div className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <button
            onClick={() => window.close()}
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
            <h1 className="text-4xl font-bold text-white mb-2">Terms of Service</h1>
            <p className="text-blue-100 text-sm">Last updated: February 10, 2026</p>
            <p className="text-blue-100 text-xs mt-1">
              These Terms are a living document and may be updated as our operations evolve and after legal review. When material changes occur,
              we will notify you via in‑app notice and/or email and update the date above.
            </p>
          </div>
          <div className="px-8 py-10 space-y-10">
            {/* Related Policies + Table of Contents */}
            <section className="pb-8 border-b border-gray-200">
              <div className="bg-blue-50 border border-blue-200 p-4 rounded">
                <p className="text-sm text-blue-900">
                  This document should be read in conjunction with our{' '}
                  <Link to="/legal/privacy" className="underline hover:text-blue-700">Privacy Policy</Link>{' '}
                  and{' '}
                  <Link to="/legal/cookies" className="underline hover:text-blue-700">Cookie Policy</Link>.
                </p>
              </div>

              <div className="mt-6">
                <h2 className="text-xl font-semibold text-gray-900 mb-3">Table of Contents</h2>
                <ol className="list-decimal list-inside text-gray-700 space-y-1">
                  <li><a className="text-blue-700 hover:underline" href="#definitions">0. Key Definitions</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#acceptance">1. Acceptance of Terms</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#service-accounts">2. The Service & User Accounts</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#user-content-ip">3. User Content & Intellectual Property</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#acceptable-use">4. Acceptable Use Policy</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#payments">5. Payments, Subscriptions, and Renewals</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#service-changes">5A. Service Changes & Availability</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#termination">6. Termination</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#disclaimers">7. Disclaimers & Limitation of Liability</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#indemnification">7A. Indemnification</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#governing-law">8. Governing Law & Dispute Resolution</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#changes">9. Changes to These Terms</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#third-party-services">9A. Third‑Party Services</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#force-majeure">9B. Force Majeure</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#miscellaneous">9C. Miscellaneous</a></li>
                  <li><a className="text-blue-700 hover:underline" href="#contact">10. Contact Information</a></li>
                </ol>
              </div>
            </section>

          {/* Sections */}
            <section className="pb-10 border-b border-gray-200" id="definitions">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                0. Key Definitions
              </h2>
              <div className="mt-6 space-y-2 text-gray-700">
                <p><strong>“Service”</strong> means the {siteConfig.productName} web application, APIs, and related services.</p>
                <p><strong>“Input Content”</strong> means content, data, and materials you upload or provide to the Service.</p>
                <p><strong>“Generated Content”</strong> means content produced by the Service for you based on your inputs.</p>
                <p><strong>“You”</strong> or <strong>“Customer”</strong> means the individual or entity using the Service.</p>
              </div>
            </section>

            {/* Section 1: Acceptance */}
            <section className="pb-10 border-b border-gray-200" id="acceptance">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                1. Acceptance of Terms
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  By accessing or using {siteConfig.productName} ("Service"), a product operated by{' '}
                  <strong>{siteConfig.companyLegalName}</strong> (Registration Number: {siteConfig.registrationNumber})
                  ("Company", "we", "us", or "our"), you agree to be bound by these Terms of Service ("Terms").
                  If you do not agree to these Terms, you may not use the Service.
                </p>
                <p>
                  The Company is registered in South Africa with its principal place of business at{' '}
                  {siteConfig.address.full}.
                </p>
              </div>
            </section>

            {/* Section 2: Service & Accounts */}
            <section className="pb-10 border-b border-gray-200" id="service-accounts">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                2. The Service & User Accounts
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div>
                  <p className="font-semibold text-gray-900">2.1. Description of Service</p>
                  <p className="mt-1">
                    Serelo is an AI-powered content generation and publishing platform that helps users create SEO-optimized content
                    and manage social media posts across multiple platforms.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">2.2. Account Registration</p>
                  <ul className="mt-1 list-disc list-inside space-y-1">
                    <li>You must provide accurate and complete information upon registration</li>
                    <li>You are responsible for all activities that occur under your account</li>
                    <li><strong>You must be at least 18 years of age to use the Service</strong></li>
                    <li>One person or entity may not maintain more than one account</li>
                  </ul>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">2.3. Account Security</p>
                  <p className="mt-1">
                    You are responsible for maintaining the confidentiality of your password and must notify us immediately
                    of any unauthorized use of your account.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">2.4. Organizational Use</p>
                  <p className="mt-1">
                    If you are using the Service on behalf of an organization, you represent that you have the authority to bind that
                    organization to these Terms, and “you” includes that organization.
                  </p>
                </div>
              </div>
            </section>

            {/* Section 3: User Content & IP */}
            <section className="pb-10 border-b border-gray-200" id="user-content-ip">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                3. User Content & Intellectual Property
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div className="bg-green-50 border-l-4 border-green-600 p-4 rounded">
                  <p className="font-semibold text-green-900">3.1. Ownership of Input Content</p>
                  <p className="mt-1 text-green-800">
                    <strong>You retain all ownership rights</strong> to the content, data, and information you upload or provide
                    to the Service ("Input Content"). We do not claim ownership of your source material.
                  </p>
                </div>
                <div className="bg-green-50 border-l-4 border-green-600 p-4 rounded">
                  <p className="font-semibold text-green-900">3.2. Ownership of Generated Content</p>
                  <p className="mt-1 text-green-800">
                    To the extent permitted by law, <strong>you are the owner of the content generated by the Service for you</strong>
                    ("Generated Content"). You are responsible for this content, including ensuring it does not violate any laws or these Terms.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">3.3. License to Us</p>
                  <p className="mt-1">
                    By using the Service, you grant us a limited, worldwide, non-exclusive, royalty-free license to use, reproduce,
                    modify, and process your Input Content and Generated Content <strong>solely for the purpose of providing and improving the Service</strong>.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">3.4. Company IP and Feedback</p>
                  <p className="mt-1">
                    We and our licensors own all rights, title, and interest in and to the Service, software, and brand assets. If you submit
                    feedback or suggestions, you grant us a perpetual, irrevocable, worldwide, royalty-free license to use them without restriction.
                  </p>
                </div>
              </div>
            </section>

            {/* Section 4: Acceptable Use */}
            <section className="pb-10 border-b border-gray-200" id="acceptable-use">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-red-600 inline-block">
                4. Acceptable Use Policy
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div className="bg-red-50 border-l-4 border-red-600 p-4 rounded">
                  <p className="font-semibold text-red-900 mb-2">4.1. Prohibited Activities</p>
                  <p className="text-red-800 mb-2">You agree NOT to use the Service to:</p>
                  <ul className="space-y-1 text-red-800 list-disc list-inside">
                    <li>Generate content for any illegal purpose</li>
                    <li>Create hate speech, harassing content, or content promoting violence</li>
                    <li>Generate content that infringes intellectual property rights of others</li>
                    <li>Create malware, phishing content, or spam</li>
                    <li>Attempt to reverse-engineer the Service or circumvent plan limits</li>
                    <li>Generate content for regulated industries (legal, financial advice) without professional review</li>
                    <li>Share account credentials or resell access to the Service</li>
                  </ul>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">4.2. Our Right to Enforce</p>
                  <p className="mt-1">
                    We reserve the right to investigate violations, suspend or terminate accounts, and remove content that violates these Terms.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">4.3. Platform Policies</p>
                  <p className="mt-1">
                    When publishing to third-party platforms (e.g., social networks), you must comply with their applicable terms and policies.
                    You are solely responsible for the content you publish and for maintaining required permissions and accounts.
                  </p>
                </div>
              </div>
            </section>

            {/* Section 5: Payments & Subscriptions */}
            <section className="pb-10 border-b border-gray-200" id="payments">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                5. Payments, Subscriptions, and Renewals
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div className="bg-blue-50 border-l-4 border-blue-600 p-4 rounded">
                  <p className="font-semibold text-blue-900 mb-2">Available Plans:</p>
                  <ul className="space-y-2 text-blue-800">
                    <li><strong>Free:</strong> R0/month - 10 posts</li>
                    <li><strong>Starter:</strong> R399/month - 50 posts</li>
                    <li><strong>Professional:</strong> R999/month - 150 posts</li>
                    <li><strong>Business:</strong> R1,999/month - 500 posts</li>
                    <li><strong>Enterprise:</strong> R3,999/month - Unlimited posts</li>
                  </ul>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">5.1. Billing</p>
                  <ul className="mt-1 list-disc list-inside space-y-1">
                    <li>All plans are billed in advance on a recurring monthly basis</li>
                    <li>We use Paystack as our third-party payment processor</li>
                    <li>All prices are in South African Rand (ZAR) and include applicable taxes</li>
                  </ul>
                </div>
                <div className="bg-yellow-50 border-l-4 border-yellow-600 p-4 rounded">
                  <p className="font-semibold text-yellow-900">5.2. Automatic Renewal</p>
                  <p className="mt-1 text-yellow-800">
                    <strong>Your subscription will automatically renew</strong> at the end of each billing cycle unless you cancel it
                    through your account's billing portal before the renewal date.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">5.3. Price Changes</p>
                  <p className="mt-1">
                    We reserve the right to change plan prices and will provide you with at least 30 days' notice of any such change.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">5.4. Refunds</p>
                  <p className="mt-1">
                    Payments are non-refundable, and we do not provide refunds or credits for partially used subscription periods.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">5.5. Upgrades, Downgrades, and Cancellations</p>
                  <p className="mt-1">Plan changes take effect immediately; charges are prorated where applicable. Cancellation takes effect at period end.</p>
                </div>
              </div>
            </section>

            {/* Section 5A: Service Changes & Availability */}
            <section className="pb-10 border-b border-gray-200" id="service-changes">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                5A. Service Changes & Availability
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>Features may change, be added, or removed over time. We may temporarily suspend the Service for maintenance or emergencies.</p>
                <p>We will make reasonable efforts to notify you of material changes that adversely affect your use.</p>
              </div>
            </section>

            {/* Section 6: Termination */}
            <section className="pb-10 border-b border-gray-200" id="termination">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                6. Termination
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div>
                  <p className="font-semibold text-gray-900">6.1. Termination by You</p>
                  <p className="mt-1">
                    You may cancel your subscription at any time from your billing portal. Cancellation will take effect
                    at the end of the current billing period.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">6.2. Termination by Us</p>
                  <p className="mt-1">
                    We may suspend or terminate your account immediately, without prior notice, for a breach of these Terms
                    (especially the Acceptable Use Policy).
                  </p>
                </div>
              </div>
            </section>

            {/* Section 7: Disclaimers */}
            <section className="pb-10 border-b border-gray-200" id="disclaimers">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                7. Disclaimers & Limitation of Liability
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <div>
                  <p className="font-semibold text-gray-900">7.1. "As Is" Service</p>
                  <p className="mt-1">
                    The Service is provided "as is" and "as available" without any warranties, express or implied.
                  </p>
                </div>
                <div className="bg-yellow-50 border-l-4 border-yellow-600 p-4 rounded">
                  <p className="font-semibold text-yellow-900">7.2. AI Content Disclaimer</p>
                  <p className="mt-1 text-yellow-800">
                    The content generated by our AI is for informational purposes only and is not a substitute for professional advice.
                    <strong> You are solely responsible for reviewing, editing, and verifying the accuracy of all Generated Content before use.</strong>
                    We make no guarantees as to the accuracy, completeness, or reliability of the Generated Content.
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-gray-900">7.3. Limitation of Liability</p>
                  <p className="mt-1">
                    To the maximum extent permitted by applicable law, our total aggregate liability for any and all claims arising from
                    or related to the Service shall not exceed the <strong>greater of R1,000 (one thousand South African Rand) or the
                    total fees actually paid by you for the Service in the twelve (12) months immediately preceding the event giving
                    rise to the claim</strong>. In no event are we liable for indirect, incidental, special, exemplary, punitive, or
                    consequential damages, or loss of profits, revenues, data, or goodwill, whether based on contract, tort, strict
                    liability, or any other legal theory, even if we have been advised of the possibility of such damages.
                  </p>
                </div>
              </div>
            </section>

            {/* Section 7A: Indemnification */}
            <section className="pb-10 border-b border-gray-200" id="indemnification">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                7A. Indemnification
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  You agree to indemnify and hold {siteConfig.companyLegalName} harmless from any claims, liabilities, damages, and expenses
                  (including reasonable attorneys’ fees) arising out of or related to your use of the Service, your content, or your violation of these Terms.
                </p>
              </div>
            </section>

            {/* Section 8: Governing Law */}
            <section className="pb-10 border-b border-gray-200" id="governing-law">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                8. Governing Law & Dispute Resolution
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  These Terms shall be governed by and construed in accordance with the laws of the Republic of South Africa,
                  including the Consumer Protection Act 68 of 2008, the Protection of Personal Information Act 4 of 2013 (POPIA),
                  and the Electronic Communications and Transactions Act 25 of 2002 (ECTA), without regard to conflict of law principles.
                </p>
                <p>
                  Any dispute arising from or in connection with these Terms or your use of the Service shall be subject to
                  the exclusive jurisdiction of the <strong>Western Cape Division of the High Court of South Africa</strong>,
                  Cape Town, South Africa.
                </p>
                <p>
                  We encourage resolving disputes through good faith discussions before pursuing legal action.
                </p>
              </div>
            </section>

            {/* Section 9: Changes to Terms */}
            <section className="pb-10 border-b border-gray-200" id="changes">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                9. Changes to These Terms
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  We may update these Terms from time to time. We will notify you of significant changes via email
                  or through a prominent notice on the Service.
                </p>
                <p>
                  Continued use of the Service after changes constitutes acceptance of the updated Terms.
                </p>
              </div>
            </section>

            {/* Section 9A: Third-Party Services */}
            <section className="pb-10 border-b border-gray-200" id="third-party-services">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                9A. Third‑Party Services
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  The Service integrates with third‑party services (e.g., payment processors, authentication providers, social networks).
                  Your use of those services is governed by their terms and privacy policies. We are not responsible for third‑party services.
                </p>
              </div>
            </section>

            {/* Section 9B: Force Majeure */}
            <section className="pb-10 border-b border-gray-200" id="force-majeure">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                9B. Force Majeure
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  We are not liable for any delay or failure to perform resulting from causes beyond our reasonable control, including but not limited to
                  acts of God, internet failures, outages of third‑party providers, government actions, or labor disputes.
                </p>
              </div>
            </section>

            {/* Section 9C: Miscellaneous */}
            <section className="pb-10 border-b border-gray-200" id="miscellaneous">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                9C. Miscellaneous
              </h2>
              <div className="mt-6 space-y-2 text-gray-700">
                <p><strong>Severability:</strong> If any provision is unenforceable, the remainder remains in effect.</p>
                <p><strong>Assignment:</strong> You may not assign these Terms without our consent; we may assign them as part of a merger, acquisition, or sale of assets.</p>
                <p><strong>Waiver:</strong> A waiver of any term is not a waiver of any other term.</p>
                <p><strong>Entire Agreement:</strong> These Terms, together with our Privacy and Cookie Policies, constitute the entire agreement between you and us regarding the Service.</p>
                <p><strong>Survival:</strong> Sections that by their nature should survive termination will survive, including ownership, disclaimers, indemnification, and limitations of liability.</p>
              </div>
            </section>

            {/* Section 10: Contact */}
            <section className="pb-0" id="contact">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                10. Contact Information
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>If you have questions about these Terms, please contact us at:</p>
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-6 rounded-lg border border-blue-200">
                  <p className="text-gray-800">
                    <strong className="text-blue-900">Company:</strong> {siteConfig.companyLegalName}<br/>
                    <strong className="text-blue-900">Email:</strong> {siteConfig.emails.legal}<br/>
                    <strong className="text-blue-900">Address:</strong> {siteConfig.address.full}
                  </p>
                </div>
              </div>
            </section>
          </div>

          {/* Footer */}
          <div className="bg-gray-50 border-t border-gray-200 px-8 py-6">
            <div className="flex flex-wrap gap-6 justify-center text-sm">
              <Link to="/legal/terms" className="text-blue-600 hover:text-blue-700 font-medium">
                Terms of Service
              </Link>
              <span className="text-gray-300">•</span>
              <Link to="/legal/privacy" className="text-gray-600 hover:text-blue-600 font-medium">
                Privacy Policy
              </Link>
              <span className="text-gray-300">•</span>
              <Link to="/legal/cookies" className="text-gray-600 hover:text-blue-600 font-medium">
                Cookie Policy
              </Link>
              <span className="text-gray-300">•</span>
              <a
                href="https://artemisinnovations.co.za/legal/paia-manual"
                target="_blank"
                rel="noopener noreferrer"
                className="text-gray-600 hover:text-blue-600 font-medium"
              >
                PAIA Manual
              </a>
              <span className="text-gray-300">•</span>
              <button
                type="button"
                onClick={() => {
                  try {
                    window.dispatchEvent(new CustomEvent('open-cookie-settings'));
                  } catch (e) {
                    // no-op
                  }
                }}
                className="text-gray-600 hover:text-blue-600 font-medium underline-offset-2 hover:underline focus:outline-none focus:ring-2 focus:ring-blue-400 rounded px-1"
              >
                Cookie Settings
              </button>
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
