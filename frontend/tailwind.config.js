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
