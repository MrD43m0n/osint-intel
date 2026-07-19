import { useState, useEffect } from "react"
import { API_BASE, authHeaders } from "../../utils/api"

interface DecisionLogEntry {
  id: string
  incident_id: string
  decision_type: string
  title: string
  description?: string
  operator?: string
  previous_state?: Record<string, unknown>
  new_state?: Record<string, unknown>
  risk_score_before?: number
  risk_score_after?: number
  duration_minutes?: number
  result?: string
  created_at: string
}

interface Props {
  incidentId: string
}

export function DecisionLogPanel({ incidentId }: Props) {
  const [logs, setLogs] = useState<DecisionLogEntry[]>([])

  useEffect(() => {
    fetchLogs()
  }, [incidentId])

  const fetchLogs = async () => {
    try {
      const res = await fetch(`${API_BASE}/c2/decisions?incident_id=${incidentId}&limit=50`, {
        headers: { ...authHeaders() },
      })
      if (res.ok) setLogs(await res.json())
    } catch { /* ignore */ }
  }

  const decisionTypeColor = (dt: string) => {
    switch (dt) {
      case "confirmation": return "text-green-400"
      case "escalation": return "text-red-400"
      case "deescalation": return "text-yellow-400"
      case "resource_assignment": return "text-blue-400"
      case "closure": return "text-gray-400"
      default: return "text-text-primary"
    }
  }

  return (
    <div className="space-y-2">
      <h3 className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
        Registro de Decisiones
      </h3>

      <div className="space-y-1 max-h-60 overflow-y-auto">
        {logs.map((log) => (
          <div key={log.id} className="p-2 bg-bg-primary rounded-lg border border-border text-[10px]">
            <div className="flex items-center justify-between">
              <span className={`font-medium ${decisionTypeColor(log.decision_type)}`}>
                {log.decision_type.replace(/_/g, " ")}
              </span>
              <span className="text-text-secondary">
                {new Date(log.created_at).toLocaleTimeString()}
              </span>
            </div>
            <p className="text-text-primary mt-0.5">{log.title}</p>
            {log.description && (
              <p className="text-text-secondary mt-0.5">{log.description}</p>
            )}
            <div className="flex items-center gap-2 mt-0.5 text-text-secondary">
              {log.operator && <span>Por: {log.operator}</span>}
              {log.risk_score_before !== undefined && log.risk_score_after !== undefined && (
                <span>Riesgo: {log.risk_score_before} → {log.risk_score_after}</span>
              )}
              {log.result && <span>Resultado: {log.result}</span>}
            </div>
          </div>
        ))}
        {logs.length === 0 && (
          <div className="text-center text-text-secondary py-4">
            Sin registro de decisiones
          </div>
        )}
      </div>
    </div>
  )
}
