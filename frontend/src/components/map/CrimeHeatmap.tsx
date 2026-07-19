import { useEffect, useRef } from "react"
import { MapContainer, TileLayer, useMap } from "react-leaflet"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import "leaflet.heat"
import type { CrimePoint } from "../../types/datacrim"

interface CrimeHeatmapProps {
  points: CrimePoint[]
  total: number
  containerClassName?: string
}

function HeatmapLayer({ points }: { points: CrimePoint[] }) {
  const map = useMap()
  const layerRef = useRef<L.Layer | null>(null)

  useEffect(() => {
    if (layerRef.current) {
      map.removeLayer(layerRef.current)
    }

    if (points.length === 0) return

    const heatData: Array<[number, number, number]> = points.map((p) => [p.lat, p.lng, 1])

    layerRef.current = L.heatLayer(heatData, {
      radius: 25,
      blur: 15,
      maxZoom: 10,
      max: 1,
      gradient: {
        0.0: "#4575b4",
        0.25: "#74add1",
        0.5: "#fee090",
        0.75: "#f46d43",
        1.0: "#d73027",
      },
    })

    map.addLayer(layerRef.current)

    return () => {
      if (layerRef.current) {
        map.removeLayer(layerRef.current)
      }
    }
  }, [points, map])

  return null
}

export function CrimeHeatmap({ points, total, containerClassName = "h-[70vh]" }: CrimeHeatmapProps) {
  return (
    <div className={`bg-card-primary border border-border rounded-2xl overflow-hidden ${containerClassName}`}>
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-text-primary">Mapa de Calor - Delincuencia</h3>
          <p className="text-[10px] text-text-secondary mt-0.5">
            {total.toLocaleString()} incidentes en total · Mostrando {points.length} puntos
          </p>
        </div>
        <div className="flex items-center gap-2">
          {[
            { color: "#4575b4", label: "Baja" },
            { color: "#fee090", label: "Media" },
            { color: "#d73027", label: "Alta" },
          ].map(({ color, label }) => (
            <div key={label} className="flex items-center gap-1">
              <div className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-[10px] text-text-secondary">{label}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="h-full">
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
          <HeatmapLayer points={points} />
        </MapContainer>
      </div>
    </div>
  )
}
