/** Funciones puras para mostrar los indicadores del estudio (sin React ni red). */

export type ClaveIndicador = "registro_min" | "integracion_pct" | "consulta_min" | "disponibilidad_pct"

export interface DefinicionIndicador {
  clave: ClaveIndicador
  etiqueta: string
  unidad: "min" | "%"
  /** Dirección en la que el indicador mejora: «baja» (D1, D3) o «sube» (D2, D4). */
  mejoraSi: "baja" | "sube"
}

export const INDICADORES: DefinicionIndicador[] = [
  { clave: "registro_min", etiqueta: "D1 · Tiempo de registro y actualización", unidad: "min", mejoraSi: "baja" },
  { clave: "integracion_pct", etiqueta: "D2 · Información integrada", unidad: "%", mejoraSi: "sube" },
  { clave: "consulta_min", etiqueta: "D3 · Tiempo de consulta y recuperación", unidad: "min", mejoraSi: "baja" },
  { clave: "disponibilidad_pct", etiqueta: "D4 · Información disponible oportunamente", unidad: "%", mejoraSi: "sube" },
]

/** Valor con dos decimales y unidad. Un NULL se muestra como «—», nunca como 0. */
export function formatoValor(valor: number | null | undefined, unidad: "min" | "%"): string {
  if (valor === null || valor === undefined) return "—"
  return unidad === "%" ? `${valor.toFixed(2)} %` : `${valor.toFixed(2)} min`
}

/** Variación con signo, o «—» si no se puede calcular. */
export function formatoVariacion(variacion: number | null | undefined): string {
  if (variacion === null || variacion === undefined) return "—"
  const signo = variacion > 0 ? "+" : ""
  return `${signo}${variacion.toFixed(2)} %`
}

/** true si la variación es una mejora según la dirección del indicador; null si no se puede decidir. */
export function variacionEsMejora(clave: ClaveIndicador, variacion: number | null | undefined): boolean | null {
  if (variacion === null || variacion === undefined || variacion === 0) return null
  const definicion = INDICADORES.find((d) => d.clave === clave)
  if (!definicion) return null
  return definicion.mejoraSi === "baja" ? variacion < 0 : variacion > 0
}

export function etiquetaCelda(estado: string): string {
  switch (estado) {
    case "cerrada": return "cerrada"
    case "en_curso": return "en curso"
    case "preparada": return "preparada"
    default: return "pendiente"
  }
}
