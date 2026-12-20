import L from "leaflet"

// leaflet.heat no trae tipos. Esta es la única conversión: el plugin agrega `heatLayer` a L en runtime
// (PR-34: se reemplaza `(L as any)` en HeatmapLayer y LayerRenderer).
type HeatLeaflet = {
  heatLayer: (points: unknown, options: Record<string, unknown>) => L.Layer
}

export function createHeatLayer(points: unknown, options: Record<string, unknown>): L.Layer {
  return (L as unknown as HeatLeaflet).heatLayer(points, options)
}
