import { defineConfig } from "@playwright/test";

const externalUrl = process.env.P41_TEST_URL;
const baseURL = externalUrl ?? "http://localhost:5173";

export default defineConfig({
  testDir: "./tests",
  workers: 2,
  expect: { timeout: 3000 },
  use: { baseURL, colorScheme: "light", trace: "off", actionTimeout: 3000 },
  webServer: externalUrl
    ? undefined
    : { command: "npm run dev", url: baseURL, reuseExistingServer: false },
});
