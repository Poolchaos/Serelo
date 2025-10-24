/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../../config/site';

export function PaiaManualPage() {
  useEffect(() => {
    document.title = `PAIA Manual - ${siteConfig.productName}`;
  }, []);

  const openPrint = () => {
    try {
      window.print();
    } catch (e) {
      // no-op
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <Link to="/" className="inline-flex items-center text-sm text-gray-600 hover:text-gray-900 transition-colors">
            <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            Back to Serelo
          </Link>
          <div className="flex items-center gap-3">
            <a
              href="https://inforegulator.org.za/wp-content/uploads/2020/07/InfoRegSA-PAIA-Form02-Reg7.pdf"
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              Official PAIA Form 2
            </a>
            <button
              onClick={openPrint}
              className="inline-flex items-center text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 9V2h12v7M6 18h12a2 2 0 002-2v-5H4v5a2 2 0 002 2z" />
              </svg>
              Print / Save as PDF
            </button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div id="main-content" role="main" className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="bg-white shadow-lg rounded-lg overflow-hidden">
          {/* Title */}
          <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-8 py-8">
            <h1 className="text-4xl font-bold text-white mb-2">PAIA Manual</h1>
            <p className="text-blue-100 text-sm">Promotion of Access to Information Act (PAIA) Manual for {siteConfig.companyLegalName}</p>
          </div>

          <div className="px-8 pt-8 pb-6 border-b border-gray-200">
            <p className="text-gray-700 leading-relaxed">
              This manual is published in terms of Section 51 of the Promotion of Access to Information Act, 2000 (PAIA). It
              explains how to request access to records held by <strong>{siteConfig.companyLegalName}</strong>.
            </p>
            <p className="text-xs text-gray-500 mt-2">
              Disclaimer: This manual will be reviewed by legal counsel. We will update this page upon approval and notify users of material changes.
            </p>
          </div>

          <div className="px-8 py-10 space-y-10">
            {/* Company & Contact Details */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                1. Company & Contact Details
              </h2>
              <div className="text-gray-700 space-y-1">
                <p><strong>Company:</strong> {siteConfig.companyLegalName}</p>
                <p><strong>Registration Number:</strong> {siteConfig.registrationNumber}</p>
                <p><strong>Information Officer:</strong> Phillip-Juan van der Berg (Director)</p>
                <p><strong>Email (PAIA requests):</strong> {siteConfig.emails.privacy}</p>
                <p><strong>Address:</strong> {siteConfig.address.full}</p>
                <p><strong>Website:</strong> <a href="https://artemisinnovations.co.za" className="text-blue-700 underline hover:text-blue-800" target="_blank" rel="noopener noreferrer">artemisinnovations.co.za</a></p>
              </div>
            </section>

            {/* PAIA Guide */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">2. PAIA Guide</h2>
              <p className="text-gray-700">
                For guidance on how to use PAIA, see the official PAIA Guide published by the Information Regulator:
                {' '}<a href="https://inforegulator.org.za/wp-content/uploads/2020/07/PAIA-Guide-English_20210905.pdf" target="_blank" rel="noopener noreferrer" className="text-blue-700 underline hover:text-blue-800">PAIA Guide (English)</a>.
              </p>
            </section>

            {/* Categories of Records */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">3. Categories of Records</h2>
              <ul className="list-disc list-inside text-gray-700 space-y-1">
                <li>Statutory Records: registration docs, director registers, MOI</li>
                <li>Financial Records: financial statements, tax, accounting, banking records</li>
                <li>Personnel Records: employment contracts, employee information, payroll records</li>
                <li>Customer Records: agreements, personal data, billing, user-generated content, support correspondence</li>
                <li>Technology & Operations Records: software licenses, IP records, security/backup/DR records</li>
                <li>Marketing Records: marketing communications and consent records</li>
              </ul>
            </section>

            {/* Processing of Personal Information */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">4. Processing of Personal Information</h2>
              <div className="text-gray-700 space-y-2">
                <p><strong>Purpose:</strong> Provide our SaaS service, manage accounts, process payments, ensure security, improve services.</p>
                <p><strong>Categories:</strong> Account Information, Usage Data, Technical Data, User-Generated Content, Social Connection Data, Payment Metadata.</p>
                <p><strong>Data Sharing:</strong> Under DPAs with Paystack (ZA/EU), OpenAI (US; training disabled), Resend (US), hosting provider (EU/ZA), analytics provider (EU), error monitoring (US).</p>
                <p><strong>International Transfers:</strong> Protected using EU SCCs and, where applicable, the UK International Data Transfer Addendum. TIAs conducted as appropriate.</p>
                <p><strong>Security:</strong> Encryption in transit and at rest, strict access control, regular security assessments, HttpOnly cookies, CSRF protection.</p>
              </div>
            </section>

            {/* Request Procedure */}
            <section className="pb-10 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">5. Request Procedure</h2>
              <ol className="list-decimal list-inside text-gray-700 space-y-2">
                <li>
                  Complete the prescribed <strong>PAIA Form 2 (Request for Access to Record)</strong>:
                  {' '}<a href="https://inforegulator.org.za/wp-content/uploads/2020/07/InfoRegSA-PAIA-Form02-Reg7.pdf" target="_blank" rel="noopener noreferrer" className="text-blue-700 underline hover:text-blue-800">Official PDF</a>
                </li>
                <li>
                  Submit the completed form to the Information Officer via email: {' '}
                  <a href={`mailto:${siteConfig.emails.privacy}`} className="text-blue-700 underline hover:text-blue-800">{siteConfig.emails.privacy}</a>
                </li>
                <li>
                  Prescribed fees: Fees are set by the Information Regulator under PAIA Regulations and may change. Please consult the Regulator’s PAIA page for the current schedule before payment:{' '}
                  <a href="https://inforegulator.org.za/paia/" target="_blank" rel="noopener noreferrer" className="text-blue-700 underline hover:text-blue-800">PAIA Resources</a>.
                </li>
                <li>
                  Processing timeline: We will acknowledge receipt and respond within statutory timelines. If additional time is needed due to complexity or volume, we will notify you.
                </li>
                <li>
                  Grounds for refusal: Requests may be refused on grounds set out in PAIA (e.g., third-party privacy, confidential or commercial information, safety, privilege). Written reasons will be provided if refused.
                </li>
                <li>
                  Complaints: If dissatisfied, you may lodge a complaint with the Information Regulator using the prescribed form:{' '}
                  <a href="https://inforegulator.org.za/wp-content/uploads/2020/07/InfoRegSA-PAIA-Form05-Reg10-1.pdf" target="_blank" rel="noopener noreferrer" className="text-blue-700 underline hover:text-blue-800">Form 5 (Complaint)</a>.
                </li>
              </ol>
            </section>

            {/* Availability */}
            <section className="pb-0">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">6. Availability of the Manual</h2>
              <p className="text-gray-700">
                This manual is available on our website and can be requested from the Information Officer at the contact details provided above.
              </p>
            </section>
          </div>

          {/* Footer */}
          <div className="bg-gray-50 border-t border-gray-200 px-8 py-6">
            <div className="flex flex-wrap gap-6 justify-center text-sm">
              <Link to="/legal/terms" className="text-gray-600 hover:text-blue-600 font-medium">Terms of Service</Link>
              <span className="text-gray-300">•</span>
              <Link to="/legal/privacy" className="text-gray-600 hover:text-blue-600 font-medium">Privacy Policy</Link>
              <span className="text-gray-300">•</span>
              <Link to="/legal/cookies" className="text-gray-600 hover:text-blue-600 font-medium">Cookie Policy</Link>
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

export default PaiaManualPage;
