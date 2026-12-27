import { useEffect, useMemo, useState } from "react"
import { Marker, Popup, Circle, Polyline, CircleMarker, Polygon, useMap } from "react-leaflet"
import { createHeatLayer } from "./heatLayer"
import { createDivIcon } from "./layerIcon"
import type { CopOperationalLayer, LayerStyleConfig } from "../../types/cop"
import { layerDataService, type LayerGeoFeature } from "../../services/layerData.service"
import { isCriticalAlert, splitShapesAndPoints, toLayerFeature, type RawLayerItem } from "./layerFeatures"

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
    const internalEndpoint = `${INTERNAL_ENDPOINT}/${layer.id}/items`
    const internalRequest = layerDataService.fetchData(internalEndpoint)
    // Las capas con fuente externa solo muestran elementos en alerta crítica; los que agrega
    // el analista (ruta interna) se muestran siempre, también en capas con fuente externa.
    const externalRequest = layer.source_endpoint
      ? layerDataService.fetchData(layer.source_endpoint).then((data) =>
          data.filter((item) => isCriticalAlert(layer.id, item as Record<string, unknown>)))
      : Promise.resolve([] as LayerGeoFeature[])
    Promise.all([externalRequest, internalRequest]).then(([external, internal]) => {
      setFeatures([...external, ...internal].map((item) => toLayerFeature(item as RawLayerItem)))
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
    case "polyline": {
      const { shapes, points } = splitShapesAndPoints(features, 2)
      return (
        <>
          <PolylineRenderer features={shapes} style={style} />
          <CircleMarkerRenderer features={points} style={style} />
        </>
      )
    }
    case "polygon": {
      const { shapes, points } = splitShapesAndPoints(features, 3)
      return (
        <>
          <PolygonRenderer features={shapes} style={style} />
          <CircleMarkerRenderer features={points} style={style} />
        </>
      )
    }
    case "heatmap":
      return <HeatmapRenderer features={features} style={style} />
  }
}