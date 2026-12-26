import { test, expect, type Page } from "@playwright/test"

/**
 * E2E del flujo de Recursos (ampliación PW-T02, ronda 15,
 * docs/audit/20_PENDING_WORK.md). Continúa el alcance del ítem más allá
 * del mínimo original ("auth → dashboard → eventos → alertas"), ya
 * ampliado en rondas anteriores hacia SITREP (sitrep.spec.ts); esta
 * suite cubre el módulo de Recursos, src/pages/ResourcesPage.tsx,
 * montado en la ruta `/resources` (src/App.tsx) y accesible desde el
 * botón de la barra lateral "Recursos" (src/components/sidebar/Sidebar.tsx).
 *
 * ResourcesPage, al montar (y cada vez que cambian los filtros), dispara
 * `useResourceStore.fetchResources()` (GET /api/c2/resources) — ver
 * src/store/useResourceStore.ts y src/services/resources.service.ts.
 * El botón "Nuevo Recurso" abre un formulario que, al enviarse, dispara
 * `createResource` (POST /api/c2/resources) y, si tiene éxito, cierra el
 * formulario y refresca la lista.
 */

const SAMPLE_RESOURCE_1 = {
  id: "res-1",
  name: "Patrulla Alfa",
  unit_type: "patrulla",
  call_sign: "ALFA-1",
  status: "disponible",
  region: "Lima",
  operator_name: "Juan Pérez",
  equipment: ["radio", "chaleco"],
}

const SAMPLE_RESOURCE_2 = {
  id: "res-2",
  name: "Brigada Bravo",
  unit_type: "brigada",
  status: "asignado",
  assigned_incident_id: "11111111-1111-1111-1111-111111111111",
  equipment: [],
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

async function loginAndOpenResources(page: Page) {
  await page.goto("/login")
  await page.getByLabel("Nombre de usuario").fill("admin")
  await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
  await page.getByRole("button", { name: "Ingresar" }).click()

  await expect(page).not.toHaveURL(/\/login/)
  await expect(page.getByLabel("Navegación principal")).toBeVisible()

  // Carga directa (ver sitrep.spec.ts): evita el estado que deja la ruta por defecto COP.
  await page.goto("/resources")
  await expect(page).toHaveURL(/\/resources/)
}

test.describe("Recursos", () => {
  test("tras login, el listado de Recursos carga y muestra el contador y los recursos", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/c2/resources**", (route) => {
      const req = route.request()
      // El catch-all ya cubre /nearby y /assign con "[]"; aquí solo
      // respondemos al listado (GET sin sufijo adicional en la URL).
      if (req.method() !== "GET" || req.url().includes("/nearby")) return route.fallback()
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([SAMPLE_RESOURCE_1, SAMPLE_RESOURCE_2]),
      })
    })

    await loginAndOpenResources(page)

    await expect(page.getByText("Gestión de Recursos")).toBeVisible()
    await expect(page.getByText("2 recursos")).toBeVisible()
    await expect(page.getByText("Patrulla Alfa")).toBeVisible()
    await expect(page.getByText("Brigada Bravo")).toBeVisible()
    // Badge de estado "Asignado" (span con clase rounded-full dentro de
    // la tarjeta). "Asignado" también existe como <option> del <select>
    // de filtro con el mismo texto corto, por eso se restringe el
    // selector a los spans de badge (mismo patrón de selector ambiguo ya
    // visto en rondas anteriores — ver login/dashboard/sitrep spec).
    await expect(page.locator("span.rounded-full", { hasText: "Asignado" })).toBeVisible()
  })

  test("crear un recurso nuevo llama al endpoint de creación y refresca la lista", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    let resourcesRequestCount = 0
    await page.route("**/api/c2/resources**", (route) => {
      const req = route.request()
      if (req.url().includes("/nearby") || req.url().includes("/assign")) return route.fallback()

      if (req.method() === "POST") {
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ ...SAMPLE_RESOURCE_1, id: "res-new" }),
        })
      }

      resourcesRequestCount += 1
      const body = resourcesRequestCount === 1 ? [] : [SAMPLE_RESOURCE_1]
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) })
    })

    await loginAndOpenResources(page)

    await expect(page.getByText("No hay recursos registrados")).toBeVisible()

    await page.getByRole("button", { name: /Nuevo Recurso/ }).click()
    await page.getByLabel("Nombre del recurso").fill("Patrulla Charlie")
    await page.getByRole("button", { name: "Crear Recurso" }).click()

    // Tras crear con éxito el formulario se cierra y la lista se
    // refresca (segunda llamada a GET /api/c2/resources, mockeada arriba
    // con la lista con un elemento).
    await expect(page.getByLabel("Nombre del recurso")).not.toBeVisible()
    await expect(page.getByText("1 recursos")).toBeVisible()
    await expect(page.getByText("Patrulla Alfa")).toBeVisible()
  })
})
