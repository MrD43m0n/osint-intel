import { test, expect, type Page, type Route } from "@playwright/test"

/**
 * E2E del módulo de estudio: ejecutar E01 en postest y ver los indicadores.
 *
 * Igual que el resto de la suite, la red se simula con page.route(); el estado de la sesión vive en
 * este archivo. Los resultados de /indicadores solo aparecen después de cerrar el ejercicio, así se
 * comprueba que el cierre dispara el cálculo. El backend real se prueba a mano (ver docs/MODULO_ESTUDIO.md).
 */

const TAREAS = [
  { orden: 1, tipo: "registro", instruccion: "Registrar deslizamiento" },
  { orden: 2, tipo: "registro", instruccion: "Registrar corte de energía" },
  { orden: 3, tipo: "registro", instruccion: "Registrar vía cerrada" },
  { orden: 4, tipo: "registro", instruccion: "Registrar incendio" },
  { orden: 5, tipo: "actualizacion", instruccion: "Actualizar severidad" },
  { orden: 6, tipo: "consulta", instruccion: "Consultar claves" },
]
const INFOS = [
  { id: 31, clave: "E01-I01", descripcion: "Mapa actualizado", plazo_min: 10 },
  { id: 32, clave: "E01-I02", descripcion: "Parte de cuadrilla", plazo_min: 15 },
  { id: 33, clave: "E01-I03", descripcion: "Confirmación de vía", plazo_min: 20 },
]
const REGISTROS = [
  { id: 21, clave: "E01-R01", descripcion: "Deslizamiento", fuente_origen: "reporte" },
  { id: 22, clave: "E01-R02", descripcion: "Corte de energía", fuente_origen: "reporte" },
  { id: 23, clave: "E01-R03", descripcion: "Vía cerrada", fuente_origen: "nota" },
  { id: 24, clave: "E01-R04", descripcion: "Incendio", fuente_origen: "dato_abierto" },
]

function vistaSesion(estado: string, tareas: Record<string, unknown>[], infos: Record<string, unknown>[]) {
  const completadas = tareas.filter((t) => t.estado === "completada").length
  const enCurso = tareas.some((t) => t.estado === "en_curso")
  return {
    id: 1, codigo: "E01", template_id: 1, version: 1, fase: "postest", participante_codigo: "P02",
    oficial_codigo: null, observador: "admin", modo_captura: "sistema", estado, demo: false,
    region: "EST-S001", inicio: "2026-12-01T09:00:00", fin: null,
    ahora: new Date().toISOString().slice(0, 23),
    contadores: {
      total_tareas: tareas.length, tarea_actual: completadas + 1, en_curso: enCurso, completadas,
      incompletas: 0, correctas: 0, incorrectas: 0,
      informaciones_total: infos.length,
      informaciones_verificadas: infos.filter((i) => i.a_tiempo !== null).length,
    },
    tareas, infos,
    registros: REGISTROS.map((r) => ({ ...r, integrado_final: null })),
    semillas: [],
  }
}

async function simularBackend(page: Page) {
  let estado = "sin_sesion"
  const tareas = TAREAS.map((t, i) => ({ id: 11 + i, ...t, estado: "pendiente", duracion_seg: null, correcta_final: null, inicio: null, fin: null }))
  const infos = INFOS.map((i) => ({ ...i, minuto_disponible: null, a_tiempo: null, confirmado_por: null }))
  let calculado = false

  const json = (route: Route, cuerpo: unknown, status = 200) =>
    route.fulfill({ status, contentType: "application/json", body: JSON.stringify(cuerpo) })
  const vista = () => vistaSesion(estado, tareas, infos)

  await page.route("**/api/**", (route) => json(route, []))

  await page.route("**/api/study/**", async (route) => {
    const req = route.request()
    const url = new URL(req.url())
    const ruta = url.pathname.replace("/api/study", "")
    const metodo = req.method()

    if (ruta === "/status") return json(route, { enabled: true, version: "1.0.0" })
    if (ruta === "/templates") {
      return json(route, [{ id: 1, codigo: "E01", version: 1, titulo: "Escenario de prueba", estado: "congelado", n_tareas: 6, n_registros: 4, n_informaciones: 3 }])
    }
    if (ruta === "/participants") return json(route, [{ codigo: "P02", perfil: "operador", grado: null, activo: true }])
    if (ruta.startsWith("/participants/P02/resumen")) {
      return json(route, { ejercicios_cerrados: calculado ? 1 : 0, ejercicios_total: 1, tareas_finalizadas: tareas.filter((t) => t.estado === "completada").length })
    }
    if (ruta === "/sessions" && metodo === "GET") return json(route, estado === "sin_sesion" ? [] : [vista()])
    if (ruta === "/sessions" && metodo === "POST") { estado = "preparada"; return json(route, vista(), 201) }
    if (ruta === "/sessions/1" && metodo === "GET") return json(route, vista())
    if (ruta === "/sessions/1/start") { estado = "en_curso"; return json(route, vista()) }
    const tarea = ruta.match(/^\/sessions\/1\/tasks\/(\d+)\/(start|finish)$/)
    if (tarea) {
      const t = tareas.find((x) => x.id === Number(tarea[1]))!
      if (tarea[2] === "start") t.estado = "en_curso"
      else { t.estado = "completada"; t.duracion_seg = 60; t.correcta_final = null }
      return json(route, vista())
    }
    const info = ruta.match(/^\/sessions\/1\/infos\/(\d+)\/(available|no-disponible)$/)
    if (info) {
      const i = infos.find((x) => x.id === Number(info[1]))!
      i.a_tiempo = info[2] === "available"
      i.minuto_disponible = info[2] === "available" ? 1 : null
      return json(route, vista())
    }
    if (ruta === "/sessions/1/close") {
      estado = "cerrada"
      calculado = true
      return json(route, vista())
    }
    if (ruta === "/results/summary") {
      const valores = calculado
        ? { pretest: 25.17, postest: 10, variacion_pct: -60.27 }
        : { pretest: null, postest: null, variacion_pct: null }
      return json(route, {
        registro_min: valores, integracion_pct: { pretest: null, postest: null, variacion_pct: null },
        consulta_min: { pretest: null, postest: null, variacion_pct: null },
        disponibilidad_pct: { pretest: null, postest: null, variacion_pct: null },
        n_ejercicios: { pretest: 0, postest: calculado ? 1 : 0 }, pares_completos: 0, demo: false,
      })
    }
    if (ruta === "/results/exercises") return json(route, { items: [] })
    if (ruta === "/results/progress") {
      return json(route, { previstas: 4, realizadas: calculado ? 1 : 0, participantes: ["P02"], ejercicios: [] })
    }
    return json(route, [])
  })
}

async function iniciarSesionComoAdmin(page: Page) {
  await page.route("**/api/auth/login", (route) =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        access_token: "fake-access-token", refresh_token: "fake-refresh-token",
        user: { id: 1, username: "admin", email: "admin@example.com", role: "admin", is_active: true },
      }),
    })
  )
  await page.route("**/api/auth/check", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ authenticated: true }) })
  )
  await page.goto("/login")
  await page.getByLabel("Nombre de usuario").fill("admin")
  await page.getByLabel("Contraseña", { exact: true }).fill("admin1234")
  await page.getByRole("button", { name: "Ingresar" }).click()
  await expect(page).not.toHaveURL(/\/login/)
}

test.describe("Estudio: ejercicio E01 en postest", () => {
  test("el administrador ejecuta el ejercicio y los indicadores aparecen tras cerrar", async ({ page }) => {
    await simularBackend(page)
    await iniciarSesionComoAdmin(page)

    await page.goto("/estudio-ejecutar")
    await page.getByLabel("Ejercicio congelado").selectOption("1")
    await page.getByLabel("Participante (operador)").selectOption("P02")
    // Crear abre la sesión recién creada; no hace falta pulsar «Abrir».
    await page.getByRole("button", { name: "Crear ejercicio" }).click()

    await page.getByRole("button", { name: "Iniciar ejercicio" }).click()

    for (let n = 0; n < TAREAS.length; n++) {
      await page.getByRole("button", { name: "Iniciar tarea" }).first().click()
      await page.getByRole("button", { name: "Finalizar tarea" }).first().click()
    }
    for (let n = 0; n < INFOS.length; n++) {
      await page.getByRole("button", { name: "Información disponible" }).first().click()
    }
    await page.getByRole("button", { name: "Cerrar ejercicio" }).click()

    await page.goto("/indicadores")
    await expect(page.getByRole("heading", { name: "Indicadores del estudio" })).toBeVisible()
    await expect(page.getByText("10.00 min")).toBeVisible()
    await expect(page.getByText("-60.27 %")).toBeVisible()
    await expect(page.getByText("DEMO")).toHaveCount(0)
  })

  test("antes de cerrar, los indicadores muestran guion y no inventan valores", async ({ page }) => {
    await simularBackend(page)
    await iniciarSesionComoAdmin(page)
    await page.goto("/indicadores")
    await expect(page.getByRole("heading", { name: "Indicadores del estudio" })).toBeVisible()
    await expect(page.getByText("25.17 min")).toHaveCount(0)
    await expect(page.getByText("—").first()).toBeVisible()
  })
})
