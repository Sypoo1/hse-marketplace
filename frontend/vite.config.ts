import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const api = process.env.API_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Nginx разрешает загрузку шрифтов только с адреса магазина.
  build: { assetsInlineLimit: (path) => (path.endsWith('.woff2') ? false : undefined) },
  server: { proxy: { '/api': api, '/media': api } },
})
