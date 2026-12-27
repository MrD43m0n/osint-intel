import { describe, it, expect } from "vitest"
import { etiquetaCelda, formatoValor, formatoVariacion, variacionEsMejora } from "./studyIndicators"

describe("formato de indicadores", () => {
  it("muestra dos decimales con unidad y un guion para los nulos", () => {
    expect(formatoValor(25.17, "min")).toBe("25.17 min")
    expect(formatoValor(62.5, "%")).toBe("62.50 %")
    expect(formatoValor(null, "min")).toBe("—")
    expect(formatoValor(undefined, "%")).toBe("—")
  })

  it("muestra la variación con signo", () => {
    expect(formatoVariacion(-60.27)).toBe("-60.27 %")
    expect(formatoVariacion(12.5)).toBe("+12.50 %")
    expect(formatoVariacion(null)).toBe("—")
  })
})

describe("dirección de la mejora", () => {
  it("en D1 y D3 mejora cuando baja", () => {
    expect(variacionEsMejora("registro_min", -60.27)).toBe(true)
    expect(variacionEsMejora("registro_min", 10)).toBe(false)
    expect(variacionEsMejora("consulta_min", -5)).toBe(true)
  })

  it("en D2 y D4 mejora cuando sube", () => {
    expect(variacionEsMejora("integracion_pct", 20)).toBe(true)
    expect(variacionEsMejora("disponibilidad_pct", -10)).toBe(false)
  })

  it("sin variación o con cero no hay juicio", () => {
    expect(variacionEsMejora("registro_min", null)).toBeNull()
    expect(variacionEsMejora("integracion_pct", 0)).toBeNull()
  })
})

describe("estado de las sesiones en el avance", () => {
  it("traduce los estados y deja pendiente lo que no existe", () => {
    expect(etiquetaCelda("cerrada")).toBe("cerrada")
    expect(etiquetaCelda("en_curso")).toBe("en curso")
    expect(etiquetaCelda("pendiente")).toBe("pendiente")
    expect(etiquetaCelda("cualquier_otro")).toBe("pendiente")
  })
})
