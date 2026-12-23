import { copyFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import type { Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// GitHub Pages project site URL: https://<user>.github.io/<repo>/
const GITHUB_PAGES_BASE = '/security-scanner/'

/**
 * GitHub Pages has no SPA rewrite rules. Publishing index.html as 404.html lets
 * deep links such as /security-scanner/login boot the app instead of showing a 404.
 */
function githubPagesSpaFallback(): Plugin {
  return {
    name: 'github-pages-spa-fallback',
    apply: 'build',
    closeBundle() {
      const distDir = fileURLToPath(new URL('./dist', import.meta.url))
      copyFileSync(join(distDir, 'index.html'), join(distDir, '404.html'))
    },
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => ({
  // Production builds (and `vite preview`) use the GitHub Pages subpath;
  // local `vite` dev keeps serving from / so the existing workflow is unchanged.
  base: mode === 'production' ? GITHUB_PAGES_BASE : '/',
  plugins: [react(), tailwindcss(), githubPagesSpaFallback()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
}))
