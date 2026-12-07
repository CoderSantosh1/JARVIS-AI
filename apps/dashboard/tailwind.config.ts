import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{js,ts,jsx,tsx,mdx}', './components/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        jarvis: {
          bg: '#090B12',
          panel: '#111522',
          border: '#1F2942',
        },
      },
    },
  },
  plugins: [],
};

export default config;
