import { readFileSync } from "node:fs";
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "KAIROS_");
  const https = env.KAIROS_TLS_CERT && env.KAIROS_TLS_KEY
    ? { cert: readFileSync(env.KAIROS_TLS_CERT), key: readFileSync(env.KAIROS_TLS_KEY) }
    : undefined;
  const proxy = { "/api": env.KAIROS_API_TARGET || "http://127.0.0.1:8080" };
  return { plugins: [react()], server: { https, proxy }, preview: { https, proxy } };
});
