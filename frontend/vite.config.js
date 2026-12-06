import { defineConfig } from "vite";
export default defineConfig({
  build: {
    outDir: "../static/loja",
    emptyOutDir: false,
    rollupOptions: {
      input: "src/app.jsx",
      output: { entryFileNames: "app.js" },
    },
  },
});
