import { describe, expect, it } from "vitest"
import { describeLayerItem, isCriticalAlert } from "./layerFeatures"

describe("describeLayerItem", () => {
  it("SUTRAN: muestra evento, estado, afectación y carretera", () => {
    const d = describeLayerItem("vias_sutran", {
      evento: "DERRUMBE", tipo_estado: "interrumpido", afectacion: "KM 10", nombre_carretera: "PE-3S", fuente: "PROVIAS",
    })
    expect(d.title).toBe("DERRUMBE")
    expect(d.rows).toContainEqual(["Estado", "interrumpido"])
    expect(d.rows).toContainEqual(["Carretera", "PE-3S"])
    expect(d.rows).toContainEqual(["Afectación", "KM 10"])
  })

  it("omite campos vacíos", () => {
    const d = describeLayerItem("sismos_igp", { magnitud: 7.1, referencia: "", profundidad: null })
    expect(d.title).toBe("Sismo M7.1")
    expect(d.rows.map(([label]) => label)).toEqual([])
  })

  it("capas sin descripción propia usan name", () => {
    expect(describeLayerItem("capa_manual", { name: "Puente X" })).toEqual({ title: "Puente X", rows: [] })
  })
})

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
