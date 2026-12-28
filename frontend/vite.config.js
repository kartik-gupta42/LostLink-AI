import { defineConfig } from "vite";
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          maps: ["leaflet"],
          react: ["react", "react-dom", "react-router-dom"],
          charts: ["recharts"],
        },
      },
    },
  },
  server: {
    port: 5177,
    strictPort: true,
    proxy: { "/api": "http://127.0.0.1:8017" },
  },
});
