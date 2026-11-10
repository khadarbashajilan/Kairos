import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      // 'prompt': a new version waits until the user agrees to refresh, so the
      // running code is never swapped under an open tab (the DB schema may differ).
      registerType: 'prompt',
      // Offline only: no manifest or icons, so the app is not installable.
      manifest: false,
      workbox: {
        globPatterns: ['**/*.{js,css,html}'],
        cleanupOutdatedCaches: true,
      },
    }),
  ],
})
