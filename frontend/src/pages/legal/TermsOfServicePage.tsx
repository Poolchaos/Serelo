/**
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
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="bg-white shadow-lg rounded-lg overflow-hidden">
          {/* Title */}
          <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-8 py-8">
            <h1 className="text-4xl font-bold text-white mb-2">Terms of Service</h1>
            <p className="text-blue-100 text-sm">Last updated: October 22, 2025</p>
          </div>

          {/* Sections */}
          <div className="px-8 py-10 space-y-10">
            {/* Section 1: Acceptance */}
            <section className="pb-10 border-b border-gray-200">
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
            <section className="pb-10 border-b border-gray-200">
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
              </div>
            </section>

            {/* Section 3: User Content & IP */}
            <section className="pb-10 border-b border-gray-200">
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
              </div>
            </section>

            {/* Section 4: Acceptable Use */}
            <section className="pb-10 border-b border-gray-200">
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
              </div>
            </section>

            {/* Section 5: Payments & Subscriptions */}
            <section className="pb-10 border-b border-gray-200">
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
              </div>
            </section>

            {/* Section 6: Termination */}
            <section className="pb-10 border-b border-gray-200">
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
            <section className="pb-10 border-b border-gray-200">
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
                    To the maximum extent permitted by law, our company's liability for any damages arising from the use of the Service
                    is limited to the amount you paid for the Service in the 12 months preceding the claim.
                  </p>
                </div>
              </div>
            </section>

            {/* Section 8: Governing Law */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                8. Governing Law & Dispute Resolution
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  These Terms shall be governed by and construed in accordance with the laws of South Africa.
                </p>
                <p>
                  Any disputes arising from these Terms or your use of the Service shall be resolved in the competent courts
                  of South Africa, specifically in Pretoria, Gauteng.
                </p>
                <p>
                  We encourage resolving disputes through good faith discussions before pursuing legal action.
                </p>
              </div>
            </section>

            {/* Section 9: Changes to Terms */}
            <section className="pb-10 border-b border-gray-200">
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

            {/* Section 10: Contact */}
            <section className="pb-0">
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
            </div>
            <div className="mt-4 text-center text-xs text-gray-500">
              <p>Made in South Africa 🇿🇦 | © {new Date().getFullYear()} {siteConfig.companyLegalName}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
