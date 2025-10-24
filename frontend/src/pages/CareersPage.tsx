/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Careers Page
 * Information about job opportunities at Artemis Innovations
 */
import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { siteConfig } from '../config/site';

export function CareersPage() {
  useEffect(() => {
    document.title = `Careers - ${siteConfig.productName}`;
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
            to="/"
            className="inline-flex items-center text-sm font-medium text-blue-600 hover:text-blue-700 transition-colors"
          >
            Back to {siteConfig.productName}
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
          <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-8 py-8">
            <h1 className="text-4xl font-bold text-white mb-2">Join Our Team</h1>
            <p className="text-blue-100 text-sm">Building the future of AI-powered content generation</p>
          </div>

          {/* Main Content */}
          <div className="px-8 py-10 space-y-8">
            {/* Current Status */}
            <section className="text-center pb-8 border-b border-gray-200">
              <div className="inline-flex items-center justify-center w-20 h-20 bg-blue-100 rounded-full mb-6">
                <svg className="w-10 h-10 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-3">No Open Positions at This Time</h2>
              <p className="text-gray-600 max-w-2xl mx-auto">
                We're currently focused on building and refining {siteConfig.productName}. While we don't have any
                open positions right now, we're always interested in connecting with talented individuals who share
                our passion for innovation.
              </p>
            </section>

            {/* About Us */}
            <section className="pb-8 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                About {siteConfig.companyName}
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  <strong>{siteConfig.companyLegalName}</strong> is a South African technology company developing
                  cutting-edge AI-powered solutions for content creation and management. Our flagship product, {siteConfig.productName},
                  helps businesses and content creators streamline their workflow and maximize their online presence.
                </p>
                <div className="bg-blue-50 border-l-4 border-blue-600 p-4 rounded">
                  <p className="font-semibold text-blue-900 mb-2">Our Mission</p>
                  <p className="text-blue-800">
                    To empower content creators and businesses with intelligent tools that make content generation
                    faster, smarter, and more effective.
                  </p>
                </div>
              </div>
            </section>

            {/* Stay Connected */}
            <section className="pb-8 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                Stay Connected
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>
                  Want to be notified when positions become available? We'd love to hear from you!
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-gradient-to-r from-green-50 to-blue-50 p-6 rounded-lg border border-green-200">
                    <h3 className="font-semibold text-gray-900 mb-2 flex items-center">
                      <svg className="w-5 h-5 text-green-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                      </svg>
                      Send Your Resume
                    </h3>
                    <p className="text-sm text-gray-600 mb-3">
                      Email us at{' '}
                      <a href={`mailto:${siteConfig.emails.support}`} className="text-blue-600 hover:text-blue-700 underline font-medium">
                        {siteConfig.emails.support}
                      </a>
                      {' '}with the subject "Future Opportunities"
                    </p>
                  </div>
                  <div className="bg-gradient-to-r from-purple-50 to-blue-50 p-6 rounded-lg border border-purple-200">
                    <h3 className="font-semibold text-gray-900 mb-2 flex items-center">
                      <svg className="w-5 h-5 text-purple-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                      </svg>
                      Follow Our Journey
                    </h3>
                    <p className="text-sm text-gray-600 mb-3">
                      Stay updated on our progress and company news by following us on social media
                    </p>
                  </div>
                </div>
              </div>
            </section>

            {/* What We Look For */}
            <section className="pb-8 border-b border-gray-200">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                What We Look For
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>When we do hire, we look for individuals who:</p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-green-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Embrace Innovation</p>
                      <p className="text-sm text-gray-600">Passionate about AI, technology, and solving real-world problems</p>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-green-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Own Their Work</p>
                      <p className="text-sm text-gray-600">Take initiative and responsibility for their projects</p>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-green-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Collaborate Effectively</p>
                      <p className="text-sm text-gray-600">Work well in small teams and communicate clearly</p>
                    </div>
                  </div>
                  <div className="flex items-start">
                    <svg className="w-6 h-6 text-green-500 mr-3 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <p className="font-semibold text-gray-900">Continuous Learning</p>
                      <p className="text-sm text-gray-600">Always improving their skills and staying current with technology</p>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            {/* Contact */}
            <section className="pb-0">
              <h2 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b-2 border-blue-600 inline-block">
                Get in Touch
              </h2>
              <div className="mt-6 space-y-4 text-gray-700">
                <p>For any career-related questions or to express your interest in future opportunities:</p>
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-6 rounded-lg border border-blue-200">
                  <p className="text-gray-800">
                    <strong className="text-blue-900">Company:</strong> {siteConfig.companyLegalName}<br/>
                    <strong className="text-blue-900">Email:</strong>{' '}
                    <a href={`mailto:${siteConfig.emails.support}`} className="text-blue-600 hover:text-blue-700 underline">
                      {siteConfig.emails.support}
                    </a><br/>
                    <strong className="text-blue-900">Location:</strong> {siteConfig.address.city}, {siteConfig.address.province}, South Africa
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
              <Link to="/contact" className="text-gray-600 hover:text-blue-600 font-medium">
                Contact Us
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
