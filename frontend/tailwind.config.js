/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class', // Enable manual dark mode toggle via 'dark' class on root element
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      // Accessibility-focused color palette with proper contrast
      colors: {
        // PRIMARY COLOR SYSTEM (Artemis Teal - use for all primary actions)
        primary: {
          50: '#F0FDFA',
          100: '#CCFBF1',
          200: '#99F6E4',
          300: '#5EEAD4',
          400: '#2DD4BF',
          500: '#14B8A6',  // DEFAULT primary action color
          600: '#0D9488',
          700: '#0F766E',
          800: '#115E59',
          900: '#134E4A'
        },

        // SEMANTIC STATES (standardized)
        success: {
          50: '#F0FDF4',
          100: '#DCFCE7',
          500: '#10B981',
          600: '#059669',  // Use for success states
          900: '#064E3B'
        },
        warning: {
          50: '#FFFBEB',
          100: '#FEF3C7',
          500: '#F59E0B',
          600: '#D97706',  // Use for warning states
          900: '#78350F'
        },
        error: {
          50: '#FEF2F2',
          100: '#FEE2E2',
          500: '#EF4444',
          600: '#DC2626',  // Use for error states
          900: '#7F1D1D'
        },
        info: {
          50: '#EFF6FF',
          100: '#DBEAFE',
          500: '#3B82F6',
          600: '#2563EB',  // Use for info states (non-action)
          900: '#1E3A8A'
        },

        // BRAND PALETTE (preserved for specific branding contexts)
        brand: {
          parchment: {
            DEFAULT: '#FBFBFA',
            light: '#FFFFFF',
            dark: '#F1F1EF'
          },
          stone: {
            DEFAULT: '#F1F1EF',
            light: '#F8F8F7',
            dark: '#E5E5E3'
          },
          artemis: {
            DEFAULT: '#14B8A6',  // Alias to primary-500
            light: '#5EEAD4',
            dark: '#0D9488',
            50: '#F0FDFA',
            100: '#CCFBF1',
            200: '#99F6E4',
            300: '#5EEAD4',
            400: '#2DD4BF',
            500: '#14B8A6',
            600: '#0D9488',
            700: '#0F766E',
            800: '#115E59',
            900: '#134E4A'
          },
          charcoal: {
            DEFAULT: '#2D2D2D',
            light: '#404040',
            dark: '#1A1A1A'
          }
        },

        // ACCESSIBLE HIGH-CONTRAST COLORS (preserved for WCAG AAA contexts)
        accessible: {
          'primary': '#1e40af',
          'primary-hover': '#1d4ed8',
          'secondary': '#374151',
          'secondary-hover': '#4b5563',
          'success': '#059669',
          'warning': '#d97706',
          'error': '#dc2626',
          'focus': '#3b82f6',
        }
      },

      // SPACING DESIGN TOKENS (component-specific)
      spacing: {
        'touch-target': '44px',        // WCAG minimum touch target
        'button-padding-x': '1rem',    // 16px horizontal
        'button-padding-y': '0.75rem', // 12px vertical
        'card-compact': '1rem',        // 16px (p-4)
        'card-default': '1.5rem',      // 24px (p-6)
        'card-spacious': '2rem',       // 32px (p-8)
        'section-gap': '2rem',         // 32px (space-y-8)
        'form-field-gap': '1rem',      // 16px (space-y-4)
        'icon-text-gap': '0.5rem',     // 8px (gap-2)
      },
      // Background gradients for depth
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-parchment': 'linear-gradient(135deg, #FBFBFA 0%, #F1F1EF 100%)',
        'gradient-artemis': 'linear-gradient(135deg, #14B8A6 0%, #0D9488 100%)',
        'gradient-hero': 'linear-gradient(135deg, #F0FDFA 0%, #CCFBF1 50%, #FBFBFA 100%)',
        'gradient-subtle': 'linear-gradient(to bottom right, #FBFBFA, #F1F1EF)',
      },

      // STANDARDIZED SHADOW SYSTEM
      boxShadow: {
        'sm': '0 1px 2px 0 rgba(0, 0, 0, 0.05)',          // Subtle elevation
        'DEFAULT': '0 2px 8px rgba(0, 0, 0, 0.08)',       // Standard cards
        'md': '0 4px 12px rgba(0, 0, 0, 0.1)',            // Hover states
        'lg': '0 8px 24px rgba(0, 0, 0, 0.12)',           // Modals, dropdowns
        'xl': '0 12px 40px rgba(0, 0, 0, 0.15)',          // Popovers
        'glow-primary': '0 0 20px rgba(20, 184, 166, 0.3)', // Primary action focus
        // Legacy aliases (for backward compatibility)
        'soft': '0 2px 15px rgba(0, 0, 0, 0.05)',
        'medium': '0 4px 20px rgba(0, 0, 0, 0.08)',
        'strong': '0 8px 30px rgba(0, 0, 0, 0.12)',
        'glow-artemis': '0 0 20px rgba(20, 184, 166, 0.3)',
        'inner-soft': 'inset 0 2px 4px 0 rgba(0, 0, 0, 0.06)',
      },

      // BORDER RADIUS STANDARDIZATION
      borderRadius: {
        'none': '0',
        'sm': '0.25rem',     // 4px - small elements (badges)
        'DEFAULT': '0.5rem', // 8px - buttons, inputs (STANDARD)
        'md': '0.5rem',      // 8px - alias for default
        'lg': '0.75rem',     // 12px - cards, modals
        'xl': '1rem',        // 16px - large cards
        '2xl': '1.5rem',     // 24px - hero sections
        'full': '9999px'     // Circular
      },

      // TYPOGRAPHY SCALE
      fontSize: {
        'xs': ['0.75rem', { lineHeight: '1rem' }],      // 12px - captions
        'sm': ['0.875rem', { lineHeight: '1.25rem' }],  // 14px - small text, buttons
        'base': ['1rem', { lineHeight: '1.75rem' }],    // 16px - body
        'lg': ['1.125rem', { lineHeight: '1.75rem' }],  // 18px - H4
        'xl': ['1.25rem', { lineHeight: '1.75rem' }],   // 20px - H3
        '2xl': ['1.5rem', { lineHeight: '2rem' }],      // 24px - H2
        '3xl': ['1.875rem', { lineHeight: '2.25rem' }], // 30px - H1
      },

      fontWeight: {
        normal: '400',    // Body text
        medium: '500',    // Buttons, emphasis
        semibold: '600',  // H3, H4
        bold: '700'       // H1, H2
      },
      // Animations for micro-interactions
      animation: {
        'fade-in': 'fadeIn 0.5s ease-in-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'slide-down': 'slideDown 0.4s ease-out',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'shimmer': 'shimmer 2s linear infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(20px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        slideDown: {
          '0%': { transform: 'translateY(-20px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-1000px 0' },
          '100%': { backgroundPosition: '1000px 0' },
        },
      },
      // Enhanced focus ring styles
      ringWidth: {
        '3': '3px',
      },
      ringOffsetWidth: {
        '3': '3px',
      },
      // Screen reader only utility
      screens: {
        'sr': '0px', // For screen reader only content
      },
    },
  },
  plugins: [
    // Custom plugin for accessibility utilities
    function({ addUtilities, theme }) {
      const newUtilities = {
        // Screen reader only class
        '.sr-only': {
          position: 'absolute',
          width: '1px',
          height: '1px',
          padding: '0',
          margin: '-1px',
          overflow: 'hidden',
          clip: 'rect(0, 0, 0, 0)',
          whiteSpace: 'nowrap',
          border: '0',
        },
        // Focusable screen reader only class
        '.sr-only-focusable:focus': {
          position: 'static',
          width: 'auto',
          height: 'auto',
          padding: 'inherit',
          margin: 'inherit',
          overflow: 'visible',
          clip: 'auto',
          whiteSpace: 'normal',
        },
        // High contrast focus indicators
        '.focus-accessible': {
          '&:focus-visible': {
            outline: `2px solid ${theme('colors.accessible.focus')}`,
            outlineOffset: '2px',
            borderRadius: theme('borderRadius.md'),
          }
        },
        // Skip link styles
        '.skip-link': {
          position: 'absolute',
          top: '-100px',
          left: '8px',
          backgroundColor: theme('colors.accessible.primary'),
          color: theme('colors.white'),
          padding: '8px 16px',
          textDecoration: 'none',
          borderRadius: theme('borderRadius.md'),
          fontWeight: theme('fontWeight.bold'),
          transition: 'top 0.2s ease',
          zIndex: '9999',

          '&:focus': {
            top: '8px',
          }
        },
        // Reduced motion support
        '@media (prefers-reduced-motion: reduce)': {
          '*': {
            animationDuration: '0.01ms !important',
            animationIterationCount: '1 !important',
            transitionDuration: '0.01ms !important',
          }
        },
        // High contrast mode support
        '@media (prefers-contrast: high)': {
          '.contrast-support': {
            borderWidth: '2px',
            borderColor: 'currentColor',
          }
        },
      }

      addUtilities(newUtilities)
    }
  ],
}
