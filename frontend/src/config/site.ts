/**
 * Site Configuration
 * Single source of truth for company information, branding, and contact details
 */

export const siteConfig = {
  // Product & Company Names
  productName: 'Serelo',
  companyName: 'Artemis Innovations',
  companyLegalName: 'ARTEMIS INNOVATIONS (PTY) LTD',
  registrationNumber: '2023/513746/07',

  // URLs
  appUrl: 'https://app.serelo.co.za',

  // Contact Emails
  emails: {
    legal: 'legal@serelo.co.za',
    privacy: 'privacy@serelo.co.za',
    security: 'security@serelo.co.za',
    support: 'support@serelo.co.za',
    billing: 'billing@serelo.co.za',
  },

  // Registered Address
  address: {
    full: '160 Grosvenor Road, Bryanston, Sandton, Gauteng, 2191, South Africa',
    street: '160 Grosvenor Road',
    suburb: 'Bryanston',
    city: 'Sandton',
    province: 'Gauteng',
    postalCode: '2191',
    country: 'South Africa',
  },
} as const;
