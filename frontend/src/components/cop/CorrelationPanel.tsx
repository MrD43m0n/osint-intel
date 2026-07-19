import { useState, useEffect } from "react"
import { API_BASE, authHeaders } from "../../utils/api"

interface CorrelationGroup {
  id: string
  correlation_score: number
  event_ids: string[]
  incident_ids: string[]
  primary_type?: string
  primary_location?: string
  source_count: number
  time_span_minutes?: number
  is_consolidated: boolean
}

export function CorrelationPanel() {
  const [groups, setGroups] = useState<CorrelationGroup[]>([])
  const [running, setRunning] = useState(false)

  useEffect(() => {
    fetchGroups()
  }, [])

  const fetchGroups = async () => {
    try {
      const res = await fetch(`${API_BASE}/c2/correlation/groups?limit=20`, {
        headers: { ...authHeaders() },
      })
      if (res.ok) setGroups(await res.json())
    } catch { /* ignore */ }
  }

  const runCorrelation = async () => {
    setRunning(true)
    try {
      const res = await fetch(`${API_BASE}/c2/correlation/run?time_window_minutes=120&distance_km=10&min_similarity=0.45`, {
        method: "POST",
        headers: { ...authHeaders() },
      })
      if (res.ok) {
        fetchGroups()
      }
    } finally {
      setRunning(false)
    }
  }

  const consolidateGroup = async (groupId: string) => {
    try {
      const res = await fetch(`${API_BASE}/c2/correlation/merge?group_id=${groupId}`, {
        method: "POST",
        headers: { ...authHeaders() },
      })
      if (res.ok) fetchGroups()
    } catch { /* ignore */ }
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
          Grupos de Correlación
        </h3>
        <button
          onClick={runCorrelation}
          disabled={running}
          className="text-[10px] px-2 py-1 bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 disabled:opacity-50 transition-colors"
        >
          {running ? "Correlacionando..." : "Ejecutar"}
        </button>
      </div>

      <div className="space-y-2 max-h-80 overflow-y-auto">
        {groups.map((g) => (
          <div key={g.id} className="p-2 bg-bg-primary rounded-lg border border-border">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-medium text-text-primary">
                Score: {g.correlation_score}
              </span>
              <span className="text-[9px] text-text-secondary">
                {g.event_ids.length} eventos
              </span>
            </div>
            {g.primary_type && (
              <p className="text-[9px] text-text-secondary mt-0.5">
                Tipo: {g.primary_type}
              </p>
            )}
            {g.primary_location && (
              <p className="text-[9px] text-text-secondary">
                Ubicación: {g.primary_location}
              </p>
            )}
            <div className="flex items-center gap-2 mt-1">
              <span className="text-[9px] text-text-secondary">{g.source_count} fuentes</span>
              {g.time_span_minutes && (
                <span className="text-[9px] text-text-secondary">
                  {Math.round(g.time_span_minutes)} min
                </span>
              )}
              {g.is_consolidated ? (
                <span className="text-[9px] text-green-400 ml-auto">Consolidado</span>
              ) : (
                <button
                  onClick={() => consolidateGroup(g.id)}
                  className="text-[9px] text-blue-400 hover:text-blue-300 ml-auto"
                >
                  Consolidar
                </button>
              )}
            </div>
          </div>
        ))}
        {groups.length === 0 && (
          <div className="text-center text-[10px] text-text-secondary py-4">
            No hay grupos de correlación
          </div>
        )}
      </div>
    </div>
  )
}
