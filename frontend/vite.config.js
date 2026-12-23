import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { nodePolyfills } from 'vite-plugin-node-polyfills';

// Kepler.gl was written for older bundlers, so it needs a few Node-style shims.
export default defineConfig({
  plugins: [react(), nodePolyfills()],
  define: { global: 'globalThis' },
});
