/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      // Accessibility-focused color palette with proper contrast
      colors: {
        // Serelo Brand Palette - "Quietly Confident Tool" Design System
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
            DEFAULT: '#14B8A6',  // Primary Teal - Main brand color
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
        // High contrast accessible colors
        accessible: {
          'primary': '#1e40af', // High contrast blue
          'primary-hover': '#1d4ed8',
          'secondary': '#374151', // High contrast gray
          'secondary-hover': '#4b5563',
          'success': '#059669', // High contrast green
          'warning': '#d97706', // High contrast orange
          'error': '#dc2626', // High contrast red
          'focus': '#3b82f6', // Focus indicator blue
        }
      },
      // Background gradients for depth
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-parchment': 'linear-gradient(135deg, #FBFBFA 0%, #F1F1EF 100%)',
        'gradient-artemis': 'linear-gradient(135deg, #14B8A6 0%, #0D9488 100%)',
        'gradient-hero': 'linear-gradient(135deg, #F0FDFA 0%, #CCFBF1 50%, #FBFBFA 100%)',
        'gradient-subtle': 'linear-gradient(to bottom right, #FBFBFA, #F1F1EF)',
      },
      // Soft shadow system for premium feel
      boxShadow: {
        'soft': '0 2px 15px rgba(0, 0, 0, 0.05)',
        'medium': '0 4px 20px rgba(0, 0, 0, 0.08)',
        'strong': '0 8px 30px rgba(0, 0, 0, 0.12)',
        'glow-artemis': '0 0 20px rgba(20, 184, 166, 0.3)',
        'inner-soft': 'inset 0 2px 4px 0 rgba(0, 0, 0, 0.06)',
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
