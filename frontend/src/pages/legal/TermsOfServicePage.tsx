/**
 * Terms of Service Page
 * Legal compliance for South African company operations
 */
import { useEffect } from 'react';

export function TermsOfServicePage() {
  useEffect(() => {
    document.title = 'Terms of Service - Serelo';
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="bg-white shadow-sm rounded-lg p-8">
          <div className="max-w-3xl mx-auto">
            <h1 className="text-3xl font-bold text-gray-900 mb-8">Terms of Service</h1>

            <div className="prose prose-lg max-w-none">
              <p className="text-gray-600 mb-6">
                <strong>Last updated:</strong> October 11, 2025
              </p>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">1. Acceptance of Terms</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  By accessing or using Serelo ("Service"), you agree to be bound by these Terms of Service ("Terms").
                  If you do not agree to these Terms, you may not use the Service.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  Serelo is operated by [Company Name], a company registered in South Africa
                  ("Company", "we", "us", or "our").
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">2. Description of Service</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Serelo is an AI-powered content generation platform that helps users create SEO-optimized content.
                  The Service includes content generation, project management, and export functionality.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  We reserve the right to modify, suspend, or discontinue the Service at any time,
                  with or without notice.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">3. User Accounts and Registration</h2>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>You must provide accurate and complete information when creating an account</li>
                  <li>You are responsible for maintaining the security of your account credentials</li>
                  <li>You must be at least 18 years old to use the Service</li>
                  <li>One person or entity may not maintain more than one account</li>
                  <li>You are responsible for all activities that occur under your account</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">4. Subscription Plans and Billing</h2>
                <div className="space-y-4">
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Free Plan:</strong> Limited to 10 posts per month at no cost.
                  </p>
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Starter Plan:</strong> R450 per month for up to 100 posts.
                  </p>
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Professional Plan:</strong> R1,200 per month for up to 250 posts.
                  </p>
                  <ul className="list-disc list-inside text-gray-700 space-y-2 mt-4">
                    <li>All prices are in South African Rand (ZAR) and include applicable taxes</li>
                    <li>Billing is processed monthly in advance via Paystack</li>
                    <li>Usage limits reset on your billing cycle date</li>
                    <li>Unused posts do not roll over to the next billing period</li>
                    <li>You may upgrade or downgrade your plan at any time</li>
                  </ul>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">5. Cancellation and Refunds</h2>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>You may cancel your subscription at any time from your account settings</li>
                  <li>Cancellation takes effect at the end of your current billing period</li>
                  <li>No refunds are provided for partial months of service</li>
                  <li>You will retain access to paid features until the end of your billing period</li>
                  <li>Free accounts may be suspended after 90 days of inactivity</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">6. Acceptable Use Policy</h2>
                <p className="text-gray-700 leading-relaxed mb-4">You agree not to:</p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>Generate content that is illegal, harmful, threatening, or offensive</li>
                  <li>Create content that infringes on intellectual property rights</li>
                  <li>Use the Service for spam, phishing, or other malicious activities</li>
                  <li>Attempt to circumvent usage limits or security measures</li>
                  <li>Share account credentials or resell access to the Service</li>
                  <li>Use automated tools to access the Service beyond normal usage</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">7. Intellectual Property</h2>
                <div className="space-y-4">
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Your Content:</strong> You retain ownership of content you create using the Service.
                    You grant us a license to store, process, and display your content as necessary to provide the Service.
                  </p>
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Generated Content:</strong> Content generated by our AI models is provided as-is.
                    You are responsible for reviewing and verifying all generated content for accuracy and appropriateness.
                  </p>
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Our IP:</strong> The Service, including its design, code, and algorithms,
                    is protected by intellectual property laws and owned by the Company.
                  </p>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">8. Privacy and Data Protection</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Your privacy is important to us. Our collection and use of personal information
                  is governed by our Privacy Policy, which is incorporated into these Terms by reference.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  We comply with the Protection of Personal Information Act (POPIA) and other applicable
                  South African data protection laws.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">9. Disclaimers and Limitations</h2>
                <div className="space-y-4">
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Service Availability:</strong> We strive to maintain high availability but do not
                    guarantee the Service will be available at all times.
                  </p>
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Content Accuracy:</strong> AI-generated content may contain errors or inaccuracies.
                    You are responsible for reviewing and verifying all content.
                  </p>
                  <p className="text-gray-700 leading-relaxed">
                    <strong>Limitation of Liability:</strong> To the maximum extent permitted by law,
                    our liability is limited to the amount you paid for the Service in the 12 months
                    preceding the claim.
                  </p>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">10. Governing Law and Disputes</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  These Terms are governed by the laws of South Africa. Any disputes will be resolved
                  in the competent courts of South Africa.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  We encourage resolving disputes through good faith discussions before pursuing legal action.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">11. Changes to Terms</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We may update these Terms from time to time. We will notify you of significant changes
                  via email or through the Service.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  Continued use of the Service after changes constitutes acceptance of the updated Terms.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">12. Contact Information</h2>
                <p className="text-gray-700 leading-relaxed">
                  If you have questions about these Terms, please contact us at:
                </p>
                <div className="mt-4 bg-gray-50 p-4 rounded-lg">
                  <p className="text-gray-700">
                    <strong>Email:</strong> legal@serelo.com<br/>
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