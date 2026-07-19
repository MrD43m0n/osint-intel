import { MapContainer, TileLayer, CircleMarker, Popup, Tooltip } from "react-leaflet"
import "leaflet/dist/leaflet.css"
import type { DelitoPoint } from "../../types/delito"
import { MapPin, Clock, Layers } from "lucide-react"

interface DelitoMapProps {
  points: DelitoPoint[]
  total: number
  containerClassName?: string
}

const CRIME_COLORS: Record<string, string> = {
  robo_agravado: "#ef4444",
  robo_agravado_mano_armada: "#dc2626",
  robo: "#f97316",
  hurto: "#eab308",
  hurto_agravado: "#eab308",
  hurto_vehiculo: "#f59e0b",
  asalto_robo_vehiculos: "#f59e0b",
  homicidio_calificado: "#7f1d1d",
  homicidio_arma_fuego: "#991b1b",
  microcomercializacion_drogas: "#a855f7",
  estafa_defraudaciones: "#3b82f6",
  default: "#6b7280",
}

function getCrimeColor(specific: string): string {
  const key = specific.toLowerCase().replace(/\s+/g, "_")
  return CRIME_COLORS[key] || CRIME_COLORS.default
}

export function DelitoMap({ points, total, containerClassName = "h-[70vh]" }: DelitoMapProps) {
  return (
    <div className={`bg-card-primary border border-border rounded-2xl overflow-hidden flex flex-col ${containerClassName}`}>
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-blue-500" />
          <h3 className="text-sm font-semibold text-text-primary">Mapa del Delito</h3>
          <span className="text-[10px] text-text-secondary">
            {total.toLocaleString()} incidentes · {points.length} puntos mostrados
          </span>
        </div>
        <div className="flex items-center gap-2">
          {[
            { color: "#ef4444", label: "Robo/Hurto" },
            { color: "#7f1d1d", label: "Homicidio" },
            { color: "#a855f7", label: "Drogas" },
            { color: "#3b82f6", label: "Estafa" },
          ].map(({ color, label }) => (
            <div key={label} className="flex items-center gap-1">
              <div className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-[10px] text-text-secondary">{label}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="flex-1 min-h-0">
        <MapContainer
          center={[-12.05, -75.5]}
          zoom={6}
          className="w-full h-full"
          zoomControl={true}
          scrollWheelZoom={true}
        >
          <TileLayer
            url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>'
          />

          {points.map((p, idx) => {
            const color = getCrimeColor(p.specific || p.generic)
            return (
              <CircleMarker
                key={`${p.lat}-${p.lng}-${idx}`}
                center={[p.lat, p.lng]}
                radius={6}
                color={color}
                fillColor={`${color}66`}
                fillOpacity={0.4}
                weight={1.5}
                opacity={0.8}
              >
                <Tooltip
                  direction="top"
                  className="!bg-card-primary !border-border !text-text-primary"
                >
                  <div className="text-xs max-w-56">
                    <p className="font-semibold text-text-primary leading-tight">
                      {p.specific || p.generic || "Delito"}
                    </p>
                    {p.modality && (
                      <p className="text-[10px] text-text-secondary mt-0.5">{p.modality}</p>
                    )}
                  </div>
                </Tooltip>

                <Popup className="!bg-card-primary !border-border">
                  <div className="text-xs min-w-48">
                    <p className="font-semibold text-text-primary mb-1 leading-snug">
                      {p.specific || p.generic || "Delito no especificado"}
                    </p>
                    {p.modality && (
                      <p className="text-text-secondary text-[10px] mb-2">{p.modality}</p>
                    )}
                    <div className="space-y-0.5 text-[10px] text-text-secondary">
                      <p className="flex items-center gap-1">
                        <MapPin className="w-2.5 h-2.5" />
                        {p.district}, {p.province} - {p.department}
                      </p>
                      <p className="flex items-center gap-1">
                        <Clock className="w-2.5 h-2.5" />
                        {p.lat.toFixed(4)}, {p.lng.toFixed(4)}
                      </p>
                    </div>
                  </div>
                </Popup>
              </CircleMarker>
            )
          })}
        </MapContainer>
      </div>
    </div>
  )
}
