import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const bffTarget = process.env.VITE_BFF_TARGET || 'http://localhost:3001';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  optimizeDeps: {
    exclude: ['lucide-react'],
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: bffTarget,
        changeOrigin: true,
      },
      '/uploads': {
        target: bffTarget,
        changeOrigin: true,
      },
    },
  },
});
