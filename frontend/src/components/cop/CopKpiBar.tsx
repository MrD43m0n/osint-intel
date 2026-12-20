import { useCopStore } from "../../store/useCopStore"

const KPI_CARDS = [
  { key: "active_incidents", label: "Incidentes activos", color: "#3B82F6" },
  { key: "critical_alerts", label: "Alertas críticas", color: "#EF4444" },
  { key: "new_events_last_hour", label: "Nuevos (1h)", color: "#F97316" },
  { key: "affected_routes", label: "Rutas afectadas", color: "#EAB308" },
  { key: "available_resources", label: "Recursos disponibles", color: "#10B981" },
  { key: "confirmed_incidents", label: "Confirmados", color: "#8B5CF6" },
  { key: "evaluating_incidents", label: "En evaluación", color: "#F97316" },
  { key: "active_hotspots", label: "Zonas calientes", color: "#EF4444" },
]

export function CopKpiBar() {
  const kpis = useCopStore((s) => s.kpis)

  if (!kpis) return null

  return (
    <div className="grid grid-cols-8 gap-2">
      {KPI_CARDS.map((card) => {
        const value = (kpis as unknown as Record<string, number | null | undefined>)[card.key] ?? 0
        return (
          <div
            key={card.key}
            className="bg-bg-secondary border border-border rounded-lg p-2 flex flex-col items-center justify-center"
          >
            <span
              className="text-lg font-bold tabular-nums"
              style={{ color: card.color }}
            >
              {value}
            </span>
            <span className="text-[9px] text-text-secondary text-center leading-tight mt-0.5">
              {card.label}
            </span>
          </div>
        )
      })}
    </div>
  )
}
