import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return {
    plugins: [react(), tailwindcss()],
    resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
    server: {
      host: true,
      // 5173 = institution app, 5174 = student portal. (5172 = Super Admin console, in ../platform-console.)
      port: 5173,
      strictPort: false,
      // Docker Desktop on Windows does not forward file-change events into bind-mounted folders,
      // so Vite would keep serving stale modules after an edit. Polling (dev only) fixes that.
      watch: { usePolling: true, interval: 300 },
      // Host-header allow-list (IP addresses are always accepted by Vite). Hostnames beyond these
      // go in VITE_ALLOWED_HOSTS (comma separated) instead of switching the check off.
      allowedHosts: (env.VITE_ALLOWED_HOSTS || "localhost,.localhost,caddy,frontend,host.docker.internal")
        .split(",")
        .map((h) => h.trim())
        .filter(Boolean),
      // The SPA talks to the API through this proxy: same origin, so the SameSite=Strict
      // refresh cookie works in development exactly as it does behind a production gateway.
      proxy: {
        // Signed file links are opened by the browser itself (new tab, PDF.js, <video>), which cannot
        // add the dev-only tenant header. In development the proxy adds it for that route only; the
        // API still requires the token's tenant to equal it, and production resolves it from the host.
        "^/api/v1/files/": {
          target: env.VITE_DEV_PROXY_TARGET || "http://localhost:8000",
          changeOrigin: false,
          headers: { "X-Tenant-Slug": env.VITE_DEV_TENANT_SLUG || "" },
        },
        "/api": { target: env.VITE_DEV_PROXY_TARGET || "http://localhost:8000", changeOrigin: false },
      },
    },
  };
});
