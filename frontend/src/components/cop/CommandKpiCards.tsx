import { Shield, AlertTriangle, Route, Truck, Activity, Target } from "lucide-react"
import type { CopKpiData } from "../../types/cop"

interface Props {
  kpis: CopKpiData | null
  loading?: boolean
}

const kpiItems = [
  { key: "active_incidents", label: "Activos", icon: Shield, color: "text-blue-400", bg: "bg-blue-500/10" },
  { key: "critical_alerts", label: "Críticos", icon: AlertTriangle, color: "text-red-400", bg: "bg-red-500/10" },
  { key: "active_hotspots", label: "Hotspots", icon: Target, color: "text-orange-400", bg: "bg-orange-500/10" },
  { key: "available_resources", label: "Disponibles", icon: Truck, color: "text-green-400", bg: "bg-green-500/10" },
  { key: "affected_routes", label: "Rutas", icon: Route, color: "text-yellow-400", bg: "bg-yellow-500/10" },
  { key: "new_events_last_hour", label: "Nuevos/1h", icon: Activity, color: "text-purple-400", bg: "bg-purple-500/10" },
]

export function CommandKpiCards({ kpis, loading }: Props) {
  if (!kpis) return null

  return (
    <div className="grid grid-cols-6 gap-2">
      {kpiItems.map((item) => {
        const Icon = item.icon
        const value = kpis[item.key as keyof CopKpiData] ?? 0
        return (
          <div key={item.key} className={`${item.bg} rounded-xl border border-border p-3`}>
            <div className="flex items-center gap-2">
              <Icon className={`w-4 h-4 ${item.color}`} />
              <span className="text-[10px] text-text-secondary uppercase tracking-wider">{item.label}</span>
            </div>
            <p className={`text-xl font-bold mt-1 ${item.color}`}>
              {loading ? "..." : value}
            </p>
          </div>
        )
      })}
    </div>
  )
}
