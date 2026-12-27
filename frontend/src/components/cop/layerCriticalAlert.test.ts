import { describe, expect, it } from "vitest"
import { isCriticalAlert } from "./layerFeatures"

describe("isCriticalAlert", () => {
  it("sismos: solo magnitud 7 o mayor", () => {
    expect(isCriticalAlert("sismos_igp", { magnitud: 7.2 })).toBe(true)
    expect(isCriticalAlert("sismos_igp", { magnitud: 7 })).toBe(true)
    expect(isCriticalAlert("sismos_igp", { magnitud: 6.9 })).toBe(false)
    expect(isCriticalAlert("sismos_igp", {})).toBe(false)
  })

  it("SUTRAN: solo tránsito interrumpido", () => {
    expect(isCriticalAlert("vias_sutran", { tipo_estado: "interrumpido" })).toBe(true)
    expect(isCriticalAlert("vias_sutran", { tipo_estado: "restringido" })).toBe(false)
    expect(isCriticalAlert("vias_sutran", { tipo_estado: "normal" })).toBe(false)
  })

  it("INDECI: solo evaluación ALARMA", () => {
    expect(isCriticalAlert("indeci_emergencias", { evaluacion: "ALARMA" })).toBe(true)
    expect(isCriticalAlert("indeci_emergencias", { evaluacion: "ALERTA" })).toBe(false)
  })

  it("bomberos y capas sin regla no tienen elementos críticos automáticos", () => {
    expect(isCriticalAlert("bomberos", { estado: "ATENDIENDO", tipo: "Incendio" })).toBe(false)
    expect(isCriticalAlert("capa_desconocida", { magnitud: 9 })).toBe(false)
  })
})
