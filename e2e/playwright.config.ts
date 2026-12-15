import { defineConfig } from "@playwright/test"

export default defineConfig({
  testDir: "tests",
  timeout: 30000,
  expect: { timeout: 10000 },
  reporter: "list",
  use: {
    browserName: "chromium",
    headless: true,
    viewport: { width: 1280, height: 720 },
  },
})
