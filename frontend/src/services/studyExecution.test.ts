import { describe, it, expect } from "vitest"
import {
  aMs, artefactosDesdeTexto, ayudaArtefactos, desfaseServidorMs, etiquetaEvaluacion, formatoHMS, formatoMS,
  segundosDesde, segundosHastaPlazo, textoPlazo,
} from "./studyExecution"

const INICIO = "2026-12-01T09:00:00"
const t = (seg: number) => aMs(INICIO) + seg * 1000

describe("formato del cronómetro", () => {
  it("hh:mm:ss para la sesión", () => {
    expect(formatoHMS(0)).toBe("00:00:00")
    expect(formatoHMS(3725)).toBe("01:02:05")
    expect(formatoHMS(-4)).toBe("00:00:00")
  })

  it("mm:ss para tareas e información, aunque pase de 59 minutos", () => {
    expect(formatoMS(90)).toBe("01:30")
    expect(formatoMS(4500)).toBe("75:00")
  })

  it("el texto del plazo cambia de signo al vencer", () => {
    expect(textoPlazo(192)).toBe("quedan 03:12")
    expect(textoPlazo(-45)).toBe("vencido 00:45")
  })
})

describe("tiempos desde la hora del servidor", () => {
  it("el desfase compara el reloj del servidor con el del navegador", () => {
    const relojCliente = 1_000_000
    const d = new Date(relojCliente + 5000)
    const pad = (n: number, w = 2) => String(n).padStart(w, "0")
    const ahoraServidor = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}.${pad(d.getMilliseconds(), 3)}`
    expect(desfaseServidorMs(ahoraServidor, relojCliente)).toBeCloseTo(5000, -1)
  })

  it("segundos transcurridos desde el inicio, sin valores negativos", () => {
    expect(segundosDesde(INICIO, t(90))).toBe(90)
    expect(segundosDesde(INICIO, t(-10))).toBe(0)
  })

  it("el plazo de una información es el inicio más los minutos del plazo", () => {
    expect(segundosHastaPlazo(INICIO, 10, t(0))).toBe(600)
    expect(segundosHastaPlazo(INICIO, 10, t(600))).toBe(0)
    expect(segundosHastaPlazo(INICIO, 10, t(645))).toBe(-45)
  })

  it("acepta microsegundos en la hora que llega del servidor", () => {
    expect(aMs("2026-12-01T09:00:00.123456")).toBe(aMs("2026-12-01T09:00:00.123"))
  })
})

describe("artefactosDesdeTexto", () => {
  it("separa por coma o espacio y descarta vacíos", () => {
    expect(artefactosDesdeTexto(" inc-12, ev-7  obj-3 ,")).toEqual(["inc-12", "ev-7", "obj-3"])
    expect(artefactosDesdeTexto("")).toEqual([])
  })
})

describe("textos de evaluación", () => {
  it("etiqueta la evaluación automática en español", () => {
    expect(etiquetaEvaluacion("correcta")).toBe("correcta")
    expect(etiquetaEvaluacion("incompleta")).toBe("incompleta")
    expect(etiquetaEvaluacion("sin_evaluar")).toBe("sin evaluar")
    expect(etiquetaEvaluacion(null)).toBe("sin evaluar")
  })

  it("explica qué poner en artefactos según el tipo de tarea", () => {
    expect(ayudaArtefactos("consulta")).toMatch(/Claves de semilla/)
    expect(ayudaArtefactos("registro")).toMatch(/IDs de los incidentes/)
  })
})
