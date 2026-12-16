import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // Uncommon ports so the app doesn't clash with other local dev servers.
  server: {
    port: 5273,
    strictPort: true,
    // Local dev: proxy /api to FastAPI so no CORS setup is needed.
    proxy: { '/api': 'http://127.0.0.1:8070' },
  },
  preview: { port: 5274, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8070' } },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
  },
})
