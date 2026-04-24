import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', 'ui-sans-serif', 'system-ui'],
        serif: ['"Newsreader"', 'ui-serif', 'Georgia'],
      },
      colors: {
        background: {
          dark: '#020204',
          light: '#F9FAFB',
        },
        panel: {
          dark: '#0A0A0C',
          light: '#FFFFFF',
        },
      },
      backgroundImage: {
        'brand-gradient': 'linear-gradient(135deg, #6366F1 0%, #A855F7 100%)',
        'glass-glow': 'radial-gradient(600px circle at var(--x) var(--y), rgba(99,102,241,0.1), transparent 40%)',
      },
    },
  },
  plugins: [],
} satisfies Config;
