import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  esbuild: {
    // Runtime JSX automatique : les fichiers de test n'utilisent pas
    // d'import React explicite (plugin-react ne les transforme pas tous).
    jsx: 'automatic',
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/__tests__/setup.js'],
    // IndexedDB n'existe pas dans jsdom — polyfill pour les tests de cache.
    server_deps_inline: ['fake-indexeddb'],
    deps: { inline: ['fake-indexeddb'] },
    include: ['src/**/*.{test,spec}.{js,jsx}'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      include: ['src/**/*.{js,jsx}'],
      exclude: [
        'src/__tests__/**',
        'src/main.jsx',
        'src/index.css',
        'src/assets/**',
      ],
    },
  },
  resolve: {
    alias: {
      '@': '/src',
    },
  },
})
