import { useEffect, useMemo, useState } from "react"
import { Marker, Popup, Circle, Polyline, CircleMarker, Polygon, useMap } from "react-leaflet"
import L from "leaflet"
import { createHeatLayer } from "./heatLayer"

// Forma cruda de un ítem de capa: el backend usa nombres distintos según la fuente (PR-15).
type RawLayerItem = {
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
import type { CopOperationalLayer, LayerStyleConfig } from "../../types/cop"
import { layerDataService, type LayerGeoFeature } from "../../services/layerData.service"

function createDivIcon(style: LayerStyleConfig): L.DivIcon {
  const color = style.color || "#3B82F6"
  const emoji = style.icon || "📍"
  const size = style.icon_size || 28
  return L.divIcon({
    html: `<div style="
      width: ${size}px; height: ${size}px;
      background: ${color}20;
      border: 2px solid ${color};
      border-radius: 4px;
      display: flex; align-items: center; justify-content: center;
      font-size: ${Math.round(size * 0.5)}px;
    ">${emoji}</div>`,
    className: "",
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  })
}

function MarkerRenderer({ features, style }: { features: LayerGeoFeature[]; style: LayerStyleConfig }) {
  return (
    <>
      {features.map((f, i) => {
        if (f.lat == null || f.lng == null) return null
        return (
          <Marker key={f.id || i} position={[f.lat, f.lng]} icon={createDivIcon(style)}>
            <Popup>
              <div className="text-text-primary min-w-[160px]">
                {f.name && <p className="text-xs font-semibold">{f.name}</p>}
                {f.description && <p className="text-[10px] text-text-secondary mt-0.5">{f.description}</p>}
              </div>
            </Popup>
          </Marker>
        )
      })}
    </>
  )
}

function CircleRenderer({ features, style }: { features: LayerGeoFeature[]; style: LayerStyleConfig }) {
  return (
    <>
      {features.map((f, i) => {
        if (f.lat == null || f.lng == null) return null
        return (
          <Circle
            key={f.id || i}
            center={[f.lat, f.lng]}
            radius={f.radius || style.radius || 1000}
            pathOptions={{
              color: style.color || "#3B82F6",
              fillColor: style.fill_color || style.color || "#3B82F6",
              fillOpacity: style.fill_opacity ?? 0.1,
              weight: style.weight || 2,
              dashArray: style.dash_array,
            }}
          >
            <Popup>
              <div className="text-text-primary min-w-[160px]">
                {f.name && <p className="text-xs font-semibold">{f.name}</p>}
                {f.description && <p className="text-[10px] text-text-secondary mt-0.5">{f.description}</p>}
              </div>
            </Popup>
          </Circle>
        )
      })}
    </>
  )
}

function CircleMarkerRenderer({ features, style }: { features: LayerGeoFeature[]; style: LayerStyleConfig }) {
  return (
    <>
      {features.map((f, i) => {
        if (f.lat == null || f.lng == null) return null
        return (
          <CircleMarker
            key={f.id || i}
            center={[f.lat, f.lng]}
            radius={style.radius || 8}
            pathOptions={{
              color: style.color || "#EF4444",
              fillColor: style.fill_color || style.color || "#EF4444",
              fillOpacity: style.fill_opacity ?? 0.6,
              weight: style.weight || 2,
            }}
          >
            <Popup>
              <div className="text-text-primary min-w-[160px]">
                {f.name && <p className="text-xs font-semibold">{f.name}</p>}
                {f.description && <p className="text-[10px] text-text-secondary mt-0.5">{f.description}</p>}
              </div>
            </Popup>
          </CircleMarker>
        )
      })}
    </>
  )
}

function PolylineRenderer({ features, style }: { features: LayerGeoFeature[]; style: LayerStyleConfig }) {
  return (
    <>
      {features.map((f, i) => {
        if (!f.coordinates || f.coordinates.length < 2) return null
        return (
          <Polyline
            key={f.id || i}
            positions={f.coordinates}
            pathOptions={{
              color: style.color || "#F97316",
              weight: style.weight || 4,
              opacity: style.opacity ?? 0.8,
              dashArray: style.dash_array,
            }}
          >
            <Popup>
              <div className="text-text-primary min-w-[160px]">
                {f.name && <p className="text-xs font-semibold">{f.name}</p>}
                {f.description && <p className="text-[10px] text-text-secondary mt-0.5">{f.description}</p>}
              </div>
            </Popup>
          </Polyline>
        )
      })}
    </>
  )
}

function PolygonRenderer({ features, style }: { features: LayerGeoFeature[]; style: LayerStyleConfig }) {
  return (
    <>
      {features.map((f, i) => {
        if (!f.coordinates || f.coordinates.length < 3) return null
        return (
          <Polygon
            key={f.id || i}
            positions={f.coordinates}
            pathOptions={{
              color: style.color || "#3B82F6",
              fillColor: style.fill_color || style.color || "#3B82F6",
              fillOpacity: style.fill_opacity ?? 0.15,
              weight: style.weight || 2,
              dashArray: style.dash_array,
            }}
          >
            <Popup>
              <div className="text-text-primary min-w-[160px]">
                {f.name && <p className="text-xs font-semibold">{f.name}</p>}
                {f.description && <p className="text-[10px] text-text-secondary mt-0.5">{f.description}</p>}
              </div>
            </Popup>
          </Polygon>
        )
      })}
    </>
  )
}

function HeatmapRenderer({ features, style }: { features: LayerGeoFeature[]; style: LayerStyleConfig }) {
  const map = useMap()

  useEffect(() => {
    const points: Array<[number, number, number]> = features
      .filter((f) => f.lat != null && f.lng != null)
      .map((f) => [f.lat!, f.lng!, f.intensity ?? f.value ?? 0.5])

    if (points.length === 0) return

    const heat = createHeatLayer(points, {
      radius: style.radius || 25,
      blur: style.blur || 15,
      maxZoom: 10,
      max: 1.0,
      gradient: style.gradient || {
        0.0: "blue", 0.3: "cyan", 0.5: "lime", 0.7: "yellow", 0.8: "orange", 1.0: "red",
      },
    })

    heat.addTo(map)
    return () => { map.removeLayer(heat) }
  }, [features, style, map])

  return null
}

interface Props {
  layer: CopOperationalLayer
}

const INTERNAL_ENDPOINT = "/api/c2/layers"

export function LayerRenderer({ layer }: Props) {
  const [features, setFeatures] = useState<LayerGeoFeature[]>([])

  useEffect(() => {
    const endpoint = layer.source_endpoint || `${INTERNAL_ENDPOINT}/${layer.id}/items`
    layerDataService.fetchData(endpoint).then((data) => {
      const mapped = data.map((item: RawLayerItem) => ({
        id: item.id,
        lat: item.lat ?? item.latitude ?? item.latitud,
        lng: item.lng ?? item.longitude ?? item.longitud,
        name: item.name || item.title,
        description: item.description,
        radius: item.radius || (item.geometry && JSON.parse(typeof item.geometry === "string" ? item.geometry : "{}")?.radius),
        coordinates: item.coordinates || (item.geometry && JSON.parse(typeof item.geometry === "string" ? item.geometry : "{}")?.coordinates),
        intensity: item.intensity || item.properties?.intensity,
        value: item.value || item.properties?.value,
      }))
      setFeatures(mapped)
    })
  }, [layer.source_endpoint, layer.id])

  const style = useMemo(() => layer.style_config || {}, [layer.style_config])

  if (features.length === 0) return null

  switch (layer.render_type) {
    case "marker":
      return <MarkerRenderer features={features} style={style} />
    case "circle":
      return <CircleRenderer features={features} style={style} />
    case "circle_marker":
      return <CircleMarkerRenderer features={features} style={style} />
    case "polyline":
      return <PolylineRenderer features={features} style={style} />
    case "polygon":
      return <PolygonRenderer features={features} style={style} />
    case "heatmap":
      return <HeatmapRenderer features={features} style={style} />
  }
}