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

// Una capa de líneas o polígonos puede recibir puntos (p. ej. SUTRAN devuelve alertas con
// latitud/longitud): esos se dibujan como círculos en vez de descartarse (PR-15).
export function splitShapesAndPoints(features: LayerGeoFeature[], minVertices: number) {
  const shapes = features.filter((f) => Array.isArray(f.coordinates) && f.coordinates.length >= minVertices)
  const points = features.filter((f) => !shapes.includes(f) && f.lat != null && f.lng != null)
  return { shapes, points }
}
