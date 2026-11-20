import { defineConfig } from 'vite';

export default defineConfig({
  base: './',
  define: { __CLINGFRAME_DISTRIBUTION__: '{}' },
  server: { proxy: { '/api': 'http://127.0.0.1:8768' } },
});
