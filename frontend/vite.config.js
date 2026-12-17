import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000", "/cognito": "http://localhost:8000", "/config.json": "http://localhost:8000" } },
});
