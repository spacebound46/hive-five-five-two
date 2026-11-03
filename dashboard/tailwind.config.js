/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#090807',
        gold: {
          DEFAULT: '#e7b15a',
          bright: '#ffd48a',
          dim: '#a97832',
        },
        cyan: {
          DEFAULT: '#8fd8e6',
          dim: '#4f8f9c',
        },
        mint: '#7dcea0',
        rose: '#e07a86',
        paper: '#f3ecdf',
        mute: '#a89a88',
      },
      fontFamily: {
        display: ['Syne', 'Outfit', 'sans-serif'],
        sans: ['Outfit', 'ui-sans-serif', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        glass: '0 18px 50px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,232,196,0.06)',
      },
    },
  },
  plugins: [],
};
