import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // true 로 두면 localhost 와 같은 공유기의 다른 기기에서도 접속된다.
    host: true,
    open: false,
  },
})
