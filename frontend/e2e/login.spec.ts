import { test, expect } from "@playwright/test"

/**
 * Smoke test E2E de login (bootstrap PW-T02, docs/audit/20_PENDING_WORK.md).
 *
 * No hay backend real en este entorno (sin Postgres/Redis/Kafka), así que
 * todas las llamadas de red a la API se mockean con page.route(). El patrón
 * de URL replica el cliente real: `API_BASE = "/api"` en
 * src/utils/api.ts, consumido por el login de src/store/useAuthStore.ts
 * (`POST /api/auth/login`, `GET /api/auth/check`).
 *
 * La app no tiene una ruta `/login` dedicada en React Router: ProtectedRoute
 * (src/components/ProtectedRoute.tsx) renderiza LoginPage directamente,
 * sin importar la URL, mientras no haya sesión válida. Por eso navegamos a
 * `/login` explícitamente: mientras la sesión no sea válida se queda ahí
 * (ProtectedRoute no monta <Routes>), y al autenticar con éxito sí se monta
 * <Routes> y la ruta catch-all (`path="*"`) redirige a `/mapadelito`.
 */

async function mockAuthNetworkCatchAll(page: import("@playwright/test").Page) {
  // Catch-all para cualquier otra llamada a la API que dispare el dashboard
  // tras autenticar (ej. datos del mapa del delito) — evita que queden
  // peticiones reales sin responder contra un backend que no existe en este
  // entorno. Se registra primero para que las rutas específicas (login,
  // check) registradas después tengan prioridad de match.
  await page.route("**/api/**", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" })
  )
}

test.describe("Login", () => {
  test("login exitoso navega fuera de /login al dashboard", async ({ page }) => {
    await mockAuthNetworkCatchAll(page)

    await page.route("**/api/auth/login", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          access_token: "fake-access-token",
          refresh_token: "fake-refresh-token",
          user: { id: 1, username: "admin", email: "admin@example.com", role: "admin", is_active: true },
        }),
      })
    )
    await page.route("**/api/auth/check", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ authenticated: true }),
      })
    )

    await page.goto("/login")

    await expect(page.getByLabel("Nombre de usuario")).toBeVisible()

    await page.getByLabel("Nombre de usuario").fill("admin")
    await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
    await page.getByRole("button", { name: "Ingresar" }).click()

    // Tras el login la sesión queda validada por checkAuth y la app sale
    // de /login hacia el dashboard (redirect catch-all a /mapadelito).
    await expect(page).not.toHaveURL(/\/login/)
    await expect(page.getByLabel("Navegación principal")).toBeVisible()
  })

  test("login fallido muestra error y permanece en /login", async ({ page }) => {
    await mockAuthNetworkCatchAll(page)

    await page.route("**/api/auth/login", (route) =>
      route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Credenciales inválidas" }),
      })
    )

    await page.goto("/login")

    await page.getByLabel("Nombre de usuario").fill("admin")
    await page.getByLabel("Contraseña", { exact: true }).fill("wrong-password")
    await page.getByRole("button", { name: "Ingresar" }).click()

    await expect(page.getByText("Credenciales inválidas")).toBeVisible()
    await expect(page).toHaveURL(/\/login/)
    await expect(page.getByLabel("Nombre de usuario")).toBeVisible()
  })
})
