import { Polyline, Popup } from "react-leaflet"
import { useCopStore } from "../../store/useCopStore"

const IMPACT_COLORS: Record<string, string> = {
  alto: "#EF4444",
  medio: "#F97316",
  bajo: "#EAB308",
  sin_impacto: "#6B7280",
  ruta_critica: "#DC2626",
}

export function RouteImpactLayer() {
  const routeImpacts = useCopStore((s) => s.routeImpacts)
  const activeLayers = useCopStore((s) => s.activeLayers)

  if (!activeLayers.has("vias_sutran")) return null

  return (
    <>
      {routeImpacts.map((ri) => {
        if (!ri.geometry) return null
        try {
          const coords: [number, number][] = JSON.parse(ri.geometry)
          if (!Array.isArray(coords) || coords.length < 2) return null
          return (
            <Polyline
              key={ri.id}
              positions={coords}
              color={IMPACT_COLORS[ri.impact_level] || "#6B7280"}
              weight={4}
              opacity={0.8}
              dashArray={ri.impact_level === "alto" || ri.impact_level === "ruta_critica" ? undefined : "10, 10"}
            >
              <Popup>
                <div className="text-text-primary min-w-[200px]">
                  <p className="text-xs font-semibold">{ri.route_name}</p>
                  <p className="text-[10px] text-text-secondary">{ri.route_type}</p>
                  <p className="text-[10px] mt-1" style={{ color: IMPACT_COLORS[ri.impact_level] }}>
                    Impacto: {ri.impact_level.replace(/_/g, " ")}
                  </p>
                  {ri.description && <p className="text-[10px] text-text-secondary mt-1">{ri.description}</p>}
                  {ri.alternative_route && (
                    <p className="text-[10px] text-blue-400 mt-1">Ruta alterna: {ri.alternative_route}</p>
                  )}
                </div>
              </Popup>
            </Polyline>
          )
        } catch {
          return null
        }
      })}
    </>
  )
}
