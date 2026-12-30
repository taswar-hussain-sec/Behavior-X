import { defineConfig } from "@playwright/test";
import { randomBytes } from "node:crypto";
process.env.BX_FIXTURE_KEY ??= randomBytes(32).toString("hex");
const baseURL = "http://127.0.0.1:5173";
const api = "http://127.0.0.1:8019/api";
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 120000,
  use: { channel: "chrome", baseURL },
  webServer: [
    {
      command: "cd .. && .venv/bin/python -m frontend.e2e.server",
      url: api + "/health",
    },
    { command: "npm run dev", env: { VITE_API_BASE_URL: api }, url: baseURL },
  ],
});
