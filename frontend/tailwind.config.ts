import type { Config } from 'tailwindcss';

import { tokens } from './src/design/tokens';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    colors: tokens.colors,
    fontFamily: {
      heading: [...tokens.fonts.heading],
      body: [...tokens.fonts.body],
    },
    extend: {},
  },
  plugins: [],
} satisfies Config;
