import { defineConfig } from "vite";

const proxy = {
  "/api": {
    target: "http://127.0.0.1:8766",
    changeOrigin: true,
  },
  "/docs": {
    target: "http://127.0.0.1:8766",
    changeOrigin: true,
  },
  "/openapi.json": {
    target: "http://127.0.0.1:8766",
    changeOrigin: true,
  },
};

export default defineConfig({
  css: {
    postcss: {
      plugins: [],
    },
  },

  server: {
    host: "127.0.0.1",
    port: 5179,
    strictPort: true,
    proxy,
  },

  preview: {
    host: "127.0.0.1",
    port: 5179,
    strictPort: true,
    proxy,
  },

  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          react: ["react", "react-dom"],
          charts: ["recharts"],
        },
      },
    },
  },
});