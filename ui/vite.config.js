import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

const uiRoot = dirname(fileURLToPath(import.meta.url));

export default defineConfig(({ mode }) => {
  const uiEnv = loadEnv(mode, uiRoot, '');
  const backendEnv = loadEnv(mode, resolve(uiRoot, '../converter'), '');
  const publicClientId = (viteName, backendName) =>
    process.env[viteName] || uiEnv[viteName] || process.env[backendName] || backendEnv[backendName] || '';

  const apiBaseUrlVal = process.env.VITE_API_BASE_URL || process.env.VITE_API_URL || uiEnv.VITE_API_BASE_URL || uiEnv.VITE_API_URL || '';
  const backendUrl = apiBaseUrlVal || 'http://localhost:8000';
  const wsTarget = backendUrl.replace(/^http/, 'ws');

  return {
    plugins: [react()],
    define: {
      'import.meta.env.VITE_GOOGLE_CLIENT_ID': JSON.stringify(
        publicClientId('VITE_GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_ID'),
      ),
      'import.meta.env.VITE_GITHUB_CLIENT_ID': JSON.stringify(
        publicClientId('VITE_GITHUB_CLIENT_ID', 'GITHUB_CLIENT_ID'),
      ),
      'import.meta.env.VITE_API_URL': JSON.stringify(apiBaseUrlVal),
      'import.meta.env.VITE_API_BASE_URL': JSON.stringify(apiBaseUrlVal),
    },
    server: {
      host: '0.0.0.0',
      port: parseInt(process.env.PORT || uiEnv.PORT || '3000', 10),
      proxy: {
        '/api': {
          target: backendUrl,
          changeOrigin: true,
          timeout: 120000,
          proxyTimeout: 120000,
          bypass: (req) => {
            if (/\.(js|jsx|ts|tsx|css|json|png|jpg|ico|svg)(\?.*)?$/i.test(req.url)) {
              return req.url;
            }
          }
        },
        '/ws': {
          target: wsTarget,
          ws: true,
        },
      },
    },
    build: {
      outDir: 'dist',
      sourcemap: true,
    },
  };
});