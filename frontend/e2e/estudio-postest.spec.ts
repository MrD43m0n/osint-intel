import { test, expect, type Page, type Route } from "@playwright/test"

/**
 * E2E del postest en la plataforma: el operador trabaja en SUTRAN con el panel flotante y el observador
 * sigue y cierra el ejercicio.
 *
 * Igual que el resto de la suite, la red se simula con page.route(). El servidor simulado solo da por
 * hecha la tarea si la pantalla de SUTRAN envió antes el incidente correcto. Los 20 ejercicios se
 * resuelven contra el backend real en backend/tests/test_study_platform.py.
 */

const INICIO = "2026-12-01T09:00:00"
const tarea = (id: number, orden: number, extra: Record<string, unknown>) => ({
  id, orden, perfil: "operador", estado: "pendiente", inicio: null as string | null, fin: null, duracion_seg: null as number | null,
  correcta_final: null as boolean | null, ...extra,
})

function crearServidor() {
  const s = {
    estado: "preparada", importados: [] as string[], respuesta: "", calculado: false,
    tareas: [
      tarea(11, 1, { tipo: "registro", modulo: "sutran", accion: "importar_fuente", instruccion: "Registra la interrupción en Ricardo Palma", guia: "Abre SUTRAN" }),
      tarea(12, 2, { tipo: "consulta", modulo: "sutran", accion: "consulta", instruccion: "¿Cuántas vías están interrumpidas?", guia: "Busca en SUTRAN" }),
    ],
  }
  const vista = () => {
    const completadas = s.tareas.filter((t) => t.estado === "completada").length
    return {
      id: 1, codigo: "E01", template_id: 1, version: 3, titulo: "Huaico", escenario: "Tras lluvias intensas", integrada: true,
      fase: "postest", participante_codigo: "P02", oficial_codigo: null, observador: "admin", modo_captura: "sistema",
      estado: s.estado, demo: false, region: "EST-S001", inicio: s.estado === "preparada" ? null : INICIO, fin: null, ahora: "2026-12-01T09:01:00",
      contadores: { total_tareas: 2, tarea_actual: 1, en_curso: false, completadas, incompletas: 0, correctas: completadas, incorrectas: 0, informaciones_total: 1, informaciones_verificadas: 0 },
      tareas: s.tareas, semillas: [], registros: [{ id: 21, clave: "E01-R01", descripcion: "Vía", fuente_origen: "E01-S01", integrado_final: s.estado === "cerrada" ? true : null }],
      infos: [{ id: 31, clave: "E01-I01", descripcion: "Ubicación", plazo_min: 10, minuto_disponible: s.estado === "cerrada" ? 1.5 : null, a_tiempo: s.estado === "cerrada" ? true : null, confirmado_por: null }],
    }
  }

  const conectar = async (page: Page) => {
    const json = (route: Route, cuerpo: unknown, status = 200) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(cuerpo) })
    await page.route("**/api/**", (route) => json(route, []))
    await page.route("**/api/c2/incidents**", (route) => {
      if (route.request().method() !== "POST") return json(route, { incidents: [], total: 0, page: 1, page_size: 50 })
      s.importados.push(String(route.request().postDataJSON().external_id))
      return json(route, { id: "inc-1" }, 201)
    })
    await page.route("**/api/sutran/alertas**", (route) => json(route, {
      normal: [], restringido: [], interrumpido: [{
        id: "E01-S01", tipo_estado: "interrumpido", motivo: "CLIMATOLOGICO", evento: "Huaico sobre la calzada", afectacion: "km 38",
        nombre_carretera: "Carretera Central", latitud: -11.923, longitud: -76.661, fuente: "SUTRAN", codigo_via: "", ubicacion: "", ubigeo: "",
        fecha_evento: INICIO, fecha_actualizacion: INICIO }],
      numeros: { num_alertas_interrumpido: 1 }, total_alertas: 1, fecha_hora_actualizacion: INICIO }))
    await page.route("**/api/study/**", (route) => {
      const ruta = new URL(route.request().url()).pathname.replace("/api/study", "")
      if (ruta === "/status") return json(route, { enabled: true, version: "1.0.0" })
      if (ruta === "/my-session") return json(route, ["preparada", "en_curso"].includes(s.estado) ? vista() : null)
      if (ruta === "/sessions") return json(route, [vista()])
      if (ruta === "/sessions/1/start") s.estado = "en_curso"
      if (ruta === "/sessions/1/close") { s.estado = "cerrada"; s.calculado = true }
      const m = ruta.match(/tasks\/(\d+)\/(start|finish)$/)
      if (m) {
        const t = s.tareas.find((x) => x.id === Number(m[1]))!
        if (m[2] === "start") Object.assign(t, { estado: "en_curso", inicio: INICIO })
        else {
          if (t.id === 11 && !s.importados.includes("E01-S01")) return json(route, { detail: "no se encontró ninguna acción" }, 409)
          if (t.id === 12) s.respuesta = route.request().postDataJSON().respuesta
          Object.assign(t, { estado: "completada", duracion_seg: 60, correcta_final: true })
        }
      }
      if (ruta.startsWith("/sessions/1")) return json(route, vista())
      if (ruta === "/results/summary") {
        const nulo = { pretest: null, postest: null, variacion_pct: null }
        return json(route, {
          registro_min: s.calculado ? { pretest: 25.17, postest: 10, variacion_pct: -60.27 } : nulo, integracion_pct: nulo,
          consulta_min: nulo, disponibilidad_pct: nulo, n_ejercicios: { pretest: 0, postest: 0 }, pares_completos: 0, demo: false })
      }
      if (ruta === "/results/exercises") return json(route, { items: [] })
      if (ruta === "/results/progress") return json(route, { previstas: 4, realizadas: 0, participantes: [], ejercicios: [] })
      return json(route, [])
    })
  }
  return { s, conectar }
}

async function iniciarSesion(page: Page, rol: "admin" | "analyst") {
  await page.route("**/api/auth/login", (route) =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        access_token: "fake-access-token", refresh_token: "fake-refresh-token",
        user: { id: 1, username: "usuario", email: "usuario@example.com", role: rol, is_active: true },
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

test.describe("Estudio: ejercicio E01 en la plataforma", () => {
  test("el operador lo hace en los módulos y el observador lo cierra", async ({ page, browser }) => {
    const { s, conectar } = crearServidor()
    await conectar(page)
    await iniciarSesion(page, "analyst")

    const panel = page.getByRole("complementary", { name: "Ejercicio del estudio" })
    await panel.getByRole("button", { name: "Iniciar ejercicio" }).click()
    await panel.getByRole("button", { name: "Iniciar tarea" }).click()
    await expect(panel.getByText("Registra la interrupción en Ricardo Palma")).toBeVisible()

    // Sin haber hecho nada en el módulo, la tarea no se da por terminada.
    await panel.getByRole("button", { name: "Terminé" }).click()
    await expect(panel.getByRole("alert")).toContainText("no se encontró ninguna acción")

    await panel.getByRole("button", { name: "Ir a SUTRAN" }).click()
    await expect(page).toHaveURL(/\/sutran/)
    await page.locator(".leaflet-marker-icon").first().click()
    await page.getByRole("button", { name: "Importar a COP" }).click()
    await expect.poll(() => s.importados).toEqual(["E01-S01"])
    await panel.getByRole("button", { name: "Terminé" }).click()

    await panel.getByRole("button", { name: "Iniciar tarea" }).click()
    await panel.getByLabel("Respuesta (número)").fill("1")
    await panel.getByRole("button", { name: "Terminé" }).click()
    await expect(panel.getByText(/Terminaste todas las tareas/)).toBeVisible()
    expect(s.respuesta).toBe("1")

    const observador = await (await browser.newContext()).newPage()
    await conectar(observador)
    await iniciarSesion(observador, "admin")
    await observador.goto("/estudio-ejecutar")
    await observador.getByRole("button", { name: "Abrir" }).click()
    await expect(observador.getByText(/Terminadas: 2 de 2/)).toBeVisible()
    await observador.getByRole("button", { name: "Cerrar ejercicio" }).click()
    await expect(observador.getByText("✅ integrado")).toBeVisible()
    await observador.goto("/indicadores")
    await expect(observador.getByText("10.00 min")).toBeVisible()
    await observador.context().close()
  })

  test("antes de cerrar, los indicadores muestran guion y no inventan valores", async ({ page }) => {
    const { conectar } = crearServidor()
    await conectar(page)
    await iniciarSesion(page, "admin")
    await page.goto("/indicadores")
    await expect(page.getByRole("heading", { name: "Indicadores del estudio" })).toBeVisible()
    await expect(page.getByText("10.00 min")).toHaveCount(0)
    await expect(page.getByText("—").first()).toBeVisible()
  })

  test("el expediente del pretest se imprime completo y sin respuestas", async ({ page }) => {
    const { conectar } = crearServidor()
    await conectar(page)
    const resumen = { id: 7, codigo: "E05", version: 1, titulo: "Bloqueo", estado: "borrador", integrada: true, n_tareas: 1, n_semillas: 60 }
    await page.route("**/api/study/templates", (route) => route.fulfill({ json: [resumen] }))
    await page.route("**/api/study/templates/7", (route) => route.fulfill({ json: {
      ...resumen, escenario: "Un camión volcado bloquea la vía",
      semillas: Array.from({ length: 60 }, (_, i) => ({ clave: `S${i}`, fuente: "SUTRAN", tipo: "via", contenido: `Dato número ${i + 1}` })),
      tareas: [{ orden: 1, tipo: "consulta", instruccion: "¿Cuál es el motivo?", modulo: "sutran", guia: "Busca en SUTRAN", clave_respuesta: { correcta: "Obras", opciones: ["Obras", "Lluvia"] } }],
      registros_requeridos: [], informaciones_requeridas: [] } }))
    await iniciarSesion(page, "admin")
    await page.goto("/estudio-ejercicios")
    await page.getByRole("combobox", { name: /^Ejercicio/ }).selectOption("7")
    await expect(page.getByText("Respuesta: Obras")).toBeVisible()

    await page.emulateMedia({ media: "print" })
    await expect(page.getByText("Alternativas: Obras · Lluvia")).toBeVisible()
    await expect(page.getByText("Respuesta: Obras")).toBeHidden()
    await expect(page.getByRole("button", { name: "Imprimir expediente" })).toBeHidden()
    // Más largo que una hoja: ningún contenedor con desplazamiento puede recortarlo.
    const recortes = await page.locator(".expediente").evaluate((el) => {
      const malos: string[] = []
      for (let e = el.parentElement; e; e = e.parentElement) {
        if (getComputedStyle(e).overflowY !== "visible" && e.scrollHeight > e.clientHeight + 1 && e !== document.documentElement) malos.push(e.className)
      }
      return malos
    })
    expect(recortes).toEqual([])
  })
})
