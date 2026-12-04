import { defineConfig } from "vite";
export default defineConfig({
  build: {
    outDir: "../static/cervejaria",
    emptyOutDir: false,
    rollupOptions: {
      input: "src/app.jsx",
      output: { entryFileNames: "app.js" },
    },
  },
});
