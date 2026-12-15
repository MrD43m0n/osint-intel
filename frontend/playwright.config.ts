import { defineConfig, devices } from "@playwright/test"

/**
 * Configuración mínima de Playwright para el bootstrap E2E de PW-T02
 * (docs/audit/20_PENDING_WORK.md). Alcance de esta ronda: smoke test de
 * login contra el frontend servido localmente, con las llamadas al backend
 * mockeadas a nivel de red via page.route() — no requiere Postgres/Redis/
 * Kafka ni un backend real corriendo.
 */
const PORT = 4173

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [["html", { open: "never" }]],
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: {
    // `build` se re-ejecuta siempre antes de levantar `preview` para no depender
    // de un `dist/` dejado por un paso anterior (p. ej. en un job de CI nuevo).
    command: `npm run build && npm run preview -- --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
})
