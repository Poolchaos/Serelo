/**
 * Privacy Policy Page
 * POPIA and GDPR compliant privacy policy for South African company
 */
import { useEffect } from 'react';

export function PrivacyPolicyPage() {
  useEffect(() => {
    document.title = 'Privacy Policy - Serelo';
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="bg-white shadow-sm rounded-lg p-8">
          <div className="max-w-3xl mx-auto">
            <h1 className="text-3xl font-bold text-gray-900 mb-8">Privacy Policy</h1>

            <div className="prose prose-lg max-w-none">
              <p className="text-gray-600 mb-6">
                <strong>Last updated:</strong> October 11, 2025
              </p>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">1. Introduction</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  This Privacy Policy explains how [Company Name] ("we", "us", or "our") collects,
                  uses, and protects your personal information when you use Serelo ("Service").
                </p>
                <p className="text-gray-700 leading-relaxed">
                  We are committed to protecting your privacy and complying with the Protection of
                  Personal Information Act (POPIA) and other applicable data protection laws.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">2. Information We Collect</h2>

                <div className="mb-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-3">Account Information</h3>
                  <ul className="list-disc list-inside text-gray-700 space-y-2">
                    <li>Name and email address (required for account creation)</li>
                    <li>Password (stored in encrypted form)</li>
                    <li>Account preferences and settings</li>
                    <li>Subscription and billing information</li>
                  </ul>
                </div>

                <div className="mb-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-3">Usage Information</h3>
                  <ul className="list-disc list-inside text-gray-700 space-y-2">
                    <li>Content you create, edit, or upload to the Service</li>
                    <li>Projects, sources, and exported content</li>
                    <li>Usage patterns and feature interactions</li>
                    <li>Error logs and diagnostic information</li>
                  </ul>
                </div>

                <div className="mb-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-3">Technical Information</h3>
                  <ul className="list-disc list-inside text-gray-700 space-y-2">
                    <li>IP address and approximate location</li>
                    <li>Browser type and version</li>
                    <li>Device information and operating system</li>
                    <li>Session data and cookies</li>
                  </ul>
                </div>

                <div className="mb-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-3">Payment Information</h3>
                  <ul className="list-disc list-inside text-gray-700 space-y-2">
                    <li>Billing address and payment method details</li>
                    <li>Transaction history and invoice data</li>
                    <li>Payment information is processed securely by Paystack</li>
                  </ul>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">3. How We Use Your Information</h2>
                <p className="text-gray-700 leading-relaxed mb-4">We use your information to:</p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>Provide and improve the Service</li>
                  <li>Process your account registration and authentication</li>
                  <li>Generate AI-powered content based on your requests</li>
                  <li>Process payments and manage subscriptions</li>
                  <li>Send important service updates and notifications</li>
                  <li>Provide customer support and respond to inquiries</li>
                  <li>Analyze usage patterns to improve our Service</li>
                  <li>Detect and prevent fraud or abuse</li>
                  <li>Comply with legal obligations</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">4. Legal Basis for Processing (POPIA Compliance)</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Under POPIA, we process your personal information based on:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li><strong>Consent:</strong> You have given explicit consent for specific purposes</li>
                  <li><strong>Contract:</strong> Processing is necessary to perform our contract with you</li>
                  <li><strong>Legitimate Interest:</strong> For improving our Service and preventing fraud</li>
                  <li><strong>Legal Obligation:</strong> To comply with applicable laws and regulations</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">5. Information Sharing and Disclosure</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We do not sell your personal information. We may share information in these limited circumstances:
                </p>

                <div className="space-y-4">
                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Service Providers</h3>
                    <p className="text-gray-700 leading-relaxed">
                      We work with trusted third-party service providers who help us operate the Service:
                    </p>
                    <ul className="list-disc list-inside text-gray-700 space-y-1 mt-2">
                      <li>Paystack for payment processing</li>
                      <li>OpenAI for AI content generation</li>
                      <li>Cloud hosting providers for data storage</li>
                      <li>Email service providers for communications</li>
                    </ul>
                  </div>

                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Legal Requirements</h3>
                    <p className="text-gray-700 leading-relaxed">
                      We may disclose information when required by law, court order, or to protect
                      our rights and the safety of our users.
                    </p>
                  </div>

                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">Business Transfers</h3>
                    <p className="text-gray-700 leading-relaxed">
                      In the event of a merger, acquisition, or sale of assets, user information
                      may be transferred to the new entity.
                    </p>
                  </div>
                </div>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">6. Data Security</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We implement appropriate technical and organizational measures to protect your information:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>Encryption of data in transit and at rest</li>
                  <li>Regular security assessments and updates</li>
                  <li>Access controls and employee training</li>
                  <li>Secure hosting infrastructure</li>
                  <li>Regular backups and disaster recovery procedures</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">7. Your Rights</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Under POPIA and other applicable laws, you have the following rights:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li><strong>Access:</strong> Request a copy of your personal information</li>
                  <li><strong>Correction:</strong> Update or correct inaccurate information</li>
                  <li><strong>Deletion:</strong> Request deletion of your personal information</li>
                  <li><strong>Restriction:</strong> Limit how we process your information</li>
                  <li><strong>Portability:</strong> Receive your data in a portable format</li>
                  <li><strong>Objection:</strong> Object to certain types of processing</li>
                  <li><strong>Withdraw Consent:</strong> Withdraw consent where processing is based on consent</li>
                </ul>
                <p className="text-gray-700 leading-relaxed mt-4">
                  To exercise these rights, please contact us at privacy@serelo.com.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">8. Data Retention</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We retain your information for as long as necessary to provide the Service and comply with legal obligations:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>Account information: Until account deletion plus 30 days</li>
                  <li>Content and projects: Until account deletion or manual removal</li>
                  <li>Billing records: 7 years as required by South African law</li>
                  <li>Usage logs: 12 months for security and analytics</li>
                  <li>Support communications: 3 years</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">9. Cookies and Tracking</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We use cookies and similar technologies to:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>Maintain your login session</li>
                  <li>Remember your preferences</li>
                  <li>Analyze website usage</li>
                  <li>Improve Service performance</li>
                </ul>
                <p className="text-gray-700 leading-relaxed mt-4">
                  You can control cookie settings through your browser preferences.
                  See our Cookie Policy for more details.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">10. International Data Transfers</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  Some of our service providers may be located outside South Africa.
                  When we transfer data internationally, we ensure appropriate safeguards are in place:
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-2">
                  <li>Adequacy decisions or appropriate safeguards</li>
                  <li>Standard contractual clauses</li>
                  <li>Certification schemes or codes of conduct</li>
                </ul>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">11. Children's Privacy</h2>
                <p className="text-gray-700 leading-relaxed">
                  The Service is not intended for children under 18. We do not knowingly collect
                  personal information from children. If we learn that we have collected information
                  from a child, we will delete it promptly.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">12. Changes to This Policy</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  We may update this Privacy Policy from time to time. We will notify you of
                  significant changes via email or through the Service.
                </p>
                <p className="text-gray-700 leading-relaxed">
                  Continued use of the Service after changes constitutes acceptance of the updated policy.
                </p>
              </section>

              <section className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">13. Contact Information</h2>
                <p className="text-gray-700 leading-relaxed mb-4">
                  If you have questions about this Privacy Policy or want to exercise your rights, contact us at:
                </p>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <p className="text-gray-700">
                    <strong>Privacy Officer:</strong> privacy@serelo.com<br/>
                    <strong>General Contact:</strong> support@serelo.com<br/>
                    <strong>Address:</strong> [Company Address], South Africa
                  </p>
                </div>
                <p className="text-gray-700 leading-relaxed mt-4">
                  You also have the right to lodge a complaint with the Information Regulator of South Africa
                  if you believe we have not complied with data protection laws.
                </p>
              </section>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}