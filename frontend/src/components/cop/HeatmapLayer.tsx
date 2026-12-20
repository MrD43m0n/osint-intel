import { useEffect } from "react"
import { useMap } from "react-leaflet"
import "leaflet.heat"
import { createHeatLayer } from "./heatLayer"
import type { CopIncident } from "../../types/cop"

interface Props {
  incidents: CopIncident[]
  active: boolean
}

export function HeatmapLayer({ incidents, active }: Props) {
  const map = useMap()

  useEffect(() => {
    if (!active || incidents.length === 0) return

    const points: Array<[number, number, number]> = incidents
      .filter((i) => i.lat != null && i.lng != null && i.risk_score != null)
      .map((i) => [i.lat!, i.lng!, i.risk_score / 100])

    if (points.length === 0) return

    const heat = createHeatLayer(points, {
      radius: 25,
      blur: 15,
      maxZoom: 10,
      max: 1.0,
      gradient: {
        0.0: "blue",
        0.3: "cyan",
        0.5: "lime",
        0.7: "yellow",
        0.8: "orange",
        1.0: "red",
      },
    })

    heat.addTo(map)

    return () => {
      map.removeLayer(heat)
    }
  }, [incidents, active, map])

  return null
}
