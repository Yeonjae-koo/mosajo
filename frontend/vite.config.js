import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",   // ✅ 백엔드 프록시
      "/health": "http://127.0.0.1:8000" // (선택) health 체크도
    }
  }
})