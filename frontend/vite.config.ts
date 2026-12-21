import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// EdgeFootball AI — PWA build.
// The dev server binds to 0.0.0.0 so the Arena/Cloudflare preview proxy works;
// allowedHosts is opened for the same reason.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    allowedHosts: true,
  },
  preview: {
    host: "0.0.0.0",
    port: 4173,
    allowedHosts: true,
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
