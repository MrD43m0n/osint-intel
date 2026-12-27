import { describe, it, expect } from "vitest"
import { construirPayload, formularioVacio, formularioDesdeSesion, validarFicha, aIsoLocal } from "./studyCapture"
import type { FichaForm } from "./studyCapture"
import type { StudySessionView } from "./study.service"

const sesion: StudySessionView = {
  id: 1, codigo: "E01", template_id: 1, version: 1, fase: "pretest", participante_codigo: "P01",
  oficial_codigo: null, observador: "observador", modo_captura: "manual", estado: "preparada",
  demo: false, region: "EST-S001", inicio: null, fin: null,
  tareas: [
    { id: 11, orden: 2, tipo: "consulta", perfil: "operador", instruccion: "x", estado: "pendiente",
      inicio: null, fin: null, duracion_seg: null, correcta_final: null },
    { id: 10, orden: 1, tipo: "registro", perfil: "operador", instruccion: "y", estado: "pendiente",
      inicio: null, fin: null, duracion_seg: null, correcta_final: null },
  ],
  registros: [{ id: 5, clave: "E01-R01", descripcion: "Deslizamiento", fuente_origen: "E01-S01", integrado_final: null }],
  infos: [{ id: 7, clave: "E01-I01", descripcion: "Informe", plazo_min: 10, minuto_disponible: null,
    a_tiempo: null, confirmado_por: null }],
}

function formCompleto(): FichaForm {
  const f = formularioVacio(sesion)
  f.tareas = f.tareas.map((t) => ({ ...t, inicio: "2026-12-01T09:00", fin: "2026-12-01T09:05:30", correcta: "si" }))
  f.registros = f.registros.map((r) => ({ ...r, integrado: "si" }))
  f.informaciones = f.informaciones.map((i) => ({ ...i, minuto: "9" }))
  return f
}

describe("formularioVacio", () => {
  it("ordena las tareas por orden y crea una fila por registro e información", () => {
    const f = formularioVacio(sesion)
    expect(f.tareas.map((t) => t.orden)).toEqual([1, 2])
    expect(f.registros).toHaveLength(1)
    expect(f.informaciones[0].plazoMin).toBe(10)
  })
})

describe("formularioDesdeSesion", () => {
  it("reconstruye lo guardado: horas, respuestas y minutos", () => {
    const guardada: StudySessionView = {
      ...sesion,
      tareas: sesion.tareas!.map((t) => ({
        ...t, inicio: "2026-12-01T09:00:00", fin: "2026-12-01T09:01:30.000123", correcta_final: false,
      })),
      registros: sesion.registros!.map((r) => ({ ...r, integrado_final: true })),
      infos: [
        { ...sesion.infos![0], minuto_disponible: 9, a_tiempo: true, confirmado_por: "obs" },
        { ...sesion.infos![0], clave: "E01-I02", minuto_disponible: null, a_tiempo: false, confirmado_por: "obs" },
      ] as StudySessionView["infos"],
    }
    const f = formularioDesdeSesion(guardada)
    expect(f.tareas[0]).toMatchObject({ inicio: "2026-12-01T09:00", fin: "2026-12-01T09:01:30", correcta: "no" })
    expect(f.registros[0].integrado).toBe("si")
    expect(f.informaciones[0]).toMatchObject({ minuto: "9", noDisponible: false })
  })

  it("una información nunca disponible vuelve marcada como no disponible", () => {
    const guardada: StudySessionView = {
      ...sesion,
      infos: [{ ...sesion.infos![0], minuto_disponible: null, a_tiempo: false, confirmado_por: "obs" }],
    }
    expect(formularioDesdeSesion(guardada).informaciones[0]).toMatchObject({ minuto: "", noDisponible: true })
  })

  it("una respuesta sin registrar vuelve vacía", () => {
    const f = formularioDesdeSesion(sesion)
    expect(f.tareas[0].correcta).toBe("")
    expect(f.registros[0].integrado).toBe("")
  })
})

describe("aIsoLocal", () => {
  it("agrega segundos cuando el campo no los trae", () => {
    expect(aIsoLocal("2026-12-01T09:00")).toBe("2026-12-01T09:00:00")
    expect(aIsoLocal("2026-12-01T09:00:15")).toBe("2026-12-01T09:00:15")
  })
})

describe("validarFicha", () => {
  it("acepta una ficha completa", () => {
    expect(validarFicha(formCompleto())).toEqual([])
  })

  it("exige que el fin sea posterior al inicio", () => {
    const f = formCompleto()
    f.tareas[0] = { ...f.tareas[0], fin: "2026-12-01T08:59" }
    expect(validarFicha(f)).toContain("Tarea 1: la hora de fin debe ser posterior a la de inicio.")
    f.tareas[0] = { ...f.tareas[0], fin: f.tareas[0].inicio }
    expect(validarFicha(f)).toContain("Tarea 1: la hora de fin debe ser posterior a la de inicio.")
  })

  it("pide inicio, fin y resultado de cada tarea", () => {
    const f = formCompleto()
    f.tareas[1] = { ...f.tareas[1], inicio: "", correcta: "" }
    const e = validarFicha(f)
    expect(e).toContain("Tarea 2: falta la hora de inicio o de fin.")
    expect(e).toContain("Tarea 2: indique si fue correcta.")
  })

  it("pide la decisión de cada registro", () => {
    const f = formCompleto()
    f.registros[0] = { ...f.registros[0], integrado: "" }
    expect(validarFicha(f)).toContain("Registro E01-R01: indique si fue integrado.")
  })

  it("una información sin minuto exige marcarla como no disponible", () => {
    const f = formCompleto()
    f.informaciones[0] = { ...f.informaciones[0], minuto: "" }
    expect(validarFicha(f)[0]).toMatch(/E01-I01/)
    f.informaciones[0] = { ...f.informaciones[0], noDisponible: true }
    expect(validarFicha(f)).toEqual([])
  })

  it("rechaza minutos negativos o no numéricos", () => {
    const f = formCompleto()
    f.informaciones[0] = { ...f.informaciones[0], minuto: "-3" }
    expect(validarFicha(f)).toHaveLength(1)
    f.informaciones[0] = { ...f.informaciones[0], minuto: "abc" }
    expect(validarFicha(f)).toHaveLength(1)
  })
})

describe("construirPayload", () => {
  it("traduce los campos al formato del backend", () => {
    const f = formCompleto()
    f.informaciones[0] = { ...f.informaciones[0], minuto: "", noDisponible: true }
    const p = construirPayload(f)
    expect(p.tareas[0]).toEqual({ orden: 1, inicio: "2026-12-01T09:00:00", fin: "2026-12-01T09:05:30", correcta: true })
    expect(p.registros).toEqual([{ clave: "E01-R01", integrado: true }])
    expect(p.informaciones).toEqual([{ clave: "E01-I01", minuto_disponible: null }])
  })

  it("convierte el minuto a número", () => {
    const p = construirPayload(formCompleto())
    expect(p.informaciones[0].minuto_disponible).toBe(9)
  })

  it("una respuesta 'no' llega como falso, no como vacío", () => {
    const f = formCompleto()
    f.registros[0] = { ...f.registros[0], integrado: "no" }
    expect(construirPayload(f).registros[0].integrado).toBe(false)
  })
})
