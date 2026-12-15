import { defineConfig } from "vitest/config"
import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    globals: true,
    // Excluye los specs de Playwright (PW-T02): sin esto, Vitest también intenta
    // recolectar e2e/*.spec.ts con su propio runner, y falla porque ese archivo
    // llama a test.describe() de @playwright/test, no al de Vitest.
    exclude: ["**/node_modules/**", "**/dist/**", "e2e/**"],
    coverage: {
      // `all: true` es intencional y permanente (PW-T01, ver docs/audit/20_PENDING_WORK.md):
      // sin esto, `npm run test:coverage` solo mide los archivos que los tests importan,
      // lo que infla artificialmente el % de cobertura. Con `all: true` + `include` se mide
      // siempre el % real sobre TODO `src/`, no solo el subconjunto tocado por tests.
      all: true,
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        "src/**/*.test.{ts,tsx}",
        "src/test/**",
        "src/vite-env.d.ts",
        "src/**/*.d.ts",
        "src/main.tsx",
      ],
    },
  },
})
