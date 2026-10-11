import { MapContainer, Marker, Popup, useMap } from "react-leaflet"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import { MAP_PERF } from "../map/mapPerf"
import { BaseTiles } from "./../map/BaseTiles"
import { FitBoundsOnce } from "../map/FitBoundsOnce"
import { useEffect, useMemo } from "react"
import { Trash2 } from "lucide-react"
import type { CopIncident, CopCriticalAsset, Severity } from "../../types/cop"
import { SEVERITY_COLORS, INCIDENT_TYPE_ICONS } from "../../types/cop"
import { useCopStore } from "../../store/useCopStore"
import { SeverityBadge } from "./SeverityBadge"
import { useCanMutate } from "../../utils/roles"
import { GeofenceLayer } from "./GeofenceLayer"
import { CriticalAssetsLayer } from "./CriticalAssetsLayer"
import { RouteImpactLayer } from "./RouteImpactLayer"
import { HeatmapLayer } from "./HeatmapLayer"
import { LayerRenderer } from "./LayerRenderer"

function createIcon(severity: Severity, incidentType: string): L.DivIcon {
  const color = SEVERITY_COLORS[severity] || "#6B7280"
  const emoji = INCIDENT_TYPE_ICONS[incidentType] || INCIDENT_TYPE_ICONS.default
  return L.divIcon({
    html: `<div style="
      width: 32px; height: 32px;
      background: ${color}30;
      border: 2px solid ${color};
      border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-size: 14px;
      box-shadow: 0 2px 8px ${color}60;
    ">${emoji}</div>`,
    className: "",
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -18],
  })
}

function MapResizer() {
  const map = useMap()
  useEffect(() => {
    const container = map.getContainer()
    let frame = 0
    const observer = new ResizeObserver(() => {
      // invalidateSize recalcula el tamano de todos los tiles: si se dispara
      // varias veces por frame se nota. Se agrupa en un solo rAF.
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => map.invalidateSize({ pan: false }))
    })
    observer.observe(container)
    return () => {
      cancelAnimationFrame(frame)
      observer.disconnect()
    }
  }, [map])
  return null
}

interface Props {
  incidents: CopIncident[]
  height?: string
  onEditAsset?: (asset: CopCriticalAsset) => void
}

export function CopMap({ incidents, height = "100%", onEditAsset }: Props) {

  const fetchIncidentDetail = useCopStore((s) => s.fetchIncidentDetail)
  const deleteIncident = useCopStore((s) => s.deleteIncident)
  const canMutate = useCanMutate()
  const activeLayers = useCopStore((s) => s.activeLayers)
  const layers = useCopStore((s) => s.layers)
  const valid = useMemo(() => incidents.filter((i) => i.lat != null && i.lng != null), [incidents])
  const incidentCoords = useMemo(
    () => valid.map((i) => [i.lat!, i.lng!] as [number, number]),
    [valid],
  )
  const dynamicLayers = useMemo(
    () => layers.filter((l) => activeLayers.has(l.id)),
    [layers, activeLayers]
  )

  return (
    <div style={{ height }}>
      <MapContainer
        {...MAP_PERF}
        center={[-9.2, -75.0]}
        zoom={6}
        className="w-full h-full"
        zoomControl={true}
        scrollWheelZoom={true}
      >
        <BaseTiles />
        <FitBoundsOnce points={incidentCoords} maxZoom={10} />
        <MapResizer />
        {valid.map((inc) => (
          <Marker
            key={inc.id}
            position={[inc.lat!, inc.lng!]}
            icon={createIcon(inc.severity as Severity, inc.incident_type)}
            eventHandlers={{
              click: () => {
                fetchIncidentDetail(inc.id)
              },
            }}
          >
            <Popup>
              <div className="text-text-primary min-w-[200px]">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-semibold">{inc.incident_type.replace(/_/g, " ")}</span>
                  <SeverityBadge severity={inc.severity as Severity} />
                </div>
                <p className="text-sm font-medium">{inc.title}</p>
                {inc.location_text && <p className="text-[10px] text-text-secondary mt-0.5">{inc.location_text}</p>}
                <div className="flex items-center gap-2 mt-2 text-[10px] text-text-secondary">
                  <span>Estado: {inc.status}</span>
                  <span>Confianza: {Math.round(inc.confidence * 100)}%</span>
                </div>
                <div className="flex gap-1 mt-2">
                  <button
                    onClick={() => fetchIncidentDetail(inc.id)}
                    className="flex-1 py-1 text-[10px] bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
                  >
                    Ver detalle
                  </button>
                  <button
                    onClick={() => {
                      // Antes este boton llamaba a discardIncident, que solo
                      // ponia status="descartado": el incidente seguia en el
                      // mapa y el usuario pensaba "no se puede borrar".
                      if (confirm("¿Eliminar este incidente? Se oculta del mapa y se puede restaurar."))
                        deleteIncident(inc.id)
                    }}
                    disabled={!canMutate}
                    title={canMutate ? undefined : "Se requiere rol analyst o superior"}
                    className="px-2 py-1 text-[10px] bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
                    aria-label="Eliminar incidente"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}
        <GeofenceLayer />
        <CriticalAssetsLayer onEditAsset={onEditAsset} />
        <RouteImpactLayer />
        <HeatmapLayer incidents={incidents} active={activeLayers.has("heatmap")} />
        {dynamicLayers.map((l) => (
          <LayerRenderer key={l.id} layer={l} />
        ))}
      </MapContainer>
    </div>
  )
}
