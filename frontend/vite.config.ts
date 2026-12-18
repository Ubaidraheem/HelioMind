import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';
import { logoSvg } from './src/design/logo';
import { readFileSync } from 'node:fs';

const assumptions = () => readFileSync(new URL('../docs/ASSUMPTIONS.md', import.meta.url), 'utf-8');

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'heliomind-favicon',
      configureServer(server) {
        server.middlewares.use('/favicon.svg', (_request, response) => {
          response.setHeader('Content-Type', 'image/svg+xml');
          response.end(logoSvg());
        });
        server.middlewares.use('/assumptions.md', (_request, response) => {
          response.setHeader('Content-Type', 'text/markdown; charset=utf-8');
          response.end(assumptions());
        });
      },
      generateBundle() {
        this.emitFile({ type: 'asset', fileName: 'favicon.svg', source: logoSvg() });
        this.emitFile({ type: 'asset', fileName: 'assumptions.md', source: assumptions() });
      },
    },
  ],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:' + (process.env.HELIOMIND_API_PORT ?? '8000'),
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('/node_modules/zod/')) return 'validation';
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    clearMocks: true,
    restoreMocks: true,
  },
});
