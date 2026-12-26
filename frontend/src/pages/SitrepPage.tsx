import { useState, useEffect } from "react"
import { useSitrepStore } from "../store/useSitrepStore"
import { STATUS_BADGE } from "../types/status"
import { Loader2, FileText, Download, Copy, AlertTriangle, Check } from "lucide-react"

export function SitrepPage() {
  const {
    sitreps, selectedReport, reportText,
    fetchSitreps, getReport, getReportText,
    generateSitrep, downloadPdf,
    isLoading, error,
  } = useSitrepStore()

  const [scope, setScope] = useState("general")
  const [generating, setGenerating] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  useEffect(() => {
    fetchSitreps()
  }, [fetchSitreps])

  const handleGenerate = async () => {
    setGenerating(true)
    const ok = await generateSitrep(scope)
    setGenerating(false)
    if (ok) fetchSitreps()
  }

  const handleSelectReport = async (id: string) => {
    await getReport(id)
    await getReportText(id)
  }

  const handleCopy = async (text: string, id: string) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedId(id)
      setTimeout(() => setCopiedId(null), 2000)
    } catch { /* ignore */ }
  }

  const riskBadge = (level?: string) => {
    if (!level) return STATUS_BADGE.informativo
    const key = level.toLowerCase()
    return STATUS_BADGE[key] || STATUS_BADGE.informativo || STATUS_BADGE.cerrado
  }

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-text-primary uppercase tracking-wider">
          Reportes de Situación — SITREP
        </h2>
        {isLoading && <Loader2 className="w-4 h-4 text-blue-400 animate-spin" />}
      </div>

      {error && (
        <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-2 text-sm text-red-400">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Generate controls */}
      <div className="flex gap-4 items-center flex-wrap bg-card-primary p-4 rounded-xl border border-border">
        <label className="text-text-secondary text-sm">Generar reporte:</label>
        <select
          aria-label="Alcance del reporte"
          value={scope}
          onChange={(e) => setScope(e.target.value)}
          className="bg-bg-primary text-text-primary border border-border rounded-lg px-3 py-1.5 text-sm"
        >
          <option value="general">General</option>
          <option value="criticos">Críticos</option>
          <option value="region">Por Región</option>
          <option value="threat">Por Amenaza</option>
          <option value="24h">Últimas 24h</option>
        </select>
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="flex items-center gap-1.5 px-4 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {generating ? <Loader2 className="w-3 h-3 animate-spin" /> : <FileText className="w-3 h-3" />}
          {generating ? "Generando..." : "Generar SITREP"}
        </button>
        <span className="text-xs text-text-secondary ml-auto">{sitreps.length} reportes</span>
      </div>

      <div className="flex gap-4 flex-1 min-h-0">
        {/* Sidebar list */}
        <div className="w-96 shrink-0 overflow-y-auto space-y-2">
          <h3 className="text-xs font-semibold text-text-secondary uppercase tracking-wider px-1">
            Reportes generados
          </h3>
          {sitreps.length === 0 && !isLoading && (
            <div className="text-center text-text-secondary py-8 text-xs">
              No hay reportes generados. Use "Generar SITREP" para crear uno.
            </div>
          )}
          {sitreps.map((r) => (
            <button
              key={r.id}
              onClick={() => handleSelectReport(r.id)}
              className={`w-full text-left p-3 rounded-xl border transition-all ${
                selectedReport?.id === r.id
                  ? "bg-blue-600/10 border-blue-600/30"
                  : "bg-card-primary border-border hover:border-blue-600/20"
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-text-primary truncate flex-1">{r.title}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${riskBadge(r.risk_level).colors}`}>
                  {r.risk_level || "N/A"}
                </span>
              </div>
              <div className="flex items-center gap-3 text-[10px] text-text-secondary flex-wrap">
                <span>{r.report_type}</span>
                <span>{r.total_events} eventos</span>
                <span>{new Date(r.created_at).toLocaleDateString()}</span>
              </div>
              <div className="flex gap-2 mt-1.5">
                <button
                  onClick={(e) => { e.stopPropagation(); downloadPdf(r.id) }}
                  className="flex items-center gap-1 text-[10px] text-blue-400 hover:text-blue-300"
                >
                  <Download className="w-3 h-3" />
                  PDF
                </button>
                {selectedReport?.id === r.id && (
                  <button
                    onClick={(e) => { e.stopPropagation(); handleCopy(reportText, r.id) }}
                    className="flex items-center gap-1 text-[10px] text-green-400 hover:text-green-300"
                  >
                    {copiedId === r.id ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                    {copiedId === r.id ? "Copiado" : "Copiar"}
                  </button>
                )}
              </div>
            </button>
          ))}
        </div>

        {/* Content */}
        <div className="flex-1 bg-card-primary rounded-xl border border-border overflow-y-auto p-6">
          {selectedReport ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-text-primary">{selectedReport.title}</h3>
                  <p className="text-xs text-text-secondary mt-1">
                    {selectedReport.report_type} • {selectedReport.generated_by} • {new Date(selectedReport.created_at).toLocaleString()}
                  </p>
                </div>
                <button
                  onClick={() => downloadPdf(selectedReport.id)}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600/20 text-blue-400 rounded-lg text-xs hover:bg-blue-600/30"
                >
                  <Download className="w-3 h-3" />
                  Descargar PDF
                </button>
              </div>
              {selectedReport.summary && (
                <div className="bg-bg-primary rounded-lg p-4 border border-border">
                  <div className="text-[10px] text-text-secondary uppercase tracking-wider mb-1">Resumen</div>
                  <p className="text-sm text-text-primary">{selectedReport.summary}</p>
                </div>
              )}
              <div className="flex gap-4 text-xs text-text-secondary">
                <span>Riesgo: <span className={`font-medium ${riskBadge(selectedReport.risk_level).colors.split(" ")[0]}`}>{selectedReport.risk_level || "N/A"}</span></span>
                <span>Eventos: <span className="text-text-primary">{selectedReport.total_events}</span></span>
                <span>Score promedio: <span className="text-text-primary">{selectedReport.avg_risk_score?.toFixed(1)}</span></span>
              </div>
              {reportText && (
                <div className="relative">
                  <button
                    onClick={() => handleCopy(reportText, selectedReport.id)}
                    className="absolute top-2 right-2 flex items-center gap-1 px-2 py-1 bg-card-primary border border-border rounded text-[10px] text-text-secondary hover:text-text-primary"
                  >
                    {copiedId === selectedReport.id ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                    {copiedId === selectedReport.id ? "Copiado" : "Copiar"}
                  </button>
                  <pre className="text-text-primary text-sm font-mono whitespace-pre-wrap bg-bg-primary rounded-lg p-4 border border-border mt-2">
                    {reportText}
                  </pre>
                </div>
              )}
              {!reportText && selectedReport.data_json && (
                <pre className="text-text-primary text-sm font-mono whitespace-pre-wrap bg-bg-primary rounded-lg p-4 border border-border">
                  {JSON.stringify(selectedReport.data_json, null, 2)}
                </pre>
              )}
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-text-secondary text-sm">
              Seleccione un reporte para ver su contenido
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
