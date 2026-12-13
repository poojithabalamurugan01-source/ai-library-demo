import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // The production build goes straight into the back end, which serves it.
  build: { outDir: '../backend/static', emptyOutDir: true },
  server: {
    port: 5173,
    strictPort: true,
    // In development the back end runs separately on port 8000.
    // In production FastAPI serves the built files, so no proxy is needed.
    proxy: { '/api': 'http://localhost:8000' },
  },
})
