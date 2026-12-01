/*
 * Vite = the tool that runs the React app in development (npm run dev)
 * and builds the final static files (npm run build).
 *
 * PROXY: in development the React app runs on http://localhost:5173 and the
 * API on http://localhost:8000. Every request to "/api/..." is forwarded to
 * the backend, so the browser thinks both are the same site (no CORS issues).
 * In Docker, Nginx does exactly the same job (see nginx.conf).
 */
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  // read .env / .env.local (and real environment variables)
  const env = loadEnv(mode, process.cwd(), "");

  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        "/api": env.VITE_PROXY_TARGET || "http://localhost:8000",
      },
    },
  };
});
