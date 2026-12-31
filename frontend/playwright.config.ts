import { defineConfig, devices } from "@playwright/test";

const PORT = 8799;
export const LARGE_PORT = 8797;

// Builds a demo config into its output_dir, then serves it. The SPA lands at
// /latest/ (the deploy alias).
function demoServer(config: string, port: number) {
  const dbdocs = `uv run dbdocs -c docs/site/${config}.yml`;
  return {
    command: `cd .. && ${dbdocs} deploy --version e2e --alias latest && ${dbdocs} serve -p ${port}`,
    url: `http://127.0.0.1:${port}/latest/index.html`,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  };
}

export default defineConfig({
  testDir: "./test/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: `http://127.0.0.1:${PORT}/latest/`,
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [demoServer("dbdocs-demo", PORT), demoServer("tuva-demo", LARGE_PORT)],
});
