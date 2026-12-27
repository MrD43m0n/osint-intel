import { X, MapPin, Clock, Shield, CheckCircle, XCircle, Link2, FileText, AlertTriangle } from "lucide-react"
import { useEffect } from "react"
import { useCopStore } from "../../store/useCopStore"
import { useRiskStore } from "../../store/useRiskStore"
import { SeverityBadge } from "./SeverityBadge"
import { FileUpload } from "./FileUpload"
import { INCIDENT_TYPE_ICONS, type Severity } from "../../types/cop"
import { cn } from "../../utils/cn"

const SEVERIDADES = [["bajo", "Baja"], ["medio", "Media"], ["alto", "Alta"], ["critico", "Crítica"]] as const

export function IncidentDetailDrawer() {
  const selectedIncident = useCopStore((s) => s.selectedIncident)
  const setSelectedIncident = useCopStore((s) => s.setSelectedIncident)
  const confirmIncident = useCopStore((s) => s.confirmIncident)
  const discardIncident = useCopStore((s) => s.discardIncident)
  const closeIncident = useCopStore((s) => s.closeIncident)
  const updateIncident = useCopStore((s) => s.updateIncident)
  const fetchRecommendations = useCopStore((s) => s.fetchRecommendations)
  const recommendations = useCopStore((s) => s.recommendations)
  const evaluateRisk = useRiskStore((s) => s.evaluateRisk)
  const currentRisk = useRiskStore((s) => s.currentRisk)

  const incidentId = selectedIncident?.id
  useEffect(() => {
    if (incidentId) {
      fetchRecommendations(incidentId)
    }
  }, [incidentId, fetchRecommendations])

  if (!selectedIncident) return null

  const statusColors: Record<string, string> = {
    nuevo: "#3B82F6",
    en_evaluacion: "#F97316",
    under_review: "#F97316",
    monitoring: "#8B5CF6",
    assigned: "#10B981",
    confirmado: "#10B981",
    descartado: "#6B7280",
    cerrado: "#6B7280",
    resolved: "#6B7280",
    closed: "#6B7280",
  }

  const handleEvaluateRisk = () => {
    evaluateRisk(selectedIncident.id)
  }

  const handleClose = () => {
    closeIncident(selectedIncident.id)
  }

  return (
    <div className="bg-bg-secondary border border-border rounded-xl w-96 flex flex-col max-h-full">
      <div className="flex items-center justify-between p-3 border-b border-border">
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-lg shrink-0">{INCIDENT_TYPE_ICONS[selectedIncident.incident_type] || INCIDENT_TYPE_ICONS.default}</span>
          <h3 className="text-sm font-semibold text-text-primary truncate">{selectedIncident.title}</h3>
        </div>
        <button onClick={() => setSelectedIncident(null)} className="shrink-0 text-text-secondary hover:text-text-primary transition-colors" aria-label="Cerrar detalle">
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        <div className="flex items-center gap-2 flex-wrap">
          <SeverityBadge severity={selectedIncident.severity as Severity} />
          <span className="text-[10px] px-2 py-0.5 rounded-full font-medium" style={{ backgroundColor: `${statusColors[selectedIncident.status] || "#6B7280"}20`, color: statusColors[selectedIncident.status] || "#6B7280" }}>
            {selectedIncident.status.replace(/_/g, " ")}
          </span>
          {selectedIncident.risk_score > 0 && (
            <span className={cn(
              "text-[10px] px-2 py-0.5 rounded-full font-medium",
              selectedIncident.risk_score >= 90 ? "bg-red-500/20 text-red-400" :
              selectedIncident.risk_score >= 75 ? "bg-orange-500/20 text-orange-400" :
              selectedIncident.risk_score >= 50 ? "bg-yellow-500/20 text-yellow-400" :
              "bg-gray-500/20 text-gray-400"
            )}>
              Risk: {selectedIncident.risk_score}
            </span>
          )}
        </div>

        {selectedIncident.description && (
          <p className="text-xs text-text-secondary leading-relaxed">{selectedIncident.description}</p>
        )}

        <div className="grid grid-cols-2 gap-2">
          {selectedIncident.location_text && (
            <div className="flex items-center gap-1.5 text-[10px] text-text-secondary">
              <MapPin className="w-3 h-3 shrink-0" />
              <span className="truncate">{selectedIncident.location_text}</span>
            </div>
          )}
          {selectedIncident.region && (
            <div className="flex items-center gap-1.5 text-[10px] text-text-secondary">
              <MapPin className="w-3 h-3 shrink-0" />
              <span className="truncate">{[selectedIncident.region, selectedIncident.province, selectedIncident.district].filter(Boolean).join(" / ")}</span>
            </div>
          )}
          <div className="flex items-center gap-1.5 text-[10px] text-text-secondary">
            <Clock className="w-3 h-3 shrink-0" />
            <span>{new Date(selectedIncident.created_at).toLocaleString("es-PE")}</span>
          </div>
          <div className="flex items-center gap-1.5 text-[10px] text-text-secondary">
            <Shield className="w-3 h-3 shrink-0" />
            <span>Confianza: {Math.round(selectedIncident.confidence * 100)}%</span>
          </div>
        </div>

        {selectedIncident.source_name && (
          <div className="flex items-center gap-1.5 text-[10px] text-text-secondary">
            <Link2 className="w-3 h-3 shrink-0" />
            <span className="truncate">Fuente: {selectedIncident.source_name}</span>
          </div>
        )}

        <label className="flex items-center justify-between gap-2 text-[10px] text-text-secondary">
          Severidad
          <select
            value={selectedIncident.severity}
            onChange={(e) => updateIncident(selectedIncident.id, { severity: e.target.value as Severity })}
            className="bg-bg-primary text-text-primary border border-border rounded-lg px-2 py-1 text-xs"
          >
            {!SEVERIDADES.some(([valor]) => valor === selectedIncident.severity) && (
              <option value={selectedIncident.severity}>{selectedIncident.severity}</option>
            )}
            {SEVERIDADES.map(([valor, nombre]) => <option key={valor} value={valor}>{nombre}</option>)}
          </select>
        </label>

        <button
          onClick={handleEvaluateRisk}
          className="w-full flex items-center justify-center gap-1.5 py-1.5 text-[10px] font-medium bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
        >
          <AlertTriangle className="w-3 h-3" />
          Evaluar Riesgo
        </button>

        {currentRisk && currentRisk.incident_id === selectedIncident.id && (
          <div className={cn(
            "p-2 rounded-lg border text-xs",
            currentRisk.severity === "critico" ? "border-red-500/30 bg-red-500/5" :
            currentRisk.severity === "alto" ? "border-orange-500/30 bg-orange-500/5" :
            "border-border bg-card-primary"
          )}>
            <div className="flex items-center justify-between mb-1">
              <span className="font-semibold text-text-primary">Risk Score: {currentRisk.risk_score}/100</span>
              <span className={cn(
                "text-[10px] px-1.5 py-0.5 rounded-full font-medium",
                currentRisk.severity === "critico" ? "bg-red-500/20 text-red-400" :
                currentRisk.severity === "alto" ? "bg-orange-500/20 text-orange-400" :
                currentRisk.severity === "medio" ? "bg-yellow-500/20 text-yellow-400" :
                "bg-gray-500/20 text-gray-400"
              )}>
                {currentRisk.severity}
              </span>
            </div>
            <p className="text-[10px] text-text-secondary">{currentRisk.risk_summary}</p>
            {currentRisk.recommendation && (
              <p className="text-[10px] text-blue-400 mt-1">{currentRisk.recommendation}</p>
            )}
          </div>
        )}

        {recommendations.length > 0 && (
          <div className="space-y-1.5">
            <h4 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider">Recomendaciones</h4>
            {recommendations.map((rec) => (
              <div key={rec.id} className={cn(
                "p-2 rounded-lg border text-xs",
                rec.priority === "alta" ? "border-red-500/30 bg-red-500/5" : "border-border bg-card-primary"
              )}>
                <div className="flex items-center gap-1.5">
                  <span className={cn("w-1.5 h-1.5 rounded-full shrink-0", rec.priority === "alta" ? "bg-red-500" : "bg-text-secondary")} />
                  <span className="font-medium text-text-primary">{rec.title}</span>
                </div>
                <p className="text-[10px] text-text-secondary mt-1">{rec.description}</p>
              </div>
            ))}
          </div>
        )}

        {selectedIncident.updates && selectedIncident.updates.length > 0 && (
          <div className="space-y-1">
            <h4 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider">Línea de tiempo</h4>
            {selectedIncident.updates.slice(0, 10).map((u) => (
              <div key={u.id} className="flex items-start gap-2 text-[10px]">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-500 mt-1.5 shrink-0" />
                <div>
                  <div className="flex items-center gap-1.5">
                    <span className="text-text-secondary font-mono">{new Date(u.created_at).toLocaleTimeString("es-PE")}</span>
                    {u.operator && <span className="text-blue-400">@{u.operator}</span>}
                  </div>
                  <span className="text-text-primary font-medium">{u.action}</span>
                  {u.description && <p className="text-text-secondary mt-0.5">{u.description}</p>}
                  {(u.previous_severity && u.new_severity) && (
                    <p className="text-text-secondary">
                      Severidad: {u.previous_severity} → {u.new_severity}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {selectedIncident.sources && selectedIncident.sources.length > 0 && (
          <div className="space-y-1">
            <h4 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider">Fuentes</h4>
            {selectedIncident.sources.map((s) => (
              <div key={s.id} className="flex items-center gap-2 text-[10px] text-text-secondary">
                <FileText className="w-3 h-3 shrink-0" />
                <span className="truncate">{s.source_name}</span>
                {s.url && <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:underline shrink-0 ml-auto">Abrir</a>}
              </div>
            ))}
          </div>
        )}

        {selectedIncident.evidence && selectedIncident.evidence.length > 0 && (
          <div className="space-y-1">
            <h4 className="text-[10px] font-semibold text-text-primary uppercase tracking-wider">Evidencias</h4>
            {selectedIncident.evidence.map((ev) => (
              <div key={ev.id} className="flex items-center gap-2 text-[10px] text-text-secondary">
                <FileText className="w-3 h-3 shrink-0" />
                <span className="truncate">{ev.description || ev.evidence_type}</span>
                <a href={ev.url} target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:underline shrink-0 ml-auto">Ver</a>
              </div>
            ))}
          </div>
        )}

        <div className="border-t border-border pt-2 mt-2">
          <FileUpload incidentId={selectedIncident.id} />
        </div>
      </div>

      <div className="p-3 border-t border-border flex gap-2">
        {selectedIncident.status === "nuevo" && (
          <>
            <button onClick={() => confirmIncident(selectedIncident.id)} className="flex-1 flex items-center justify-center gap-1 py-1.5 text-[10px] font-medium bg-green-600/20 text-green-400 rounded-lg hover:bg-green-600/30 transition-colors">
              <CheckCircle className="w-3 h-3" /> Confirmar
            </button>
            <button onClick={() => discardIncident(selectedIncident.id)} className="flex-1 flex items-center justify-center gap-1 py-1.5 text-[10px] font-medium bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors">
              <XCircle className="w-3 h-3" /> Descartar
            </button>
          </>
        )}
        {selectedIncident.status === "confirmado" && (
          <button onClick={handleClose} className="flex-1 py-1.5 text-[10px] font-medium bg-gray-600/20 text-gray-400 rounded-lg hover:bg-gray-600/30 transition-colors">
            Cerrar incidente
          </button>
        )}
        {(selectedIncident.status === "under_review" || selectedIncident.status === "monitoring") && (
          <button onClick={() => updateIncident(selectedIncident.id, { status: "confirmado" })} className="flex-1 py-1.5 text-[10px] font-medium bg-green-600/20 text-green-400 rounded-lg hover:bg-green-600/30 transition-colors">
            Confirmar
          </button>
        )}
        {selectedIncident.status === "assigned" && (
          <button onClick={handleClose} className="flex-1 py-1.5 text-[10px] font-medium bg-gray-600/20 text-gray-400 rounded-lg hover:bg-gray-600/30 transition-colors">
            Cerrar
          </button>
        )}
      </div>
    </div>
  )
}
