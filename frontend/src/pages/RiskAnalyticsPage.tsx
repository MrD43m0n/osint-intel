import { useState, useEffect, useCallback } from "react"
import { useRiskStore } from "../store/useRiskStore"
import { API_BASE, authHeaders } from "../utils/api"
import { STATUS_BADGE } from "../types/status"
import { useLoad } from "../hooks/useLoad"
import { c2Service } from "../services/c2.service"
import { Loader2, AlertTriangle, Activity, MapPin, Radar } from "lucide-react"

type TabId = "hotzones" | "campaigns" | "signals"

export function RiskAnalyticsPage() {
  const {
    hotzones, campaigns, currentRisk,
    fetchHotzones, fetchCampaigns, evaluateRisk,
    isLoading, error,
  } = useRiskStore()

  const [tab, setTab] = useState<TabId>("hotzones")
  const [minRisk, setMinRisk] = useState(30)
  const [region, setRegion] = useState("")
  const [correlationRunning, setCorrelationRunning] = useState(false)
  const [correlationResult, setCorrelationResult] = useState<string | null>(null)
  const [evaluateId, setEvaluateId] = useState("")
  const { data: incidentList } = useLoad(() => c2Service.listIncidents(), [tab], tab === "signals")
  const evaluable = (incidentList?.incidents ?? []).filter((i) => i.status !== "cerrado" && i.status !== "descartado")

  useEffect(() => {
    fetchHotzones(minRisk)
    fetchCampaigns()
    // Carga al montar; el umbral minRisk se aplica con el boton de refrescar, no en cada cambio.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleRefreshHotzones = useCallback(() => {
    fetchHotzones(minRisk)
  }, [minRisk, fetchHotzones])

  const handleRunCorrelation = async () => {
    setCorrelationRunning(true)
    setCorrelationResult(null)
    try {
      const res = await fetch(`${API_BASE}/c2/correlation/run?time_window_minutes=120&distance_km=10&min_similarity=0.45`, {
        method: "POST",
        headers: { ...authHeaders() },
      })
      if (res.ok) {
        const data = await res.json()
        setCorrelationResult(`${data.groups_created} grupos creados`)
        fetchHotzones(minRisk)
      } else {
        setCorrelationResult("Error ejecutando correlación")
      }
    } catch {
      setCorrelationResult("Error de conexión")
    } finally {
      setCorrelationRunning(false)
    }
  }

  const handleEvaluate = async () => {
    if (!evaluateId.trim()) return
    await evaluateRisk(evaluateId.trim())
  }

  const handleMergeGroup = async (groupId: string) => {
    try {
      const res = await fetch(`${API_BASE}/c2/correlation/merge?group_id=${groupId}`, {
        method: "POST",
        headers: { ...authHeaders() },
      })
      if (res.ok) {
        const data = await res.json()
        alert(`Incidente creado: ${data.title}`)
        fetchHotzones(minRisk)
      }
    } catch { /* ignore */ }
  }

  const severityBadge = (s: string) => STATUS_BADGE[s] || { label: s, colors: "bg-gray-500/20 text-gray-400" }

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-text-primary uppercase tracking-wider">
          Analítica de Riesgo
        </h2>
        {isLoading && <Loader2 className="w-4 h-4 text-blue-400 animate-spin" />}
      </div>

      {/* Tabs */}
      <div className="flex gap-2 flex-wrap">
        {[
          { id: "hotzones" as TabId, label: "Zonas Calientes", icon: MapPin },
          { id: "campaigns" as TabId, label: "Campañas", icon: Activity },
          { id: "signals" as TabId, label: "Evaluar Riesgo", icon: Radar },
        ].map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            aria-label={t.label}
            onClick={() => setTab(t.id)}
            className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm transition-colors ${
              tab === t.id
                ? "bg-blue-600 text-white"
                : "bg-card-primary text-text-secondary hover:text-text-primary"
            }`}
          >
            <t.icon className="w-4 h-4" />
            {t.label}
          </button>
        ))}
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-2 text-sm text-red-400">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Correlation result */}
      {correlationResult && (
        <div className="bg-blue-500/10 border border-blue-500/20 rounded-xl px-4 py-2 text-sm text-blue-400">
          {correlationResult}
        </div>
      )}

      {/* Tab: Hotzones */}
      {tab === "hotzones" && (
        <div className="flex flex-col flex-1 min-h-0 gap-3">
          <div className="flex items-center gap-3 flex-wrap bg-card-primary p-3 rounded-xl border border-border">
            <label className="text-xs text-text-secondary">Riesgo mínimo:</label>
            <input
              type="range"
              aria-label="Riesgo mínimo"
              min={0}
              max={100}
              value={minRisk}
              onChange={(e) => setMinRisk(Number(e.target.value))}
              className="w-32 accent-blue-500"
            />
            <span className="text-sm text-text-primary font-mono w-8">{minRisk}</span>
            <button onClick={handleRefreshHotzones} className="px-3 py-1 bg-blue-600/20 text-blue-400 rounded-lg text-xs hover:bg-blue-600/30">
              Actualizar
            </button>
            <div className="ml-auto flex gap-2">
              <select
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                aria-label="Filtrar por región"
                className="bg-bg-primary text-text-primary border border-border rounded-lg px-2 py-1 text-xs"
              >
                <option value="">Todas las regiones</option>
                <option value="Lima">Lima</option>
                <option value="Callao">Callao</option>
                <option value="Arequipa">Arequipa</option>
                <option value="Cusco">Cusco</option>
                <option value="Piura">Piura</option>
                <option value="La Libertad">La Libertad</option>
                <option value="Junín">Junín</option>
              </select>
              <button
                onClick={handleRunCorrelation}
                disabled={correlationRunning}
                className="flex items-center gap-1 px-3 py-1 bg-purple-600/20 text-purple-400 rounded-lg text-xs hover:bg-purple-600/30 disabled:opacity-50"
              >
                {correlationRunning ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
                Ejecutar Correlación
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto">
            {hotzones.length === 0 && !isLoading && (
              <div className="text-center text-text-secondary py-12">No se encontraron zonas calientes</div>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {hotzones.map((z, i) => (
                <div key={i} className="bg-card-primary rounded-xl border border-border p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-semibold text-text-primary">
                      {z.region || `${z.lat.toFixed(2)}, ${z.lng.toFixed(2)}`}
                    </span>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full ${severityBadge(z.max_severity).colors}`}>
                      {z.max_severity}
                    </span>
                  </div>
                  <div className="space-y-1 text-xs text-text-secondary">
                    <div className="flex justify-between"><span>Incidentes:</span><span className="text-text-primary font-medium">{z.incident_count}</span></div>
                    <div className="flex justify-between"><span>Riesgo promedio:</span><span className="text-text-primary font-medium">{z.avg_risk_score}/100</span></div>
                    <div className="flex justify-between"><span>Provincia:</span><span>{z.province || "-"}</span></div>
                    <div className="flex justify-between"><span>Distrito:</span><span>{z.district || "-"}</span></div>
                    {z.top_types.length > 0 && (
                      <div className="mt-2">
                        <span className="text-text-secondary">Tipos:</span>
                        <div className="flex flex-wrap gap-1 mt-1">
                          {z.top_types.map((t, j) => (
                            <span key={j} className="text-[9px] px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400">{t}</span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Campaigns */}
      {tab === "campaigns" && (
        <div className="flex-1 overflow-y-auto space-y-3">
          {campaigns.length === 0 && !isLoading && (
            <div className="text-center text-text-secondary py-12">No se detectaron campañas coordinadas</div>
          )}
          {campaigns.map((c) => (
            <div key={c.id} className="bg-card-primary rounded-xl border border-border p-4">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] px-2 py-0.5 rounded-full ${
                    c.campaign_risk === "high" ? "bg-red-500/20 text-red-400" :
                    c.campaign_risk === "medium" ? "bg-yellow-500/20 text-yellow-400" :
                    "bg-green-500/20 text-green-400"
                  }`}>{c.campaign_risk}</span>
                  <span className="text-sm font-semibold text-text-primary">Score: {c.coordinated_behavior_score}/100</span>
                </div>
                <span className="text-[10px] text-text-secondary">{c.source_count} fuentes</span>
              </div>
              {c.reason && <p className="text-xs text-text-secondary mb-2">{c.reason}</p>}
              {c.recommended_action && (
                <div className="text-xs text-blue-400 bg-blue-500/5 rounded-lg p-2">{c.recommended_action}</div>
              )}
              <div className="flex items-center justify-between mt-2">
                <div className="flex items-center gap-2 text-[9px] text-text-secondary">
                  <span>{c.event_ids.length} eventos</span>
                  <span>•</span>
                  <span>{c.incident_ids.length} incidentes</span>
                </div>
                {c.incident_ids.length > 0 && (
                  <div className="flex gap-1">
                    {c.incident_ids.map((iid) => (
                      <button
                        key={iid}
                        onClick={() => handleMergeGroup(c.id)}
                        className="text-[9px] px-2 py-0.5 rounded bg-green-500/10 text-green-400 hover:bg-green-500/20"
                      >
                        Consolidar
                      </button>
                    ))}
                  </div>
                )}
              </div>
              {!c.is_reviewed && (
                <div className="mt-2 text-[9px] text-yellow-400 bg-yellow-500/5 px-2 py-1 rounded">Pendiente de revisión</div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Tab: Evaluate Risk */}
      {tab === "signals" && (
        <div className="flex-1 overflow-y-auto space-y-4">
          <div className="bg-card-primary rounded-xl border border-border p-4">
            <h3 className="text-sm font-semibold text-text-primary mb-3">Evaluar Riesgo de Incidente</h3>
            <select
              value={evaluable.some((i) => i.id === evaluateId) ? evaluateId : ""}
              onChange={(e) => setEvaluateId(e.target.value)}
              aria-label="Elegir incidente"
              className="w-full mb-2 bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-2 text-sm"
            >
              <option value="">Elegir incidente</option>
              {evaluable.map((i) => <option key={i.id} value={i.id}>{i.title}</option>)}
            </select>
            <div className="flex gap-2">
              <input
                value={evaluateId}
                onChange={(e) => setEvaluateId(e.target.value)}
                placeholder="ID del incidente (UUID)"
                aria-label="ID del incidente a evaluar"
                className="flex-1 bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-2 text-sm font-mono outline-none focus:border-blue-500/50"
              />
              <button
                onClick={handleEvaluate}
                disabled={!evaluateId.trim() || isLoading}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50 transition-colors"
              >
                {isLoading ? "Evaluando..." : "Evaluar"}
              </button>
            </div>
          </div>

          {currentRisk && (
            <div className="bg-card-primary rounded-xl border border-border p-4 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-text-primary">Resultado</h3>
                <span className={`text-[10px] px-2 py-0.5 rounded-full ${severityBadge(currentRisk.severity).colors}`}>
                  {currentRisk.severity}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-bg-primary rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-text-primary">{currentRisk.risk_score.toFixed(1)}</div>
                  <div className="text-[10px] text-text-secondary">Score</div>
                </div>
                <div className="bg-bg-primary rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-text-primary">{(currentRisk.confidence * 100).toFixed(0)}%</div>
                  <div className="text-[10px] text-text-secondary">Confianza</div>
                </div>
                <div className="bg-bg-primary rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-text-primary">{currentRisk.signals.length}</div>
                  <div className="text-[10px] text-text-secondary">Señales</div>
                </div>
              </div>
              <p className="text-sm text-text-secondary">{currentRisk.risk_summary}</p>
              <div className="bg-blue-500/5 border border-blue-500/10 rounded-lg p-3">
                <div className="text-[10px] text-text-secondary uppercase tracking-wider mb-1">Recomendación</div>
                <p className="text-sm text-blue-400">{currentRisk.recommendation}</p>
              </div>
              <div>
                <div className="text-[10px] text-text-secondary uppercase tracking-wider mb-2">Señales de Riesgo</div>
                <div className="space-y-2">
                  {currentRisk.signals.map((sig, i) => (
                    <div key={i} className="bg-bg-primary rounded-lg p-3">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-xs font-medium text-text-primary">{sig.signal_name}</span>
                        <span className="text-xs font-mono text-text-secondary">{sig.score.toFixed(1)} × {sig.weight.toFixed(2)}</span>
                      </div>
                      <div className="w-full bg-border rounded-full h-1.5">
                        <div className="bg-blue-500 h-1.5 rounded-full transition-all" style={{ width: `${sig.score}%` }} />
                      </div>
                      <p className="text-[10px] text-text-secondary mt-1">{sig.reason}</p>
                      {sig.evidence.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-1">
                          {sig.evidence.map((ev, j) => (
                            <span key={j} className="text-[9px] px-1 py-0.5 bg-blue-500/5 text-blue-400 rounded">{ev}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
