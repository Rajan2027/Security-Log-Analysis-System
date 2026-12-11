/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  server: {
    // Same-origin API access in development: no CORS configuration needed.
    proxy: { '/api': 'http://localhost:8000' },
  },
  build: { sourcemap: false },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    // Process CSS so tests can read stylesheet text via ?raw imports.
    css: { include: [/.+/] },
  },
});
