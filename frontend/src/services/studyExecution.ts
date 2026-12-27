// Cálculos del modo ejercicio del postest. Lógica pura: sin React ni red.
//
// El servidor guarda todas las horas. El navegador solo muestra el tiempo transcurrido: para no
// depender de su reloj, calcula el desfase con la hora del servidor (`ahora`) que llega en cada respuesta.

/** Milisegundos de un texto ISO del backend (sin zona). Se recorta a milisegundos por compatibilidad. */
export function aMs(iso: string): number {
  return Date.parse(iso.slice(0, 23))
}

/** Desfase en ms entre el reloj del servidor y el del navegador (servidor − navegador). */
export function desfaseServidorMs(ahoraServidorIso: string, relojClienteMs: number): number {
  return aMs(ahoraServidorIso) - relojClienteMs
}

/** Segundos transcurridos desde `desdeIso` hasta `ahoraMs` (hora del servidor). Nunca negativos. */
export function segundosDesde(desdeIso: string, ahoraMs: number): number {
  return Math.max(0, Math.floor((ahoraMs - aMs(desdeIso)) / 1000))
}

/** Segundos que faltan para el plazo de una información. Negativos cuando ya venció. */
export function segundosHastaPlazo(inicioIso: string, plazoMin: number, ahoraMs: number): number {
  const vence = aMs(inicioIso) + plazoMin * 60_000
  return Math.floor((vence - ahoraMs) / 1000)
}

/** hh:mm:ss para el cronómetro de la sesión. */
export function formatoHMS(seg: number): string {
  const s = Math.max(0, Math.floor(seg))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const r = s % 60
  return [h, m, r].map((n) => String(n).padStart(2, "0")).join(":")
}

/** mm:ss para los contadores de tarea e información. Los minutos pueden pasar de 59. */
export function formatoMS(seg: number): string {
  const s = Math.max(0, Math.floor(seg))
  const m = Math.floor(s / 60)
  const r = s % 60
  return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`
}

/** Cuenta regresiva con signo: «quedan 03:12» o «vencido 00:45». */
export function textoPlazo(segundosRestantes: number): string {
  return segundosRestantes >= 0
    ? `quedan ${formatoMS(segundosRestantes)}`
    : `vencido ${formatoMS(-segundosRestantes)}`
}

/** Texto de la evaluación automática para la lista de verificación. */
export function etiquetaEvaluacion(evaluacion: string | null | undefined): string {
  switch (evaluacion) {
    case "correcta": return "correcta"
    case "incorrecta": return "incorrecta"
    case "incompleta": return "incompleta"
    default: return "sin evaluar"
  }
}

/** Nombre y ruta de cada módulo donde se resuelve una tarea. */
export const MODULOS: Record<string, { nombre: string; ruta: string }> = {
  cop: { nombre: "Puesto de Comando (COP)", ruta: "/cop" },
  riesgo: { nombre: "Analítica de Riesgo", ruta: "/risk" },
  recursos: { nombre: "Recursos", ruta: "/resources" },
  tareas: { nombre: "Tareas", ruta: "/tasks" },
  sitrep: { nombre: "SITREP", ruta: "/sitrep" },
  bomberos: { nombre: "Bomberos", ruta: "/bomberos" },
  sutran: { nombre: "SUTRAN", ruta: "/sutran" },
  sismos: { nombre: "Sismos", ruta: "/sismos" },
  cnat: { nombre: "Tsunamis (CNAT)", ruta: "/sismos" },
  noticias: { nombre: "Noticias", ruta: "/noticias" },
}

/** Carga la aplicación de nuevo en una ruta, sin conservar datos en memoria. */
export function recargarEn(ruta: string): void {
  window.location.assign(ruta)
}

/** Mensaje del servidor si lo hay; si no, el de respaldo. */
export function mensajeError(err: unknown, respaldo: string): string {
  if (err && typeof err === "object" && "detail" in err) {
    const detalle = (err as { detail: unknown }).detail
    if (typeof detalle === "string" && detalle) return detalle
  }
  return respaldo
}
