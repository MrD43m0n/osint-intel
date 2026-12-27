import { useEffect, useMemo, useState } from "react"
import { Marker, Popup, Circle, Polyline, CircleMarker, Polygon, useMap } from "react-leaflet"
import { createHeatLayer } from "./heatLayer"
import { createDivIcon } from "./layerIcon"
import type { CopOperationalLayer, LayerStyleConfig } from "../../types/cop"
import { layerDataService, type LayerGeoFeature } from "../../services/layerData.service"
import { c2Service } from "../../services/c2.service"
import {
  describeLayerItem,
  isCriticalAlert,
  splitShapesAndPoints,
  toLayerFeature,
  type RawLayerItem,
} from "./layerFeatures"

// origin "analyst": elemento agregado por el analista (se puede borrar del COP).
// origin "external": dato de la fuente externa (no se borra en la fuente; se puede ocultar del COP).
type Feature = LayerGeoFeature & {
  key: string
  origin: "analyst" | "external"
  rows: [string, string][]
}

interface RendererProps {
  features: Feature[]
  style: LayerStyleConfig
  onRemove: (f: Feature) => void
}

function FeaturePopup({ f, onRemove }: { f: Feature; onRemove: (f: Feature) => void }) {
  return (
    <div className="text-text-primary min-w-[200px] max-w-[280px]">
      {f.name && <p className="text-xs font-semibold">{f.name}</p>}
      {f.description && <p className="text-[10px] text-text-secondary mt-0.5">{f.description}</p>}
      {f.rows.length > 0 && (
        <dl className="mt-2 space-y-0.5 text-[10px]">
          {f.rows.map(([label, value]) => (
            <div key={label} className="flex gap-1">
              <dt className="font-medium text-text-secondary shrink-0">{label}:</dt>
              <dd className="break-words">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <div className="flex items-center gap-2 mt-2">
        <span className="text-[10px] text-text-secondary">
          {f.origin === "analyst" ? "Agregado por analista" : "Fuente externa"}
        </span>
        <button
          onClick={() => onRemove(f)}
          className="ml-auto px-2 py-1 text-[10px] bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors"
        >
          {f.origin === "analyst" ? "Eliminar del COP" : "Ocultar del COP"}
        </button>
      </div>
    </div>
  )
}

function MarkerRenderer({ features, style, onRemove }: RendererProps & { features: Feature[] }) {
  return (
    <>
      {features.map((f) => {
        if (f.lat == null || f.lng == null) return null
        return (
          <Marker key={f.key} position={[f.lat, f.lng]} icon={createDivIcon(style)}>
            <Popup>
              <FeaturePopup f={f} onRemove={onRemove} />
            </Popup>
          </Marker>
        )
      })}
    </>
  )
}

function CircleRenderer({ features, style, onRemove }: RendererProps) {
  return (
    <>
      {features.map((f) => {
        if (f.lat == null || f.lng == null) return null
        return (
          <Circle
            key={f.key}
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
              <FeaturePopup f={f} onRemove={onRemove} />
            </Popup>
          </Circle>
        )
      })}
    </>
  )
}

function CircleMarkerRenderer({ features, style, onRemove }: RendererProps) {
  return (
    <>
      {features.map((f) => {
        if (f.lat == null || f.lng == null) return null
        return (
          <CircleMarker
            key={f.key}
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
              <FeaturePopup f={f} onRemove={onRemove} />
            </Popup>
          </CircleMarker>
        )
      })}
    </>
  )
}

function PolylineRenderer({ features, style, onRemove }: RendererProps) {
  return (
    <>
      {features.map((f) => {
        if (!f.coordinates || f.coordinates.length < 2) return null
        return (
          <Polyline
            key={f.key}
            positions={f.coordinates}
            pathOptions={{
              color: style.color || "#F97316",
              weight: style.weight || 4,
              opacity: style.opacity ?? 0.8,
              dashArray: style.dash_array,
            }}
          >
            <Popup>
              <FeaturePopup f={f} onRemove={onRemove} />
            </Popup>
          </Polyline>
        )
      })}
    </>
  )
}

function PolygonRenderer({ features, style, onRemove }: RendererProps) {
  return (
    <>
      {features.map((f) => {
        if (!f.coordinates || f.coordinates.length < 3) return null
        return (
          <Polygon
            key={f.key}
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
              <FeaturePopup f={f} onRemove={onRemove} />
            </Popup>
          </Polygon>
        )
      })}
    </>
  )
}

function HeatmapRenderer({ features, style }: { features: Feature[]; style: LayerStyleConfig }) {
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
  const [features, setFeatures] = useState<Feature[]>([])
  // Elementos externos ocultados por el analista en esta sesión (la fuente no se modifica).
  const [hiddenKeys, setHiddenKeys] = useState<Set<string>>(new Set())

  useEffect(() => {
    const internalEndpoint = `${INTERNAL_ENDPOINT}/${layer.id}/items`
    const internalRequest = layerDataService.fetchData(internalEndpoint)
    // Las capas con fuente externa solo muestran elementos en alerta crítica; los que agrega
    // el analista (ruta interna) se muestran siempre, también en capas con fuente externa.
    const externalRequest = layer.source_endpoint
      ? layerDataService.fetchData(layer.source_endpoint).then((data) =>
          data.filter((item) => isCriticalAlert(layer.id, item as Record<string, unknown>)))
      : Promise.resolve([] as LayerGeoFeature[])

    Promise.all([externalRequest, internalRequest]).then(([external, internal]) => {
      const toFeature = (item: LayerGeoFeature, origin: Feature["origin"], index: number): Feature => {
        const raw = item as unknown as Record<string, unknown>
        const base = toLayerFeature(item as RawLayerItem)
        const described = describeLayerItem(layer.id, raw)
        const id = raw.id ?? raw.idlistasismos ?? raw.codigo ?? index
        return {
          ...base,
          name: base.name ?? described.title,
          key: `${origin}:${layer.id}:${String(id)}`,
          origin,
          rows: described.rows,
        }
      }
      setFeatures([
        ...external.map((item, i) => toFeature(item, "external", i)),
        ...internal.map((item, i) => toFeature(item, "analyst", i)),
      ])
    })
  }, [layer.source_endpoint, layer.id])

  const handleRemove = async (f: Feature) => {
    if (f.origin === "analyst") {
      if (!confirm("¿Eliminar este elemento del COP?")) return
      try {
        await c2Service.deleteLayerItem(layer.id, String(f.id))
        setFeatures((prev) => prev.filter((x) => x.key !== f.key))
      } catch {
        alert("No se pudo eliminar el elemento. Revisa tu sesión o permisos.")
      }
    } else {
      setHiddenKeys((prev) => new Set(prev).add(f.key))
    }
  }

  const visible = useMemo(() => features.filter((f) => !hiddenKeys.has(f.key)), [features, hiddenKeys])
  const style = useMemo(() => layer.style_config || {}, [layer.style_config])

  if (visible.length === 0) return null

  switch (layer.render_type) {
    case "marker":
      return <MarkerRenderer features={visible} style={style} onRemove={handleRemove} />
    case "circle":
      return <CircleRenderer features={visible} style={style} onRemove={handleRemove} />
    case "circle_marker":
      return <CircleMarkerRenderer features={visible} style={style} onRemove={handleRemove} />
    case "polyline": {
      const { shapes, points } = splitShapesAndPoints(visible, 2)
      return (
        <>
          <PolylineRenderer features={shapes} style={style} onRemove={handleRemove} />
          <CircleMarkerRenderer features={points} style={style} onRemove={handleRemove} />
        </>
      )
    }
    case "polygon": {
      const { shapes, points } = splitShapesAndPoints(visible, 3)
      return (
        <>
          <PolygonRenderer features={shapes} style={style} onRemove={handleRemove} />
          <CircleMarkerRenderer features={points} style={style} onRemove={handleRemove} />
        </>
      )
    }
    case "heatmap":
      return <HeatmapRenderer features={visible} style={style} />
  }
}
