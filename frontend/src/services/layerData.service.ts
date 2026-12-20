import { api } from "../utils/api"

export interface LayerGeoFeature {
  id?: string
  lat?: number
  lng?: number
  name?: string
  description?: string
  radius?: number
  intensity?: number
  coordinates?: [number, number][]
  value?: number
  [key: string]: unknown
}

// Los source_endpoint guardados en el COP empiezan con "/api/..." (cop_service.py), pero
// api.get ya antepone "/api". Sin esto la petición iba a "/api/api/..." y daba 404 (PR-15).
export function normalizeEndpoint(endpoint: string): string {
  return endpoint.startsWith("/api/") ? endpoint.slice(4) : endpoint
}

// Las fuentes devuelven objetos envoltorio, no listas: {reportes:[...]}, {eventos:[...]},
// {incidents:[...]}, y SUTRAN agrupa por estado {normal, restringido, interrumpido}.
const SUTRAN_BUCKETS = ["normal", "restringido", "interrumpido"]

export function extractItems(payload: unknown): Record<string, unknown>[] {
  if (Array.isArray(payload)) return payload as Record<string, unknown>[]
  if (!payload || typeof payload !== "object") return []
  const obj = payload as Record<string, unknown>

  const buckets = SUTRAN_BUCKETS.flatMap((k) => (Array.isArray(obj[k]) ? (obj[k] as Record<string, unknown>[]) : []))
  if (buckets.length > 0) return buckets

  for (const value of Object.values(obj)) {
    if (Array.isArray(value)) return value as Record<string, unknown>[]
  }
  return []
}

export const layerDataService = {
  async fetchData(endpoint: string): Promise<LayerGeoFeature[]> {
    try {
      const payload = await api.get<unknown>(normalizeEndpoint(endpoint))
      return extractItems(payload) as LayerGeoFeature[]
    } catch {
      return []
    }
  },
}
