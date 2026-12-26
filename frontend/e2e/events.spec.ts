import { test, expect, type Page } from "@playwright/test"

/**
 * E2E del flujo de "eventos" tras login (ampliación PW-T02, ronda 8,
 * docs/audit/20_PENDING_WORK.md). Continúa el alcance mínimo del ítem
 * ("auth → dashboard → eventos → alertas"): auth y dashboard/COP ya están
 * cubiertos en login.spec.ts y dashboard.spec.ts respectivamente. Esta
 * suite cubre "eventos" — en esta app no hay una ruta `/eventos` dedicada;
 * la ruta de aterrizaje por defecto tras login (y cualquier ruta
 * desconocida, ver src/App.tsx) es `/mapadelito`
 * (src/components/pages/DelitoUnificadoPage.tsx), que es la visualización
 * principal de eventos/delitos de la plataforma.
 *
 * DelitoUnificadoPage, al montar, dispara (ver src/store/useDelitoStore.ts):
 *   - GET /api/datacrim/crime-types  -> { crime_types: [...] }
 *   - GET /api/datacrim/years        -> { years: [...] }
 *   - GET /api/datacrim/departments  -> { departments: [...] }
 *   - GET /api/datacrim/update-info  -> { arcgis, sidpol, mininter_page }
 *   - GET /api/datacrim/heatmap?...  -> { points: [...], total: N }
 *   - GET /api/datacrim/provinces?.. -> { provinces: [...] }
 * No hay backend real en este entorno: todas se mockean con page.route(),
 * igual que en login.spec.ts y dashboard.spec.ts.
 */

const UPDATE_INFO = {
  arcgis: { available_years: [2024], latest_year: 2024, source: "ArcGIS", url: "https://x" },
  sidpol: { start: "2020-01-01", end: "2024-12-01", source: "SIDPOL", url: "https://y" },
  mininter_page: { last_update: "2024-12-01", source: "MININTER" },
}

const SAMPLE_POINT = {
  lat: -12.05,
  lng: -77.03,
  department: "Lima",
  province: "Lima",
  district: "Miraflores",
  generic: "Robo",
  specific: "Robo agravado",
  modality: "Con arma de fuego",
}

async function mockApiCatchAll(page: Page) {
  // Catch-all registrado primero para que cualquier llamada no mockeada
  // explícitamente reciba una lista vacía en vez de quedar colgada contra
  // un backend inexistente. Las rutas específicas registradas después
  // tienen prioridad de match.
  await page.route("**/api/**", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" })
  )
}

async function mockAuth(page: Page) {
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
}

async function login(page: Page) {
  await page.goto("/login")
  await page.getByLabel("Nombre de usuario").fill("admin")
  await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
  await page.getByRole("button", { name: "Ingresar" }).click()

  await expect(page).not.toHaveURL(/\/login/)
  await expect(page.getByLabel("Navegación principal")).toBeVisible()
}

// Omitido mientras DATACRIM_ENABLED = false (src/config/features.ts): Datacrim no responde
// (ArcGIS INEI, G12) y la ruta /mapadelito está oculta. Quitar ".skip" al reactivarlo.
test.describe.skip("Eventos (Mapa del Delito)", () => {
  test("tras login, la app aterriza en /mapadelito y renderiza los eventos", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/datacrim/crime-types", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ crime_types: [{ id: "robo_agravado", name: "Robo agravado" }] }),
      })
    )
    await page.route("**/api/datacrim/years", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ years: [2024, 2023] }) })
    )
    await page.route("**/api/datacrim/departments", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ departments: ["Lima", "Cusco"] }) })
    )
    await page.route("**/api/datacrim/update-info", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(UPDATE_INFO) })
    )
    await page.route("**/api/datacrim/provinces**", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ provinces: ["Lima"] }) })
    )
    await page.route("**/api/datacrim/heatmap**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ points: [SAMPLE_POINT], total: 1 }),
      })
    )

    await login(page)

    // Aterrizaje por defecto: sin navegación manual, la raíz redirige a
    // /mapadelito (ver App.tsx, path="/" y catch-all path="*").
    await expect(page).toHaveURL(/\/mapadelito/)
    await expect(page.getByRole("heading", { name: "Mapa del Delito", level: 1 })).toBeVisible()
    await expect(page.getByText("1 denuncias")).toBeVisible()
    await expect(page.getByText("Tipos de delito")).toBeVisible()
    await expect(page.getByRole("button", { name: "Robo agravado" })).toBeVisible()
  })

  test("con datos vacíos, la página de eventos no se rompe y muestra un estado vacío", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/datacrim/crime-types", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ crime_types: [] }) })
    )
    await page.route("**/api/datacrim/years", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ years: [] }) })
    )
    await page.route("**/api/datacrim/departments", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ departments: [] }) })
    )
    await page.route("**/api/datacrim/update-info", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(UPDATE_INFO) })
    )
    await page.route("**/api/datacrim/provinces**", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ provinces: [] }) })
    )
    await page.route("**/api/datacrim/heatmap**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ points: [], total: 0 }),
      })
    )

    await login(page)

    await expect(page).toHaveURL(/\/mapadelito/)
    await expect(page.getByRole("heading", { name: "Mapa del Delito", level: 1 })).toBeVisible()
    await expect(page.getByText("0 denuncias")).toBeVisible()
    // El panel del mapa muestra el conteo de incidentes/puntos incluso sin
    // datos, en vez de romperse (src/components/map/DelitoMap.tsx).
    await expect(page.getByText("0 incidentes · 0 puntos mostrados")).toBeVisible()
    await expect(page.getByRole("button", { name: /Actualizar/ })).toBeEnabled()
  })
})
