// Configuración central del mapa base (tiles) de todos los mapas Leaflet de la app.
//
// Antes cada mapa tenía hardcodeado el basemap oscuro de CARTO, que ahora exige API key
// ("API KEY REQUIRED"). Aquí se define un default sin clave y se permite sobreescribirlo
// por variables de entorno de Vite (VITE_MAP_*), sin tocar código.

export interface BasemapConfig {
  url: string
  attribution: string
  maxZoom: number
  maxNativeZoom: number
}

// Esri World Dark Gray Base: mapa oscuro sin API key, conserva el aspecto "táctico" del COP.
const DEFAULT_BASEMAP: BasemapConfig = {
  url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
  attribution:
    'Tiles &copy; <a href="https://www.esri.com/">Esri</a> &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors',
  maxZoom: 18,
  maxNativeZoom: 16,
}

// Fallback si el basemap principal falla repetidamente (cuota, caída, bloqueo de red).
export const FALLBACK_BASEMAP: BasemapConfig = {
  url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  maxZoom: 19,
  maxNativeZoom: 19,
}

export interface BasemapEnv {
  VITE_MAP_TILE_URL?: string
  VITE_MAP_TILE_ATTRIBUTION?: string
  VITE_MAP_TILE_MAX_ZOOM?: string
  VITE_MAP_API_KEY?: string
}

function parseZoom(value: string | undefined): number | undefined {
  if (!value) return undefined
  const n = Number(value)
  return Number.isInteger(n) && n > 0 && n <= 24 ? n : undefined
}

// Sustituye {apiKey} en la URL. Si la URL lo exige y no hay clave, no se puede usar
// ese proveedor: se devuelve null y el llamador cae al default.
function applyApiKey(url: string, apiKey: string | undefined): string | null {
  if (!url.includes("{apiKey}")) return url
  if (!apiKey) return null
  return url.replace(/\{apiKey\}/g, encodeURIComponent(apiKey))
}

export function resolveBasemap(env: BasemapEnv = import.meta.env as unknown as BasemapEnv): BasemapConfig {
  const customUrl = env.VITE_MAP_TILE_URL?.trim()
  if (!customUrl) return DEFAULT_BASEMAP

  const url = applyApiKey(customUrl, env.VITE_MAP_API_KEY?.trim())
  if (!url) return DEFAULT_BASEMAP

  const maxNativeZoom = parseZoom(env.VITE_MAP_TILE_MAX_ZOOM) ?? DEFAULT_BASEMAP.maxNativeZoom
  return {
    url,
    attribution: env.VITE_MAP_TILE_ATTRIBUTION?.trim() || DEFAULT_BASEMAP.attribution,
    maxNativeZoom,
    maxZoom: Math.max(DEFAULT_BASEMAP.maxZoom, maxNativeZoom),
  }
}

export const BASEMAP: BasemapConfig = resolveBasemap()
