import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API = ["/options", "/report", "/practice", "/attacks", "/count", "/research"];

export default defineConfig({
  plugins: [react()],
  base: "./",
  // The built site is committed, so running the platform needs only Python.
  build: {
    outDir: "../clinical/web",
    emptyOutDir: true,
    rollupOptions: { output: { entryFileNames: "app.js", assetFileNames: "[name][extname]" } },
  },
  // `npm run dev` sends API calls to `python -m clinical serve`.
  server: { proxy: Object.fromEntries(API.map((path) => [path, "http://127.0.0.1:8000"])) },
});
