import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import { useEffect, useMemo } from "react"
import { Trash2 } from "lucide-react"
import type { CopIncident, CopCriticalAsset, Severity } from "../../types/cop"
import { SEVERITY_COLORS, INCIDENT_TYPE_ICONS } from "../../types/cop"
import { useCopStore } from "../../store/useCopStore"
import { SeverityBadge } from "./SeverityBadge"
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

function FitBounds({ incidents }: { incidents: CopIncident[] }) {
  const map = useMap()
  const coords = useMemo(
    () => incidents.filter((i) => i.lat != null && i.lng != null).map((i) => [i.lat!, i.lng!] as [number, number]),
    [incidents]
  )
  useEffect(() => {
    if (coords.length === 0) return
    const bounds = L.latLngBounds(coords)
    map.fitBounds(bounds, { padding: [50, 50], maxZoom: 10 })
  }, [coords, map])
  return null
}

function MapResizer() {
  const map = useMap()
  useEffect(() => {
    const container = map.getContainer()
    const observer = new ResizeObserver(() => { map.invalidateSize() })
    observer.observe(container)
    return () => observer.disconnect()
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
  const discardIncident = useCopStore((s) => s.discardIncident)
  const activeLayers = useCopStore((s) => s.activeLayers)
  const layers = useCopStore((s) => s.layers)
  const valid = useMemo(() => incidents.filter((i) => i.lat != null && i.lng != null), [incidents])
  const dynamicLayers = useMemo(
    () => layers.filter((l) => activeLayers.has(l.id)),
    [layers, activeLayers]
  )

  return (
    <div style={{ height }}>
      <MapContainer
        center={[-9.2, -75.0]}
        zoom={6}
        className="w-full h-full"
        zoomControl={true}
        scrollWheelZoom={true}
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>'
        />
        <FitBounds incidents={valid} />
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
                    onClick={() => { if (confirm("¿Eliminar este incidente?")) discardIncident(inc.id) }}
                    className="px-2 py-1 text-[10px] bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors"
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
