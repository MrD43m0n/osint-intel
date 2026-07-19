import { Search, RefreshCw, Maximize2, Minimize2 } from "lucide-react"
import { useCopStore } from "../../store/useCopStore"

interface Props {
  onToggleFullscreen: () => void
  isFullscreen: boolean
}

const SEVERITY_OPTIONS = [
  { value: "all", label: "Todas" },
  { value: "critico", label: "Crítico" },
  { value: "alto", label: "Alto" },
  { value: "medio", label: "Medio" },
  { value: "bajo", label: "Bajo" },
]

const TIME_OPTIONS = [
  { value: "", label: "Todo" },
  { value: "15_minutes", label: "15 min" },
  { value: "1_hours", label: "1 hora" },
  { value: "6_hours", label: "6 horas" },
  { value: "24_hours", label: "24 horas" },
  { value: "7_days", label: "7 días" },
]

export function CopToolbar({ onToggleFullscreen, isFullscreen }: Props) {
  const { filters, setFilter, fetchIncidents, fetchKpis, fetchTimeline, notifications } = useCopStore()

  return (
    <div className="flex items-center gap-2 bg-bg-secondary border border-border rounded-xl px-3 py-2">
      <div className="flex-1 relative">
        <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-text-secondary" />
        <input
          type="text"
          placeholder="Buscar incidentes..."
          aria-label="Buscar incidentes"
          value={filters.search}
          onChange={(e) => setFilter("search", e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && fetchIncidents()}
          className="w-full pl-8 pr-2 py-1.5 text-xs bg-card-primary border border-border rounded-lg text-text-primary placeholder:text-text-secondary focus:outline-none focus:border-blue-500"
        />
      </div>

      <select
        value={filters.severity}
        onChange={(e) => { setFilter("severity", e.target.value); fetchIncidents() }}
        className="px-2 py-1.5 text-[10px] bg-card-primary border border-border rounded-lg text-text-primary focus:outline-none focus:border-blue-500"
        aria-label="Filtrar por severidad"
      >
        {SEVERITY_OPTIONS.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>

      <select
        value={filters.timeRange}
        onChange={(e) => { setFilter("timeRange", e.target.value); fetchIncidents() }}
        className="px-2 py-1.5 text-[10px] bg-card-primary border border-border rounded-lg text-text-primary focus:outline-none focus:border-blue-500"
        aria-label="Filtrar por rango de tiempo"
      >
        {TIME_OPTIONS.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>

      <button
        onClick={() => { fetchIncidents(); fetchKpis(); fetchTimeline() }}
        className="flex items-center gap-1 px-2 py-1.5 text-[10px] bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
      >
        <RefreshCw className="w-3 h-3" />
        Actualizar
      </button>

      <button
        onClick={onToggleFullscreen}
        className="p-1.5 text-text-secondary hover:text-text-primary rounded-lg hover:bg-card-primary transition-colors"
        title={isFullscreen ? "Salir de pantalla completa" : "Pantalla completa"}
        aria-label="Pantalla completa"
      >
        {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
      </button>

      {notifications > 0 && (
        <div className="flex items-center gap-1 px-2 py-1 text-[10px] bg-risk-critical/20 text-risk-critical rounded-lg">
          <span className="w-2 h-2 rounded-full bg-risk-critical animate-pulse" />
          {notifications} nuevo{notifications !== 1 ? "s" : ""}
        </div>
      )}
    </div>
  )
}
