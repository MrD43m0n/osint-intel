import { test, expect, type Page } from "@playwright/test"

/**
 * E2E del flujo de SITREP (ampliación PW-T02, ronda 13,
 * docs/audit/20_PENDING_WORK.md). El alcance mínimo original del ítem
 * ("auth → dashboard → eventos → alertas") ya está cubierto desde la
 * ronda 9 (login.spec.ts, dashboard.spec.ts, events.spec.ts,
 * alerts.spec.ts); esta suite amplía la cobertura hacia el módulo
 * SITREP (Reportes de Situación), src/pages/SitrepPage.tsx, montado en
 * la ruta `/sitrep` (src/App.tsx) y accesible desde el botón de la
 * barra lateral "SITREP" (src/components/sidebar/Sidebar.tsx).
 *
 * SitrepPage, al montar, dispara `useSitrepStore.fetchSitreps()`
 * (GET /api/sitrep/reports) — ver src/store/useSitrepStore.ts y
 * src/services/sitrep.service.ts. Al seleccionar un reporte de la
 * lista dispara `getReport` (GET /api/sitrep/reports/:id) y
 * `getReportText` (GET /api/sitrep/reports/:id/text). El botón
 * "Generar SITREP" dispara `generateSitrep` (POST
 * /api/sitrep/generate?scope=...) y, si tiene éxito, un refetch de la
 * lista.
 */

const SAMPLE_REPORT_SUMMARY = {
  id: "aaaaaaaa-1111-1111-1111-111111111111",
  title: "SITREP General — Lima Metropolitana",
  report_type: "general",
  generated_by: "analista1",
  event_ids: ["ev-1", "ev-2"],
  data_json: {},
  summary: "Incremento de incidentes de robo en el distrito de Miraflores durante la última semana.",
  risk_level: "alto",
  avg_risk_score: 62.5,
  max_risk_score: 85,
  total_events: 2,
  is_published: false,
  created_at: "2026-12-01T10:00:00Z",
}

const SAMPLE_REPORT_SUMMARY_2 = {
  id: "bbbbbbbb-2222-2222-2222-222222222222",
  title: "SITREP Últimas 24h",
  report_type: "24h",
  generated_by: "analista2",
  event_ids: ["ev-3"],
  data_json: {},
  summary: "Sin novedades de riesgo crítico en las últimas 24 horas.",
  risk_level: "bajo",
  avg_risk_score: 15,
  max_risk_score: 20,
  total_events: 1,
  is_published: false,
  created_at: "2026-12-02T08:00:00Z",
}

async function mockApiCatchAll(page: Page) {
  // Catch-all registrado primero para que cualquier llamada no mockeada
  // explícitamente reciba una lista vacía en vez de quedar colgada
  // contra un backend inexistente. Las rutas específicas registradas
  // después tienen prioridad de match.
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

async function loginAndOpenSitrep(page: Page) {
  await page.goto("/login")
  await page.getByLabel("Nombre de usuario").fill("admin")
  await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
  await page.getByRole("button", { name: "Ingresar" }).click()

  await expect(page).not.toHaveURL(/\/login/)
  await expect(page.getByLabel("Navegación principal")).toBeVisible()

  // Carga directa: navegar desde COP (ruta por defecto) con el mock catch-all
  // dejaba estado de la SPA que rompía el listado (diagnóstico en CI, d0533cd).
  await page.goto("/sitrep")
  await expect(page).toHaveURL(/\/sitrep/)
}

test.describe("SITREP", () => {
  test("tras login, el listado de SITREP carga y muestra el contador de reportes", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/sitrep/reports**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([SAMPLE_REPORT_SUMMARY, SAMPLE_REPORT_SUMMARY_2]),
      })
    )

    await loginAndOpenSitrep(page)

    await expect(page.getByText("Reportes de Situación — SITREP")).toBeVisible()
    await expect(page.getByText("2 reportes")).toBeVisible()
    await expect(page.getByRole("button", { name: /SITREP General — Lima Metropolitana/ })).toBeVisible()
    await expect(page.getByRole("button", { name: /SITREP Últimas 24h/ })).toBeVisible()
  })

  test("al seleccionar un reporte de la lista, se muestra su detalle (resumen, riesgo, eventos)", async ({
    page,
  }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/sitrep/reports**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([SAMPLE_REPORT_SUMMARY]),
      })
    )
    await page.route(`**/api/sitrep/reports/${SAMPLE_REPORT_SUMMARY.id}`, (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(SAMPLE_REPORT_SUMMARY),
      })
    )
    await page.route(`**/api/sitrep/reports/${SAMPLE_REPORT_SUMMARY.id}/text`, (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          text: "SITREP GENERAL\n\nResumen de la situación en Lima Metropolitana.",
          id: SAMPLE_REPORT_SUMMARY.id,
          title: SAMPLE_REPORT_SUMMARY.title,
        }),
      })
    )

    await loginAndOpenSitrep(page)

    await page.getByRole("button", { name: /SITREP General — Lima Metropolitana/ }).click()

    // Detalle a la derecha: título repetido (como heading) + resumen +
    // nivel de riesgo + total de eventos.
    await expect(
      page.getByRole("heading", { name: "SITREP General — Lima Metropolitana" })
    ).toBeVisible()
    await expect(
      page.getByText("Incremento de incidentes de robo en el distrito de Miraflores durante la última semana.")
    ).toBeVisible()
    // "Riesgo: alto" vive en un <span> anidado dentro de otro <span>; se
    // matchea como una sola cadena con el texto combinado para evitar la
    // ambigüedad con el badge "alto" de la lista (mismo texto corto que ya
    // causó un selector ambiguo en rondas anteriores, ver login/dashboard).
    await expect(page.getByText(/Riesgo:\s*alto/)).toBeVisible()
    await expect(page.getByText("Eventos:")).toBeVisible()
    // Texto completo (getReportText) renderizado en el <pre>; distinto del
    // resumen ya verificado arriba, confirma que se cargó el texto del
    // reporte y no solo sus metadatos.
    await expect(page.getByText("Resumen de la situación en Lima Metropolitana.", { exact: false })).toBeVisible()
  })

  test("generar un SITREP nuevo llama al endpoint de generación y refresca la lista", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    let reportsRequestCount = 0
    await page.route("**/api/sitrep/reports**", (route) => {
      reportsRequestCount += 1
      const body =
        reportsRequestCount === 1
          ? []
          : [SAMPLE_REPORT_SUMMARY]
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) })
    })
    await page.route("**/api/sitrep/generate**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(SAMPLE_REPORT_SUMMARY),
      })
    )

    await loginAndOpenSitrep(page)

    await expect(page.getByText("No hay reportes generados", { exact: false })).toBeVisible()

    await page.getByRole("button", { name: /Generar SITREP/ }).click()

    await expect(page.getByText("1 reportes")).toBeVisible()
    await expect(page.getByRole("button", { name: /SITREP General — Lima Metropolitana/ })).toBeVisible()
  })
})
