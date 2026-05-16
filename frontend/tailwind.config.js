/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        surface: {
          950: '#06070a',
          900: '#0a0b0f',
          800: '#0f1118',
          700: '#161a24',
          600: '#1c2130',
          500: '#22283c',
        },
        sidebar: '#050608',
        accent: {
          green: '#00d4a8',
          'green-dim': '#00d4a820',
          red: '#ff4757',
          'red-dim': '#ff475720',
          blue: '#3d8ef8',
          'blue-dim': '#3d8ef820',
          amber: '#f59e0b',
          'amber-dim': '#f59e0b20',
          purple: '#a78bfa',
        },
        border: {
          subtle: '#1a2035',
          DEFAULT: '#232d45',
          strong: '#2e3a55',
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'ui-monospace', 'monospace'],
        sans: ['DM Sans', 'Inter', 'system-ui', 'sans-serif'],
        display: ['DM Sans', 'system-ui', 'sans-serif'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.25s ease-out',
        'slide-in': 'slideIn 0.2s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(4px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { opacity: '0', transform: 'translateX(-8px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
