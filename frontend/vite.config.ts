import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Como en Vercel, la API se llama en el mismo dominio: así la cookie de sesión es del sitio
  server: { proxy: { '/api': process.env.API_LOCAL ?? 'http://localhost:8000' } },
})
