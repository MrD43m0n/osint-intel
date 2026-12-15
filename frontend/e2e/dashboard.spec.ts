import { test, expect, type Page } from "@playwright/test"

/**
 * E2E del flujo dashboard/COP tras login (ampliación PW-T02, ronda 7,
 * docs/audit/20_PENDING_WORK.md). Continúa el alcance mínimo del ítem
 * ("auth → dashboard → eventos → alertas"): el tramo de auth ya está
 * cubierto en login.spec.ts, esta suite cubre el siguiente tramo,
 * "dashboard" — en esta app el módulo COP (Puesto de Comando),
 * src/components/pages/CopPage.tsx, montado en la ruta `/cop`
 * (src/App.tsx). La ruta por defecto tras login es `/mapadelito`
 * (Mapa del Delito, otro módulo), así que navegamos explícitamente al
 * COP vía el botón de la barra lateral ("COP - Puesto de Comando"),
 * igual que lo haría un analista real.
 *
 * CopPage, al montar, dispara `useCopStore.fetchAll()` (KPIs, incidentes,
 * capas, recursos, activos críticos, geofences, impactos de ruta y
 * timeline global — ver src/store/useCopStore.ts y
 * src/services/c2.service.ts) y además abre un WebSocket real
 * (useWebSocketStore.connect(), `ws://.../c2/ws`) y el panel de
 * correlación (CorrelationPanel) pide `/c2/correlation/groups`. No hay
 * backend real en este entorno: todas las llamadas HTTP se mockean con
 * page.route(); el WebSocket simplemente falla a conectar (onerror/
 * onclose) sin romper el render, igual que ya ocurre en login.spec.ts
 * al aterrizar en el dashboard tras el login.
 */

const KPIS_WITH_DATA = {
  active_incidents: 3,
  critical_alerts: 1,
  new_events_last_hour: 2,
  affected_routes: 0,
  available_resources: 5,
  confirmed_incidents: 2,
  evaluating_incidents: 1,
  active_hotspots: 1,
}

const KPIS_EMPTY = {
  active_incidents: 0,
  critical_alerts: 0,
  new_events_last_hour: 0,
  affected_routes: 0,
  available_resources: 0,
  confirmed_incidents: 0,
  evaluating_incidents: 0,
  active_hotspots: 0,
}

const SAMPLE_INCIDENT = {
  id: "11111111-1111-1111-1111-111111111111",
  incident_type: "robo",
  title: "Robo reportado en Miraflores",
  status: "confirmed",
  severity: "high",
  confidence: 0.8,
  source_system: "noticias",
  region: "Lima",
  lat: -12.12,
  lng: -77.03,
  risk_score: 0.7,
  related_incident_ids: [],
  evidence_urls: [],
  tags: [],
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
}

async function mockApiCatchAll(page: Page) {
  // Catch-all registrado primero para que cualquier llamada no mockeada
  // explícitamente (p. ej. capas, recursos, activos críticos, geofences,
  // impactos de ruta, timeline, grupos de correlación) reciba una lista
  // vacía en vez de quedar colgada contra un backend inexistente. Las
  // rutas específicas registradas después tienen prioridad de match.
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

async function loginAndOpenCop(page: Page) {
  await page.goto("/login")
  await page.getByLabel("Nombre de usuario").fill("admin")
  await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
  await page.getByRole("button", { name: "Ingresar" }).click()

  await expect(page).not.toHaveURL(/\/login/)
  await expect(page.getByLabel("Navegación principal")).toBeVisible()

  await page.getByRole("button", { name: "COP - Puesto de Comando" }).click()
  await expect(page).toHaveURL(/\/cop/)
}

test.describe("Dashboard COP", () => {
  test("tras login, el COP carga KPIs e incidentes y los renderiza", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/c2/kpis", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(KPIS_WITH_DATA) })
    )
    await page.route("**/api/c2/incidents**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ incidents: [SAMPLE_INCIDENT], total: 1, page: 1, page_size: 20 }),
      })
    )

    await loginAndOpenCop(page)

    await expect(page.getByText("Puesto de Comando — COP")).toBeVisible()
    await expect(page.getByText("1 incidentes activos")).toBeVisible()
    // KPI card "Críticos" (critical_alerts: 1 en el mock de arriba). exact:
    // true evita el match ambiguo con el botón "Gestionar Activos Críticos".
    await expect(page.getByText("Críticos", { exact: true })).toBeVisible()
  })

  test("con datos vacíos, el COP no se rompe y muestra un estado vacío", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/c2/kpis", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(KPIS_EMPTY) })
    )
    await page.route("**/api/c2/incidents**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ incidents: [], total: 0, page: 1, page_size: 20 }),
      })
    )

    await loginAndOpenCop(page)

    await expect(page.getByText("Puesto de Comando — COP")).toBeVisible()
    await expect(page.getByText("0 incidentes activos")).toBeVisible()
    // CorrelationPanel es el panel derecho por defecto (sin incidente
    // seleccionado) y muestra este estado vacío explícito cuando no hay
    // grupos de correlación (mockeados a [] por el catch-all).
    await expect(page.getByText("No hay grupos de correlación")).toBeVisible()
  })
})
