import { test, expect, type Page } from "@playwright/test"

/**
 * E2E del flujo de Tareas (ampliación PW-T02, ronda 15,
 * docs/audit/20_PENDING_WORK.md). Continúa el alcance del ítem más allá
 * del mínimo original ("auth → dashboard → eventos → alertas"); esta
 * suite cubre el módulo de Tareas Operacionales, src/pages/TasksPage.tsx,
 * montado en la ruta `/tasks` (src/App.tsx) y accesible desde el botón
 * de la barra lateral "Tareas" (src/components/sidebar/Sidebar.tsx).
 *
 * TasksPage, al montar (y cada vez que cambian los filtros), dispara
 * `tasksService.list()` (GET /api/c2/tasks) — ver
 * src/services/tasks.service.ts. El botón "Completar" de una tarea
 * pendiente dispara `tasksService.complete` (POST
 * /api/c2/tasks/:id/complete) y refresca la lista.
 */

const SAMPLE_TASK_1 = {
  id: "task-1",
  incident_id: "inc-1",
  title: "Patrullar perímetro",
  description: "Revisar zona afectada",
  priority: "alta",
  status: "pendiente",
  assigned_to: "ALFA-1",
  created_by: "admin",
  created_at: "2026-12-01T10:00:00Z",
}

const SAMPLE_TASK_1_COMPLETED = { ...SAMPLE_TASK_1, status: "completada" }

const SAMPLE_TASK_2 = {
  id: "task-2",
  incident_id: "inc-2",
  title: "Tarea completada",
  priority: "baja",
  status: "completada",
  created_at: "2026-12-02T10:00:00Z",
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

async function loginAndOpenTasks(page: Page) {
  await page.goto("/login")
  await page.getByLabel("Nombre de usuario").fill("admin")
  await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
  await page.getByRole("button", { name: "Ingresar" }).click()

  await expect(page).not.toHaveURL(/\/login/)
  await expect(page.getByLabel("Navegación principal")).toBeVisible()

  // Carga directa (ver sitrep.spec.ts): evita el estado que deja la ruta por defecto COP.
  await page.goto("/tasks")
  await expect(page).toHaveURL(/\/tasks/)
}

test.describe("Tareas", () => {
  test("tras login, el listado de Tareas carga y muestra el contador y las tareas", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    await page.route("**/api/c2/tasks**", (route) => {
      if (route.request().method() !== "GET") return route.fallback()
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([SAMPLE_TASK_1, SAMPLE_TASK_2]),
      })
    })

    await loginAndOpenTasks(page)

    await expect(page.getByText("Tareas Operacionales")).toBeVisible()
    await expect(page.getByText("2 tareas")).toBeVisible()
    await expect(page.getByText("Patrullar perímetro")).toBeVisible()
    await expect(page.getByText("Tarea completada")).toBeVisible()
    // Badge de prioridad "Alta" de la primera tarea (span con clase
    // rounded-full). "Alta" también existe como <option> del <select>
    // de filtro de prioridad con el mismo texto corto, por eso se
    // restringe el selector a los spans de badge (mismo patrón de
    // selector ambiguo ya visto en rondas anteriores — ver
    // login/dashboard/sitrep spec).
    await expect(page.locator("span.rounded-full", { hasText: "Alta" })).toBeVisible()
  })

  test("completar una tarea pendiente llama al endpoint de completar y refresca la lista", async ({ page }) => {
    await mockApiCatchAll(page)
    await mockAuth(page)

    let tasksRequestCount = 0
    await page.route("**/api/c2/tasks**", (route) => {
      const req = route.request()
      if (req.url().includes("/complete")) {
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ ok: true, id: "task-1" }),
        })
      }
      if (req.method() !== "GET") return route.fallback()

      tasksRequestCount += 1
      const body = tasksRequestCount === 1 ? [SAMPLE_TASK_1] : [SAMPLE_TASK_1_COMPLETED]
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) })
    })

    await loginAndOpenTasks(page)

    await expect(page.getByText("Patrullar perímetro")).toBeVisible()
    await expect(page.getByRole("button", { name: "Completar" })).toBeVisible()

    await page.getByRole("button", { name: "Completar" }).click()

    // Tras completar, la tarea refrescada ya no ofrece los botones de
    // Completar/Cancelar (TasksPage solo los muestra para tareas no
    // completadas/canceladas).
    await expect(page.getByRole("button", { name: "Completar" })).not.toBeVisible()
    await expect(page.locator("span.rounded-full", { hasText: "Completada" })).toBeVisible()
  })
})
