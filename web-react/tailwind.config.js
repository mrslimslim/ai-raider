/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Flat Design Palette - Zinc based for neutrality and premium feel
        bg: {
          main: '#09090b', // zinc-950
          card: '#18181b', // zinc-900
          hover: '#27272a', // zinc-800
          active: '#3f3f46', // zinc-700
        },
        // Primary Accent - Vivid Blue (Apple-like)
        primary: {
          DEFAULT: '#3b82f6', // blue-500
          hover: '#2563eb',   // blue-600
          active: '#1d4ed8',  // blue-700
          subtle: 'rgba(59, 130, 246, 0.1)',
        },
        // Semantic Colors - Flat & Vibrant
        success: {
          DEFAULT: '#10b981', // emerald-500
          subtle: 'rgba(16, 185, 129, 0.1)',
        },
        warning: {
          DEFAULT: '#f59e0b', // amber-500
          subtle: 'rgba(245, 158, 11, 0.1)',
        },
        danger: {
          DEFAULT: '#ef4444', // red-500
          subtle: 'rgba(239, 68, 68, 0.1)',
        },
        // Text Colors
        content: {
          primary: '#fafafa', // zinc-50
          secondary: '#a1a1aa', // zinc-400
          tertiary: '#52525b', // zinc-600
        },
        border: {
          DEFAULT: '#27272a', // zinc-800
          hover: '#3f3f46',   // zinc-700
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Menlo', 'monospace'],
      },
      borderRadius: {
        'xl': '0.75rem',
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
      boxShadow: {
        'glow': '0 0 20px -5px rgba(59, 130, 246, 0.5)',
        'glow-sm': '0 0 10px -3px rgba(59, 130, 246, 0.3)',
      },
      animation: {
        'fade-in': 'fadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
        'slide-up': 'slideUp 0.3s cubic-bezier(0.16, 1, 0.3, 1)',
        'scale-in': 'scaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
        'pulse-subtle': 'pulseSubtle 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        scaleIn: {
          '0%': { transform: 'scale(0.95)', opacity: '0' },
          '100%': { transform: 'scale(1)', opacity: '1' },
        },
        pulseSubtle: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.8' },
        }
      },
      transitionTimingFunction: {
        'spring': 'cubic-bezier(0.175, 0.885, 0.32, 1.275)',
        'flat': 'cubic-bezier(0.16, 1, 0.3, 1)', // iOS-like snappy curve
      }
    },
  },
  plugins: [],
}
