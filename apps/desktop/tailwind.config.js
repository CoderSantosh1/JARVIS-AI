/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        jarvis: {
          bg: '#090B12',
          panel: '#111522',
          card: '#161B2E',
          border: '#1F2942',
          blue: '#3B82F6',
          cyan: '#06B6D4',
          violet: '#8B5CF6',
        },
      },
    },
  },
  plugins: [],
};
