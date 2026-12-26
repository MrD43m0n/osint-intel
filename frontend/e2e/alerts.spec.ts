import { test, expect, type Page } from "@playwright/test"

/**
 * E2E del flujo de "alertas" tras login (ampliación PW-T02, ronda 9,
 * docs/audit/20_PENDING_WORK.md). Cierra el alcance mínimo del ítem
 * ("auth → dashboard → eventos → alertas"): auth, dashboard/COP y eventos
 * ya están cubiertos en login.spec.ts, dashboard.spec.ts y events.spec.ts
 * respectivamente.
 *
 * En esta app las alertas NO viven en una página ni se obtienen por
 * polling HTTP: son un toast en tiempo real
 * (src/components/cop/LiveAlertToast.tsx, montado dentro de
 * src/components/pages/CopPage.tsx, módulo COP en `/cop`) que reacciona a
 * mensajes de un WebSocket. useWebSocketStore.connect() abre
 * `ws://<host>/c2/ws?token=...` (src/store/useWebSocketStore.ts) y, en
 * `ws.onmessage`, hace `JSON.parse(event.data)` esperando un objeto
 * `{ type, data, timestamp? }`; ese objeto se guarda tal cual en
 * `lastEvent`. LiveAlertToast lee `lastEvent` y, si `lastEvent.type` es
 * "new_alert" (severidad alta o crítica) o "new_incident", apila un toast nuevo (máx. 5) con
 * `title`/`message`/`severity` tomados de `lastEvent.data` (severity usa
 * los valores en español "critico"/"alto", ver LiveAlertToast.tsx).
 *
 * Para simular el mensaje sin un backend real, se usa
 * `page.routeWebSocket()` (Playwright 1.48+) sobre `**\/c2/ws**`: el
 * "servidor" simulado llama a `ws.send(JSON.stringify(...))` apenas se
 * establece la conexión, entregando el mensaje al `onmessage` del cliente
 * real (useWebSocketStore) tal como lo haría el backend.
 */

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

const ALERT_TITLE = "Alerta crítica: disturbios reportados en el Centro de Lima"
const ALERT_MESSAGE = "Concentración masiva no autorizada cerca de Plaza San Martín."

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

async function mockCopData(page: Page) {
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
}

async function routeCriticalAlertWs(page: Page) {
  await page.routeWebSocket("**/c2/ws**", (ws) => {
    ws.send(
      // Mismo formato que emite risk_engine/engine.py: new_alert con los campos en la raíz (PR-77).
      JSON.stringify({
        type: "new_alert",
        event_id: 1,
        title: ALERT_TITLE,
        message: ALERT_MESSAGE,
        severity: "critico",
        score: 0.9,
      })
    )
  })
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

test.describe("Alertas en tiempo real (COP)", () => {
  test("al recibir new_alert crítico por WebSocket, el COP muestra un toast de alerta", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)
    await mockCopData(page)
    await routeCriticalAlertWs(page)

    await loginAndOpenCop(page)

    await expect(page.getByText(ALERT_TITLE)).toBeVisible()
    await expect(page.getByText(ALERT_MESSAGE)).toBeVisible()
  })

  test("el botón de descartar quita el toast de alerta de la pantalla", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)
    await mockCopData(page)
    await routeCriticalAlertWs(page)

    await loginAndOpenCop(page)

    await expect(page.getByText(ALERT_TITLE)).toBeVisible()

    await page.getByRole("button", { name: "Descartar alerta" }).click()

    await expect(page.getByText(ALERT_TITLE)).not.toBeVisible()
  })
})
