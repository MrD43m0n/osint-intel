export interface BasemapOption {
  id: string
  label: string
  url: string
  /** capa transparente de rótulos (nombres de calles/avenidas) superpuesta */
  labelsUrl?: string
  labelsMaxZoom?: number
  attribution: string
  maxZoom: number
}

/**
 * Los tiles se piden al proxy local (/api/tiles/...) que los cachea en disco.
 * Motivo medido: desde esta red cada tile de Esri tarda ~350 ms, contra ~1 ms
 * desde el cache. La primera vez de cada tile se descarga; despues es local.
 *
 * NOTA: este endpoint va sin autenticacion a proposito. Leaflet carga los
 * tiles como <img src>, que no puede mandar el header Authorization.
 */
const TILE = "/api/tiles"

export const BASEMAPS: Record<string, BasemapOption> = {
  satellite: {
    id: "satellite",
    label: "Satélite",
    url: `${TILE}/satellite/{z}/{x}/{y}.png`,
    labelsUrl: `${TILE}/satellite-labels/{z}/{x}/{y}.png`,
    labelsMaxZoom: 19,
    attribution:
      'Imágenes &copy; <a href="https://www.esri.com/">Esri</a>, Maxar, Earthstar Geographics · Rótulos &copy; Esri',
    maxZoom: 19,
  },
  streets: {
    id: "streets",
    label: "Calles",
    url: `${TILE}/streets/{z}/{x}/{y}.png`,
    attribution:
      'Calles &copy; <a href="https://www.esri.com/">Esri</a> &mdash; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    maxZoom: 19,
  },
  topo: {
    id: "topo",
    label: "Topográfico",
    url: `${TILE}/topo/{z}/{x}/{y}.png`,
    attribution:
      'Topografía &copy; <a href="https://www.esri.com/">Esri</a>, HERE, Garmin, USGS, NASA',
    maxZoom: 19,
  },
  dark: {
    id: "dark",
    label: "Oscuro",
    url: `${TILE}/dark/{z}/{x}/{y}.png`,
    labelsUrl: `${TILE}/dark-labels/{z}/{x}/{y}.png`,
    labelsMaxZoom: 16,
    attribution: 'Tiles &copy; <a href="https://www.esri.com/">Esri</a>',
    maxZoom: 16,
  },
}

/**
 * "streets" por defecto: es el único provider con el que verifiqué que
 * mantiene los nombres de calle hasta zoom 19. La capa de rótulos sobre
 * satélite funciona bien hasta z16 pero se adelgaza en z18-19.
 */
export const DEFAULT_BASEMAP = "streets"

const STORAGE_KEY = "osint.basemap"
const LABELS_KEY = "osint.basemapLabels"

/** rótulos visibles por defecto: es lo que muestra el nombre de calles y avenidas */
export const LABELS_ON_BY_DEFAULT = true

export function getBasemap(): BasemapOption {
  if (typeof window === "undefined") return BASEMAPS[DEFAULT_BASEMAP]
  const stored = window.localStorage.getItem(STORAGE_KEY)
  return BASEMAPS[stored] || BASEMAPS[DEFAULT_BASEMAP]
}

export function setBasemap(id: string): void {
  if (typeof window === "undefined" || !BASEMAPS[id]) return
  window.localStorage.setItem(STORAGE_KEY, id)
  window.dispatchEvent(new CustomEvent("basemapchange"))
}

export function labelsEnabled(): boolean {
  if (typeof window === "undefined") return LABELS_ON_BY_DEFAULT
  const v = window.localStorage.getItem(LABELS_KEY)
  return v === null ? LABELS_ON_BY_DEFAULT : v === "true"
}

export function setLabelsEnabled(on: boolean): void {
  if (typeof window === "undefined") return
  window.localStorage.setItem(LABELS_KEY, String(on))
  window.dispatchEvent(new CustomEvent("basemapchange"))
}

export function onBasemapChange(handler: () => void): () => void {
  if (typeof window === "undefined") return () => {}
  window.addEventListener("basemapchange", handler)
  return () => window.removeEventListener("basemapchange", handler)
}
