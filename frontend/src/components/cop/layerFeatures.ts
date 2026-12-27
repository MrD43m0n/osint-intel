import type { LayerGeoFeature } from "../../services/layerData.service"

// Forma cruda de un ítem de capa: el backend usa nombres distintos según la fuente (PR-15).
export type RawLayerItem = {
  id?: string
  lat?: number | null
  latitude?: number | null
  latitud?: number | null
  lng?: number | null
  longitude?: number | null
  longitud?: number | null
  name?: string | null
  title?: string | null
  description?: string | null
  radius?: number
  geometry?: string | { radius?: number; coordinates?: unknown } | null
  coordinates?: unknown
  intensity?: number
  value?: number
  properties?: { intensity?: number; value?: number } | null
}

// geometry puede venir como texto JSON inválido; antes JSON.parse lanzaba y la capa entera quedaba vacía.
function parseGeometry(geometry: RawLayerItem["geometry"]): { radius?: number; coordinates?: unknown } {
  if (!geometry) return {}
  if (typeof geometry !== "string") return geometry
  try {
    const parsed: unknown = JSON.parse(geometry)
    return parsed && typeof parsed === "object" ? (parsed as { radius?: number; coordinates?: unknown }) : {}
  } catch {
    return {}
  }
}

export function toLayerFeature(item: RawLayerItem): LayerGeoFeature {
  const geometry = parseGeometry(item.geometry)
  const coordinates = item.coordinates ?? geometry.coordinates
  return {
    id: item.id,
    lat: item.lat ?? item.latitude ?? item.latitud ?? undefined,
    lng: item.lng ?? item.longitude ?? item.longitud ?? undefined,
    name: item.name || item.title || undefined,
    description: item.description ?? undefined,
    radius: item.radius || geometry.radius,
    coordinates: Array.isArray(coordinates) ? (coordinates as [number, number][]) : undefined,
    intensity: item.intensity || item.properties?.intensity,
    value: item.value || item.properties?.value,
  }
}

// Alerta crítica por fuente externa (criterio de negocio: solo se muestran en el COP los
// elementos en alerta crítica y los que agrega el analista). Las reglas usan los campos
// crudos de cada fuente: sismos por magnitud (>= 7, como external_persistence), SUTRAN por
// tipo_estado "interrumpido", INDECI por evaluacion "ALARMA". Bomberos no tiene nivel de
// severidad en la fuente, así que no tiene regla: solo aparece lo que agrega el analista.
const CRITICAL_RULES: Record<string, (item: Record<string, unknown>) => boolean> = {
  sismos_igp: (item) => Number(item.magnitud ?? 0) >= 7,
  vias_sutran: (item) => String(item.tipo_estado ?? "").toLowerCase() === "interrumpido",
  indeci_emergencias: (item) => String(item.evaluacion ?? "").toUpperCase() === "ALARMA",
}

export function isCriticalAlert(layerId: string, item: Record<string, unknown>): boolean {
  const rule = CRITICAL_RULES[layerId]
  return rule ? rule(item) : false
}

// Una capa de líneas o polígonos puede recibir puntos (p. ej. SUTRAN devuelve alertas con
// latitud/longitud): esos se dibujan como círculos en vez de descartarse (PR-15).
export function splitShapesAndPoints<T extends LayerGeoFeature>(features: T[], minVertices: number) {
  const shapes = features.filter((f) => Array.isArray(f.coordinates) && f.coordinates.length >= minVertices)
  const points = features.filter((f) => !shapes.includes(f) && f.lat != null && f.lng != null)
  return { shapes, points }
}

// Detalle legible de un elemento para el popup del COP. Cada fuente usa sus propios nombres de campo.
export function describeLayerItem(layerId: string, item: Record<string, unknown>): { title?: string; rows: [string, string][] } {
  const v = (k: string): string | undefined => {
    const x = item[k]
    return x === undefined || x === null || x === "" ? undefined : String(x)
  }
  const pick = (pairs: [string, string | undefined][]): [string, string][] =>
    pairs.filter((p): p is [string, string] => p[1] !== undefined)

  switch (layerId) {
    case "vias_sutran":
      return {
        title: v("evento") || v("motivo") || v("nombre_carretera"),
        rows: pick([
          ["Estado", v("estado") || v("tipo_estado")],
          ["Motivo", v("motivo")],
          ["Afectación", v("afectacion")],
          ["Carretera", v("nombre_carretera")],
          ["Fuente", v("fuente")],
          ["Actualizado", v("fecha_actualizacion")],
        ]),
      }
    case "sismos_igp":
      return {
        title: v("magnitud") ? `Sismo M${v("magnitud")}` : "Sismo",
        rows: pick([
          ["Referencia", v("referencia")],
          ["Profundidad (km)", v("profundidad")],
          ["Intensidad", v("intensidad")],
          ["Fecha", v("fecha_local")],
          ["Código", v("codigo")],
        ]),
      }
    case "indeci_emergencias":
      return {
        title: v("tipo") || "Emergencia",
        rows: pick([
          ["Evaluación", v("evaluacion")],
          ["Magnitud", v("magnitud")],
          ["Referencia", v("referencia")],
          ["Fecha", v("fecha")],
          ["Fuente", v("fuente")],
        ]),
      }
    case "bomberos":
      return {
        title: v("tipo") || "Incidente de bomberos",
        rows: pick([
          ["Detalle", v("detalle")],
          ["Estado", v("estado")],
          ["Dirección", v("direccion")],
          ["Distrito", v("distrito")],
          ["Fecha", v("fecha")],
        ]),
      }
    default:
      return { title: v("name") || v("title"), rows: [] }
  }
}
